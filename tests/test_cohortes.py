"""Pensiones por cohortes: flujos, identidades, pension inicial, derechos y coste como empleadoras.

Las variantes son hipotesis de prueba. No son politicas de ningun partido.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from motor import cohorts as coh
from motor import load_exogenous, load_initial_state, load_parameters, simulate
from motor.checks import identity_results, require_identities
from motor.contributions import build_contribution_plan
from motor.inputs import PolicyInputs, apply_blocks
from motor.outputs import results_csv, write_trajectory
from motor.pensions import load_pension_data, pension_assumptions_from_dict
from nucleo_contable.schema import AccountingError, ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import cohortes_normaliza as normaliser  # noqa: E402

INITIAL = load_initial_state()
P = load_parameters()
NEUTRAL = PolicyInputs()
FOLDER = ROOT / "escenarios" / "cohortes"
EXO = {path.stem: load_exogenous(path) for path in sorted(FOLDER.glob("*.json"))}
RUNS = {name: simulate(INITIAL, P, exo, NEUTRAL) for name, exo in EXO.items()}
MODERATE, WAGES, CONTAINED, OLD = ("cohortes_moderada_v1", "cohortes_salarios_v1", "cohortes_contenida_v1",
                                   "anterior_agregado_v1")
COHORT_RUNS = [n for n in RUNS if n.startswith("cohortes_")]
PLAN = EXO[MODERATE].pensions.cohorts
DATA = coh.load_cohort_data()
BASE = load_pension_data().base


def rebuild(name=MODERATE, *, cohorts=None, contributions=None):
    exogenous = EXO[name]
    assumptions = exogenous.pensions.assumptions
    if cohorts:
        assumptions = replace(assumptions, cohorts=replace(assumptions.cohorts, **cohorts))
    result = apply_blocks(exogenous, exogenous.labour, assumptions)
    if contributions is not None:
        result = replace(result, contributions=build_contribution_plan(
            replace(exogenous.contributions.assumptions, **contributions)))
    return result


def run(exogenous):
    return simulate(INITIAL, P, exogenous, NEUTRAL)


class Data(unittest.TestCase):
    def test_new_original_matches_its_hash(self) -> None:
        manifest = json.loads((ROOT / "data/raw/cohortes/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["descargas"]), 1)
        for item in manifest["descargas"]:
            self.assertEqual(hashlib.sha256((ROOT / item["fichero"]).read_bytes()).hexdigest(), item["sha256"])

    def test_observed_decomposition_is_reproducible(self) -> None:
        metas = normaliser.sidecars()
        book = metas["ss_libro_pensiones_202610"]
        rows = normaliser.decomposition(normaliser.movements(book), normaliser.stock(book))
        stored = list(csv.reader(io.StringIO(
            (ROOT / coh.DATASET / "descomposicion_observada.csv").read_text(encoding="utf-8"))))[1:]
        self.assertEqual([[str(v) for v in row] for row in rows], stored)

    def test_decomposition_explains_most_but_not_all_of_the_extra_growth(self) -> None:
        rows = {r["anio"]: r for r in DATA.decomposition}
        for year in ("2024", "2025"):
            flows, sample = float(rows[year]["efecto_flujos_pct"]), float(rows[year]["crecimiento_extra_observado_pct"])
            self.assertGreater(float(rows[year]["efecto_bajas_pct"]), float(rows[year]["efecto_altas_pct"]))
            self.assertTrue(0.6 < flows < sample)
        self.assertAlmostEqual(DATA.estimated_residual_pct, (0.404033 + 0.277146) / 2, places=5)

    def test_mortality_covers_the_horizon(self) -> None:
        for year in range(2026, 2047):
            for sex in coh.SEXES:
                self.assertTrue(all(0 <= DATA.mortality[year, sex, a] <= 1 for a in range(101)))
        self.assertLess(DATA.mortality[2046, "M", 80], DATA.mortality[2026, "M", 80])


class Flows(unittest.TestCase):
    def synthetic(self, previous, target, risk=0.1):
        before, after = [0.0] * coh.CELLS, [0.0] * coh.CELLS
        for (kind, age), n in previous.items():
            before[coh.cell(coh.CLASSES.index(kind), 0, age)] = n
        for (kind, age), n in target.items():
            after[coh.cell(coh.CLASSES.index(kind), 0, age)] = n
        return coh.demographic_flows(before, after, lambda sex, age: risk, [1.0] * 5)

    def at(self, values, kind, age):
        return values[coh.cell(coh.CLASSES.index(kind), 0, age)]

    def test_survival_ageing_and_entries(self) -> None:
        flows = self.synthetic({("viudedad", 80): 100.0}, {("viudedad", 81): 120.0})
        self.assertAlmostEqual(self.at(flows.deaths, "viudedad", 80), 10.0)
        self.assertAlmostEqual(self.at(flows.entries, "viudedad", 81), 30.0)
        self.assertAlmostEqual(sum(n for _, _, n in flows.moves), 90.0)

    def test_surplus_becomes_other_exits(self) -> None:
        flows = self.synthetic({("orfandad", 24): 100.0}, {("orfandad", 25): 40.0})
        self.assertAlmostEqual(self.at(flows.other_exits, "orfandad", 24), 50.0)
        self.assertEqual(sum(flows.entries), 0)

    def test_disability_surplus_at_65_moves_to_retirement(self) -> None:
        flows = self.synthetic({("incapacidad", 69): 100.0}, {("jubilacion", 70): 150.0})
        origin, destination = coh.cell(1, 0, 69), coh.cell(0, 0, 70)
        self.assertEqual(flows.moves, ((origin, destination, 90.0),))
        self.assertAlmostEqual(self.at(flows.entries, "jubilacion", 70), 60.0)
        self.assertEqual(sum(flows.other_exits), 0)

    def test_transfers_are_never_trimmed(self) -> None:
        flows = self.synthetic({("incapacidad", 69): 100.0, ("jubilacion", 69): 100.0}, {("jubilacion", 70): 50.0})
        self.assertAlmostEqual(self.at(flows.counts, "jubilacion", 70), 90.0)  # solo los trasladados
        self.assertAlmostEqual(self.at(flows.other_exits, "jubilacion", 69), 90.0)
        self.assertEqual(self.at(flows.other_exits, "incapacidad", 69), 0.0)

    def test_after_70_retirement_cohorts_only_leave_by_death(self) -> None:
        # El perfil transversal pediria 10 o 500 pensiones: no manda a partir de los 71.
        for wanted in (10.0, 500.0):
            flows = self.synthetic({("jubilacion", 75): 100.0}, {("jubilacion", 76): wanted})
            self.assertAlmostEqual(self.at(flows.counts, "jubilacion", 76), 90.0)
            self.assertEqual((sum(flows.entries), sum(flows.other_exits)), (0.0, 0.0))

    def test_top_age_accumulates(self) -> None:
        flows = self.synthetic({("jubilacion", 99): 100.0, ("jubilacion", 100): 50.0}, {})
        self.assertAlmostEqual(self.at(flows.counts, "jubilacion", 100), 135.0)

    def test_every_year_and_class_balances(self) -> None:
        for year, flows in PLAN.flows.items():
            before = PLAN.base_counts if year == 2026 else PLAN.flows[year - 1].counts
            self.assertAlmostEqual(
                sum(before) - sum(flows.deaths) - sum(flows.other_exits) + sum(flows.entries), sum(flows.counts),
                delta=1e-5)
            self.assertTrue(min(flows.entries) >= 0 and min(flows.counts) >= -1e-9)
            for age in range(71, 101):
                self.assertEqual(flows.entries[coh.cell(0, 0, age)] + flows.entries[coh.cell(0, 1, age)], 0)


class BaseYearAndCalibration(unittest.TestCase):
    def test_2025_counts_and_spending_reproduce_the_observed_base(self) -> None:
        for k, kind in enumerate(coh.CLASSES):
            self.assertAlmostEqual(sum(PLAN.base_counts[i] for i in coh.block(k)),
                                   BASE["numero_contributivas_por_clase_dic_2025"][kind], delta=1e-4)
        payroll = sum(n * m for n, m in zip(PLAN.base_counts, PLAN.base_means)) / 1e6
        self.assertAlmostEqual(payroll, BASE["gasto_meur"]["contributivas_ss"], places=4)

    def test_exit_calibration_reproduces_2025_and_stays_near_the_life_table(self) -> None:
        classes = RUNS[MODERATE].records[0].pensions.cohort.classes
        for kind in coh.CALIBRATED_EXITS:
            c = classes[kind]
            self.assertAlmostEqual(c.deaths + c.other_exits, DATA.movements[2025, "baja", kind][0], delta=1.0)
        self.assertAlmostEqual(PLAN.exit_factors[0], 1.04, delta=0.02)  # jubilacion: casi la tabla INE

    def test_retirement_flows_match_observations_not_used_to_calibrate(self) -> None:
        c = RUNS[MODERATE].records[0].pensions.cohort.classes["jubilacion"]
        self.assertLess(abs(c.entries / DATA.movements[2025, "alta", "jubilacion"][0] - 1), 0.05)
        exit_ratio = (c.exit_payroll / (c.deaths + c.other_exits)) / (c.payroll / c.stock)
        observed = DATA.movements[2025, "baja", "jubilacion"][1] / DATA.stock[2025, "jubilacion"][1]
        self.assertAlmostEqual(exit_ratio, observed, delta=0.03)
        flows = PLAN.flows[2026]
        ages = [flows.entries[coh.cell(0, 0, a)] + flows.entries[coh.cell(0, 1, a)] for a in range(101)]
        self.assertAlmostEqual(sum(a * n for a, n in enumerate(ages)) / sum(ages), 65.33, delta=0.4)

    def test_numbers_match_the_demographic_profile_except_retirement(self) -> None:
        old = EXO[OLD].pensions
        for year in (2030, 2046):
            for kind in coh.CLASSES[1:]:
                self.assertAlmostEqual(EXO[MODERATE].pensions.year(year).contributive_by_class[kind],
                                       old.year(year).contributive_by_class[kind], delta=1e-3)


class InitialPension(unittest.TestCase):
    @staticmethod
    def history(wage_growth=0.0, price_growth=0.0, extra=0.0):
        return {y: ((1 + wage_growth) ** (y - 2025), (1 + price_growth) ** (y - 2025), extra if y >= 2026 else 0.0)
                for y in range(1996, 2047)}

    def test_calculation_base_formula(self) -> None:
        flat = self.history()
        self.assertAlmostEqual(PLAN.calculation_base(2030, flat, 1.0), 1.0, places=12)
        history = self.history(0.03, 0.02)
        expected = sum(history[k][0] * (history[2028][1] / history[k][1] if k <= 2028 else 1.0)
                       for k in range(2005, 2030)) / 25
        self.assertAlmostEqual(PLAN.calculation_base(2030, history, 0.0), expected, places=12)

    def test_rules_react_to_wages_and_prices(self) -> None:
        history = self.history(0.03, 0.02)
        plans = {rule: rebuild(cohorts={"initial_pension": rule}).pensions.cohorts
                 for rule in coh.INITIAL_PENSION_RULES}
        index = {rule: plan.initial_index(2040, history)[0] for rule, plan in plans.items()}
        self.assertAlmostEqual(index["salarios"], 1.03 ** 15, places=12)
        self.assertAlmostEqual(index["precios"], 1.02 ** 15, places=12)
        self.assertAlmostEqual(index["contenida"], index["salarios"] * DATA.replacement_rate[2040]
                               / DATA.replacement_rate[2025], places=12)
        self.assertTrue(index["precios"] < index["base_cotizacion"])

    def test_2026_uses_observed_2025_wages(self) -> None:
        wage = DATA.wages_prices
        index = rebuild(cohorts={"initial_pension": "salarios"}).pensions.cohorts.initial_index(
            2026, DATA.history())[0]
        self.assertAlmostEqual(index, wage[2025][0] / wage[2024][0], places=12)

    def test_existing_pensions_do_not_depend_on_the_entry_rule(self) -> None:
        first = {n: RUNS[n].records[0].pensions.cohort for n in (MODERATE, WAGES, CONTAINED)}
        existing = {n: c.payroll - c.total("entry_payroll") for n, c in first.items()}
        self.assertAlmostEqual(existing[MODERATE], existing[WAGES], places=6)
        self.assertAlmostEqual(existing[MODERATE], existing[CONTAINED], places=6)
        self.assertNotAlmostEqual(first[MODERATE].total("entry_payroll"), first[WAGES].total("entry_payroll"),
                                  places=1)

    def test_existing_pensions_only_get_revaluation_and_the_declared_residual(self) -> None:
        for record in RUNS[MODERATE].records:
            c, r = record.pensions.cohort, record.pensions.revaluation_pct
            staying = c.total("previous_payroll") - c.total("exit_payroll")
            self.assertAlmostEqual(c.total("uprating_payroll"),
                                   staying * ((1 + r / 100) * (1 + c.residual_pct / 100) - 1), delta=1e-5)
        self.assertEqual(RUNS[MODERATE].final.pensions.cohort.residual_pct, 0.0)

    def test_no_automatic_composition_effect(self) -> None:
        with self.assertRaises(ValidationError):
            pension_assumptions_from_dict({"basis": "x", "cohorts": {}, "composition": {"long_run_pct": 0.6}})
        with self.assertRaises(ValidationError):
            pension_assumptions_from_dict({"basis": "x", "cohorts": {"initial_pension": "otra"}})
        for bad in ({"rights_pass_through": 2.0}, {"residual_convergence_year": 2025}):
            with self.assertRaises(ValidationError):
                coh.CohortAssumptions(**bad)


class Rights(unittest.TestCase):
    def test_mei_and_solidarity_create_no_rights(self) -> None:
        for measures in (("mei",), ("solidaridad",), ("mei", "solidaridad")):
            trajectory = run(rebuild(contributions={"measures": measures}))
            self.assertTrue(all(r.pensions.cohort.rights_factor == 1.0 for r in trajectory.records), measures)

    def test_only_the_higher_maximum_base_creates_rights_and_gradually(self) -> None:
        factors = [r.pensions.cohort.rights_factor for r in RUNS[MODERATE].records]
        self.assertEqual(factors[0], 1.0)  # no hay bases adicionales anteriores a 2026
        self.assertTrue(1.0 < factors[-1] < 1.03)
        self.assertTrue(all(b >= a - 1e-12 for a, b in zip(factors, factors[1:])))
        none = run(rebuild(cohorts={"rights_pass_through": 0.0}))
        self.assertTrue(all(r.pensions.cohort.rights_factor == 1.0 for r in none.records))
        self.assertGreater(RUNS[MODERATE].final.pensions.total / RUNS[MODERATE].final.state.nominal_gdp,
                           none.final.pensions.total / none.final.state.nominal_gdp)


class PublicEmployer(unittest.TestCase):
    def test_cost_is_the_public_employer_share_of_the_increment(self) -> None:
        for record in RUNS[OLD].records:
            m, item = record.contribution_measures, record.exogenous.contributions
            expected = m.total_meur * item.data.public_wage_share * item.data.employer_share(item.year)
            self.assertAlmostEqual(m.public_employer_meur, expected, places=8)
            self.assertAlmostEqual(record.social_contributions, m.frozen_rules_meur + m.total_meur, delta=1e-5)
        self.assertAlmostEqual(RUNS[OLD].final.contribution_measures.mei_rate_pct, 1.2)

    def test_it_worsens_balance_and_debt_without_touching_revenue_rules(self) -> None:
        without = run(rebuild(contributions={"public_employer_cost": False}))
        self.assertGreater(RUNS[MODERATE].final.values["debt_gdp_pct"], without.final.values["debt_gdp_pct"])
        first, other = RUNS[MODERATE].records[0], without.records[0]
        self.assertAlmostEqual(first.expenditure.other - other.expenditure.other,
                               first.contribution_measures.public_employer_meur, delta=2.0)

    def test_without_it_the_aggregate_model_is_version_0_8_1(self) -> None:
        legal = load_exogenous(ROOT / "escenarios" / "ingresos" / "ingresos_legislados_v1.json")
        stored = ROOT / "resultados/motor_0.8.1/ingresos/legislado/results.csv"
        if stored.is_file():
            self.assertEqual(stored.read_text(encoding="utf-8").splitlines(),
                             results_csv(run(legal)).splitlines())


class Integration(unittest.TestCase):
    def test_identities_hold_and_detect_incoherence(self) -> None:
        trajectory = RUNS[MODERATE]
        record, previous = trajectory.records[9], trajectory.records[8].state
        names = [c.name for c in identity_results(record, previous, trajectory.calibration, P)]
        self.assertEqual(sum(n.startswith("cohortes_") for n in names), 7)
        require_identities(record, previous, trajectory.calibration, P)
        accounts, detail = record.pensions, record.pensions.cohort
        retirement = detail.classes["jubilacion"]

        def with_detail(**changes):
            return replace(record, pensions=replace(accounts, cohort=replace(detail, **changes)))

        def with_class(**changes):
            return with_detail(classes={**detail.classes, "jubilacion": replace(retirement, **changes)})

        broken = (
            with_class(entries=retirement.entries + 1000),
            with_class(entry_payroll=retirement.entry_payroll * 1.01),
            with_class(payroll=retirement.payroll * 1.001),
            with_class(transfers_in=retirement.transfers_in + 10),
            replace(record, state=replace(record.state, cohort_means=tuple(
                m * 1.001 for m in record.state.cohort_means))),
            replace(record, expenditure=replace(record.expenditure, social_benefits=record.expenditure.social_benefits
                                                + accounts.total)),
        )
        for case in broken:
            with self.assertRaises(AccountingError):
                require_identities(case, previous, trajectory.calibration, P)

    def test_spending_is_number_times_mean_and_reaches_the_public_accounts(self) -> None:
        for name in COHORT_RUNS:
            for record in RUNS[name].records:
                c = record.pensions.cohort
                self.assertAlmostEqual(record.pensions.expenditure["contributivas_ss"], c.payroll, places=6)
                counts = EXO[name].pensions.cohorts.flows[int(record.period)].counts
                self.assertAlmostEqual(sum(n * m for n, m in zip(counts, c.means)) / 1e6, c.payroll, delta=1e-5)

    def test_lower_spending_means_lower_debt_against_the_same_revenue_rules(self) -> None:
        old, new = RUNS[OLD].final, RUNS[MODERATE].final
        self.assertLess(new.pensions.total / new.state.nominal_gdp, old.pensions.total / old.state.nominal_gdp)
        self.assertLess(new.values["debt_gdp_pct"], old.values["debt_gdp_pct"])
        self.assertEqual(EXO[OLD].contributions.assumptions.measures,
                         EXO[MODERATE].contributions.assumptions.measures)

    def test_stability_determinism_and_non_cohort_pensions(self) -> None:
        for name, trajectory in RUNS.items():
            self.assertEqual(trajectory.periods[-1], "2046", name)
            self.assertEqual(len(trajectory.warnings), 0, name)
        self.assertEqual(results_csv(run(EXO[MODERATE])), results_csv(RUNS[MODERATE]))
        for year in (2030, 2046):
            self.assertEqual(EXO[MODERATE].pensions.year(year).volume_meur, EXO[OLD].pensions.year(year).volume_meur)

    def test_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            write_trajectory(Path(folder), RUNS[MODERATE], EXO[MODERATE], NEUTRAL)
            manifest = json.loads((Path(folder) / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifest["bloque_cohortes"]["factores_de_bajas_por_clase"]), 5)
            text = (Path(folder) / "cohortes.csv").read_text(encoding="utf-8")
            self.assertIn("2046,jubilacion,altas,", text)


if __name__ == "__main__":
    unittest.main()
