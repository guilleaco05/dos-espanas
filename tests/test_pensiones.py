"""Bloque de pensiones: datos, ausencia de doble conteo, integracion fiscal y comportamiento.

Los cambios de revalorizacion, jubilacion o cobertura son supuestos de prueba. No
son politicas de ningun partido.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import MappingProxyType

from motor import load_exogenous, load_initial_state, load_parameters, simulate
from motor import pensions as pen
from motor.checks import identity_results, require_identities
from motor.demography import GROUPS, RetirementShift, build_labour_path, load_demography, shift_profile
from motor.inputs import EXPERIMENTAL_PARAMETERS, PolicyInputs, Shock, apply_blocks
from motor.outputs import write_trajectory
from nucleo_contable.schema import AccountingError, MissingValueError, ValidationError

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "escenarios" / "pensiones"
INITIAL = load_initial_state()
P = load_parameters()
NEUTRAL = PolicyInputs()
DATA = pen.load_pension_data()
EXO = {path.stem: load_exogenous(path) for path in sorted(FOLDER.glob("*.json"))}
RUNS = {name: simulate(INITIAL, P, exo, NEUTRAL) for name, exo in EXO.items()}
CENTRAL = "pensiones_central_v1"
WITHOUT = simulate(INITIAL, P, load_exogenous(ROOT / "escenarios" / "laboral" / "laboral_central_v1.json"), NEUTRAL)


def table(name: str) -> dict[str, dict]:
    return {r["periodo"]: r for r in pen.pension_table(RUNS[name], EXO[name].pensions)}


TABLES = {name: table(name) for name in RUNS}


class Data(unittest.TestCase):
    def test_originals_match_their_hashes(self) -> None:
        manifest = json.loads((ROOT / "data/raw/pensiones/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["descargas"]), 26)
        for item in manifest["descargas"]:
            self.assertEqual(hashlib.sha256((ROOT / item["fichero"]).read_bytes()).hexdigest(), item["sha256"])

    def test_base_year_adds_up(self) -> None:
        base = DATA.base
        execution = base["ejecucion_ss"]
        self.assertAlmostEqual(base["gasto_meur"]["contributivas_ss"],
                               execution["pensiones_contributivas_meur"] + execution["complementos_a_minimos_meur"])
        self.assertAlmostEqual(sum(execution["pensiones_contributivas_por_clase_meur"].values()),
                               execution["pensiones_contributivas_meur"], delta=2)
        self.assertEqual(sum(base["numero_contributivas_por_clase_dic_2025"].values()),
                         base["numero_pensiones"]["contributivas_ss"])
        text = (ROOT / pen.DATASET / "clases_pasivas_monthly.csv").read_text(encoding="utf-8")
        monthly = [float(r["nomina_meur"]) for r in csv.DictReader(io.StringIO(text))]
        self.assertEqual(len(monthly), 12)
        self.assertAlmostEqual(sum(monthly), base["gasto_meur"]["clases_pasivas"], places=3)

    def test_composition_estimate_is_the_mean_of_observed_samples(self) -> None:
        values = [float(r["efecto_composicion_anualizado_pct"]) for r in DATA.composition_samples]
        self.assertEqual(len(values), 3)
        for row in DATA.composition_samples:
            months = int(row["mes_final"]) - int(row["mes_inicial"])
            expected = 100 * ((float(row["media_final_eur_mes"]) / float(row["media_inicial_eur_mes"]))
                              ** (12 / months) - 1)
            self.assertAlmostEqual(float(row["efecto_composicion_anualizado_pct"]), expected, places=6)
        self.assertEqual(EXO[CENTRAL].pensions.composition_start_pct, sum(values) / 3)

    def test_official_references_are_not_model_inputs(self) -> None:
        text = (ROOT / "motor" / "pensions.py").read_text(encoding="utf-8")
        builder = text[text.index("def build_pension_plan"):text.index("# --- cuentas anuales")]
        self.assertNotIn("ageing_report", builder)
        self.assertNotIn("airef", builder)

    def test_cofog_is_not_a_source(self) -> None:
        for series in DATA.manifest["series"].values():
            for source in series["fuentes"]:
                self.assertNotIn("gov_10a_exp", source["url"])


class NoDoubleCounting(unittest.TestCase):
    def test_pensions_are_a_part_of_d62_in_2025(self) -> None:
        row = TABLES[CENTRAL]["2025"]
        d62 = INITIAL.accounts.expenditure.social_benefits
        self.assertEqual(row["prestaciones_totales_meur"], d62)
        self.assertLess(row["gasto_pensiones_meur"], d62)
        self.assertAlmostEqual(row["gasto_pensiones_meur"] + row["otras_prestaciones_meur"], d62, places=6)
        self.assertEqual(INITIAL.accounts.revenue, RUNS[CENTRAL].reference_revenue)

    def test_social_benefits_split_in_every_year_and_scenario(self) -> None:
        for name, run in RUNS.items():
            for record in run.records:
                row = TABLES[name][record.period]
                self.assertAlmostEqual(row["gasto_pensiones_meur"] + row["otras_prestaciones_meur"],
                                       record.expenditure.social_benefits, places=6)
                self.assertGreater(row["otras_prestaciones_meur"], 0)

    def test_the_rest_of_benefits_keeps_the_previous_formula_without_the_pension_share(self) -> None:
        item = EXO[CENTRAL].pensions.year(2025)
        calibration = RUNS[CENTRAL].calibration
        for record in RUNS[CENTRAL].records:
            s = record.state
            factor = 1 + P["theta_ben"] * (s.unemployment_pct - calibration.unemployment_reference_pct) / 100
            expected = (calibration.spending.social_benefits * factor
                        - item.base_total_meur / calibration.potential) * s.pd * s.potential
            self.assertAlmostEqual(record.expenditure.social_benefits - record.pensions.total, expected, places=6)

    def test_expenditure_total_counts_each_line_once(self) -> None:
        for record in RUNS[CENTRAL].records:
            e = record.expenditure
            self.assertAlmostEqual(
                e.government_consumption + e.government_investment + e.social_benefits + e.subsidies
                + e.interest + e.other + e.extraordinary, record.public.total_expenditure, places=6)


class Projection(unittest.TestCase):
    def test_2025_reproduces_observed_counts_and_spending(self) -> None:
        item = EXO[CENTRAL].pensions.year(2025)
        for block in pen.BLOCKS:
            self.assertAlmostEqual(item.pensions_count[block], DATA.base["numero_pensiones"][block], places=4)
            self.assertAlmostEqual(item.volume_meur[block], DATA.base["gasto_meur"][block], places=4)
        self.assertAlmostEqual(item.contributive_pensioners, DATA.base["pensionistas_contributivos_dic_2025"],
                               delta=1)

    def test_pensioners_and_spending_grow_with_ageing(self) -> None:
        rows = TABLES[CENTRAL]
        for early, late in (("2025", "2030"), ("2030", "2035"), ("2035", "2040"), ("2040", "2046")):
            for key in ("pensiones_contributivas_ss", "pensionistas_contributivos", "gasto_pensiones_meur",
                        "gasto_pensiones_pct_pib"):
                self.assertGreater(rows[late][key], rows[early][key], (key, late))

    def test_average_pension_follows_revaluation_and_composition(self) -> None:
        run = RUNS[CENTRAL]
        previous = run.initial_state
        for record in run.records:
            expected = (1 + previous.cpi_inflation_pct / 100) if previous.cpi_inflation_pct > 0 else 1.0
            self.assertAlmostEqual(record.state.pension_revaluation_index / previous.pension_revaluation_index,
                                   expected, places=12)
            previous = record.state

    def test_composition_path(self) -> None:
        plan = EXO[CENTRAL].pensions
        self.assertAlmostEqual(plan.year(2026).composition_pct, plan.composition_start_pct)
        self.assertAlmostEqual(plan.year(2036).composition_pct, 0.6)
        self.assertAlmostEqual(plan.year(2046).composition_pct, 0.6)

    def test_revaluation_rules(self) -> None:
        rule = pen.PensionAssumptions("t")
        self.assertEqual(rule.revaluation_pct(3.0), 3.0)
        self.assertEqual(rule.revaluation_pct(-1.0), 0.0)
        self.assertEqual(replace(rule, revaluation_extra_pp=-0.5).revaluation_pct(3.0), 2.5)
        self.assertEqual(replace(rule, revaluation_fixed_pct=1.0).revaluation_pct(9.0), 1.0)

    def test_retirement_shift_moves_profiles_in_the_declared_direction(self) -> None:
        values = {g: float(100 - 7 * k) for k, g in enumerate(GROUPS)}
        later = shift_profile(values, 1.0, GROUPS)
        self.assertAlmostEqual(later["Y65-69"], values["Y65-69"] + (values["Y60-64"] - values["Y65-69"]) / 5)
        self.assertEqual(later["Y55-59"], values["Y55-59"])
        self.assertLess(shift_profile(values, -1.0, GROUPS)["Y60-64"], values["Y60-64"])
        self.assertEqual(shift_profile(values, 0.0, GROUPS), values)

    def test_retirement_age_moves_pensions_and_activity_together(self) -> None:
        later, base = EXO["jubilacion_mas1_v1"], EXO[CENTRAL]
        self.assertLess(later.pensions.year(2040).pensions_count["contributivas_ss"],
                        base.pensions.year(2040).pensions_count["contributivas_ss"])
        self.assertGreater(build_labour_path(later.labour).year(2040).labour_force_ths,
                           build_labour_path(base.labour).year(2040).labour_force_ths)
        self.assertEqual(later.pensions.year(2026).pensions_count, base.pensions.year(2026).pensions_count)
        only_pensions = apply_blocks(base, base.labour, replace(
            later.pensions.assumptions, retirement_age_moves_activity=False))
        self.assertEqual(only_pensions.series["labour_force_ths"], base.series["labour_force_ths"])

    def test_invalid_blocks_are_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            RetirementShift(4.0, 2027, 2035)
        with self.assertRaises(ValidationError):
            RetirementShift(1.0, 2026, 2035)
        with self.assertRaises(ValidationError):
            pen.pension_assumptions_from_dict({"basis": "t", "pensionistas": 1})
        with self.assertRaises(ValidationError):
            pen.pension_assumptions_from_dict({"basis": "t", "revaluation": {"extra": 1}})
        with self.assertRaises(MissingValueError):
            pen.pension_assumptions_from_dict({})
        with self.assertRaises(MissingValueError):
            EXO[CENTRAL].pensions.year(2048)
        data = json.loads((FOLDER / f"{CENTRAL}.json").read_text(encoding="utf-8"))
        parent = json.loads((ROOT / "escenarios" / "tecnico_constante_v1.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "x.json"
            path.write_text(json.dumps({**parent, "pension_block": data["pension_block"]}), encoding="utf-8")
            with self.assertRaises(ValidationError):
                load_exogenous(path)


class FiscalIntegration(unittest.TestCase):
    def test_pensions_reach_deficit_and_debt(self) -> None:
        with_module, without = RUNS[CENTRAL].final.values, WITHOUT.final.values
        self.assertLess(with_module["primary_balance_gdp_pct"], without["primary_balance_gdp_pct"])
        self.assertLess(with_module["balance_gdp_pct"], without["balance_gdp_pct"])
        self.assertGreater(with_module["debt_gdp_pct"], without["debt_gdp_pct"])
        self.assertGreater(with_module["interest_meur"], without["interest_meur"])

    def test_debt_accumulates_the_deficit(self) -> None:
        run = RUNS[CENTRAL]
        debt = run.initial_state.debt
        for record in run.records:
            debt += -record.public.balance + record.public.sfa
            self.assertAlmostEqual(record.state.debt, debt, delta=1e-4)

    def test_system_balance_uses_the_engine_contributions(self) -> None:
        run = RUNS[CENTRAL]
        observed = DATA.base["ejecucion_ss"]["cotizaciones_sistema_meur"]
        for record in run.records:
            row = TABLES[CENTRAL][record.period]
            self.assertAlmostEqual(
                row["cotizaciones_sistema_ss_meur"],
                observed * record.revenue.social_contributions / run.reference_revenue.social_contributions,
                places=6)
            self.assertAlmostEqual(row["saldo_cotizaciones_menos_contributivas_meur"],
                                   row["cotizaciones_sistema_ss_meur"] - row["gasto_contributivas_ss_meur"],
                                   places=6)

    def test_pension_identities_exist_and_detect_incoherence(self) -> None:
        run = RUNS[CENTRAL]
        record, previous = run.records[8], run.records[7].state
        self.assertEqual(len(identity_results(record, previous, run.calibration, P)), 43)
        require_identities(record, previous, run.calibration, P)
        broken = (
            replace(record, state=replace(record.state,
                                          pension_average_index=record.state.pension_average_index * 1.001)),
            replace(record, expenditure=replace(record.expenditure,
                                                social_benefits=record.expenditure.social_benefits
                                                + record.pensions.total)),
            replace(record, pensions=replace(record.pensions, expenditure=MappingProxyType(
                {**record.pensions.expenditure, "clases_pasivas": 0.0}))),
        )
        for item in broken:
            with self.assertRaises(AccountingError):
                require_identities(item, previous, run.calibration, P)

    def test_engine_without_module_is_unchanged(self) -> None:
        self.assertIsNone(WITHOUT.final.pensions)
        self.assertEqual(WITHOUT.final.state.pension_average_index, 1.0)
        stored = ROOT / "resultados" / "motor_0.7.0" / "laboral" / "laboral_central_v1" / "results.csv"
        if stored.is_file():
            from motor.outputs import results_csv

            self.assertEqual(stored.read_text(encoding="utf-8").splitlines(), results_csv(WITHOUT).splitlines())


class Behaviour(unittest.TestCase):
    """Signos y orden. El tamano no aprueba ni suspende."""

    def order(self, high: str, low: str, keys=("gasto_pensiones_pct_pib",), debt=True) -> None:
        for year in ("2035", "2040", "2046"):
            for key in keys:
                self.assertGreater(TABLES[high][year][key], TABLES[low][year][key], (high, low, key, year))
            if debt:
                self.assertGreater(RUNS[high].record(year).values["debt_gdp_pct"],
                                   RUNS[low].record(year).values["debt_gdp_pct"], (high, low, year))

    def test_revaluation(self) -> None:
        self.order("revalorizacion_mas_v1", CENTRAL)
        self.order(CENTRAL, "revalorizacion_menos_v1")

    def test_average_pension_path(self) -> None:
        keys = ("gasto_pensiones_pct_pib", "pension_media_real_vs_2025")
        self.order("composicion_observada_v1", CENTRAL, keys)
        self.order(CENTRAL, "composicion_nula_v1", keys)

    def test_coverage(self) -> None:
        keys = ("gasto_pensiones_pct_pib", "pensiones_contributivas_ss")
        self.order("cobertura_mas_v1", CENTRAL, keys)
        self.order(CENTRAL, "cobertura_menos_v1", keys)

    def test_retirement_age(self) -> None:
        keys = ("gasto_pensiones_pct_pib", "pensiones_contributivas_ss")
        self.order("jubilacion_menos1_v1", CENTRAL, keys)
        self.order(CENTRAL, "jubilacion_mas1_v1", keys)

    def test_demography_changes_pensions_in_the_expected_direction(self) -> None:
        central = EXO[CENTRAL]
        runs = {}
        for population in ("migracion_baja", "central", "migracion_alta"):
            exo = apply_blocks(central, replace(central.labour, population_scenario=population),
                               central.pensions.assumptions)
            trajectory = simulate(INITIAL, P, exo, NEUTRAL)
            runs[population] = pen.pension_table(trajectory, exo.pensions)[-1]
        self.assertLess(runs["migracion_alta"]["gasto_pensiones_pct_pib"],
                        runs["central"]["gasto_pensiones_pct_pib"])
        self.assertLess(runs["central"]["gasto_pensiones_pct_pib"],
                        runs["migracion_baja"]["gasto_pensiones_pct_pib"])

    def test_scenarios_reach_2046_without_warnings(self) -> None:
        parameters = load_parameters(EXPERIMENTAL_PARAMETERS)
        for name, exo in EXO.items():
            self.assertEqual(RUNS[name].periods[-1], "2046")
            self.assertEqual(RUNS[name].warnings, (), name)
            self.assertEqual(simulate(INITIAL, parameters, exo, NEUTRAL).periods[-1], "2046")

    def test_shocks_die_out_with_indexation(self) -> None:
        """La indexacion cierra un bucle precios-pensiones-demanda: no debe amplificar choques."""
        base = RUNS[CENTRAL]
        for shock in (Shock(demand_pp=-3.0), Shock(inflation_pp=2.0), Shock(energy_price_pp=10.0)):
            other = simulate(INITIAL, P, EXO[CENTRAL].with_shocks({"2027": shock}), NEUTRAL)
            for key in ("output_gap_pct", "inflation_cpi_pct"):
                gaps = [abs(a - b) for a, b in zip(other.series(key), base.series(key))]
                self.assertLess(max(gaps[-5:]), 0.35 * max(gaps), (shock, key))

    def test_deterministic(self) -> None:
        again = simulate(INITIAL, P, load_exogenous(FOLDER / f"{CENTRAL}.json"), NEUTRAL)
        self.assertEqual([r.state for r in again.records], [r.state for r in RUNS[CENTRAL].records])

    def test_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            write_trajectory(Path(folder), RUNS[CENTRAL], EXO[CENTRAL], NEUTRAL)
            text = (Path(folder) / "pensiones.csv").read_text(encoding="utf-8")
            manifest = json.loads((Path(folder) / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(text.splitlines()), 1 + 22 * len(pen.PENSION_COLUMNS))
        self.assertIn("bloque_pensiones", manifest)


class HoursDefinition(unittest.TestCase):
    def test_level_of_hours_per_worker_does_not_affect_the_economy(self) -> None:
        """Usar horas CN por ocupado EPA (+2,2 %) solo cambia niveles de horas y productividad."""
        factor = float(load_demography().hours[2025]["horas_totales_miles"]) / (
            INITIAL.employment_ths * INITIAL.hours_per_worker)
        self.assertGreater(factor, 1.01)
        exo = load_exogenous(ROOT / "escenarios" / "laboral" / "laboral_central_v1.json")
        hours = exo.series["hours_per_worker"]
        scaled = exo.with_series(replace(hours, values=tuple(v * factor for v in hours.values)))
        other = simulate(replace(INITIAL, hours_per_worker=INITIAL.hours_per_worker * factor), P, scaled, NEUTRAL)
        for key in ("gdp_real_meur_2025", "unemployment_pct", "inflation_cpi_pct", "debt_gdp_pct"):
            for a, b in zip(other.series(key), WITHOUT.series(key)):
                self.assertAlmostEqual(a, b, delta=1e-6 * max(1.0, abs(b)))


if __name__ == "__main__":
    unittest.main()
