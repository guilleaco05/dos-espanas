"""Ingresos legislados de pensiones: calendarios legales, bases, doble conteo e integracion.

Las sensibilidades son hipotesis de prueba. No son politicas de ningun partido.
"""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from dataclasses import replace
from pathlib import Path

from motor import load_exogenous, load_initial_state, load_parameters, simulate
from motor import contributions as con
from motor.checks import identity_results, require_identities
from motor.inputs import PolicyInputs
from motor.outputs import results_csv, write_trajectory
from motor.pensions import pension_table
from nucleo_contable.schema import AccountingError, MissingValueError, OutOfScopeError, ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import ingresos_normaliza as normaliser  # noqa: E402

INITIAL = load_initial_state()
P = load_parameters()
NEUTRAL = PolicyInputs()
DATA = con.load_contribution_data()
CURRENT_EXO = load_exogenous(ROOT / "escenarios" / "pensiones" / "pensiones_central_v1.json")
LEGAL_EXO = load_exogenous(ROOT / "escenarios" / "ingresos" / "ingresos_legislados_v1.json")
CURRENT = simulate(INITIAL, P, CURRENT_EXO, NEUTRAL)
LEGAL = simulate(INITIAL, P, LEGAL_EXO, NEUTRAL)
YEARS = range(2026, 2047)


def variant(**changes):
    assumptions = replace(LEGAL_EXO.contributions.assumptions, **changes)
    return replace(LEGAL_EXO, contributions=con.build_contribution_plan(assumptions))


def run(exogenous):
    return simulate(INITIAL, P, exogenous, NEUTRAL)


def item(year: int, **changes) -> con.ContributionYear:
    return con.ContributionYear(year, DATA, con.ContributionAssumptions("prueba", **changes))


def accounts(year: int, cap_index=1.0, wage=1.0, compensation=1.0, **changes) -> con.ContributionAccounts:
    return con.contribution_accounts(item(year, **changes), cap_index=cap_index, wage_ratio=wage,
                                     compensation_ratio=compensation)


class Sources(unittest.TestCase):
    def test_originals_match_their_hashes(self) -> None:
        manifest = json.loads((ROOT / "data/raw/ingresos_pensiones/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["descargas"]), 10)
        for entry in manifest["descargas"]:
            raw = (ROOT / entry["fichero"]).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), entry["sha256"], entry["fichero"])

    def test_processed_legal_parameters_come_from_the_official_text(self) -> None:
        extracted = normaliser.legal_parameters(normaliser.sidecars())
        stored = dict(DATA.legal)
        self.assertEqual(json.loads(json.dumps(extracted)), stored)

    def test_norms_used_are_in_force(self) -> None:
        for path in (ROOT / "data/raw/ingresos_pensiones/boe").glob("BOE-A-202?-*.xml"):
            self.assertNotEqual(ET.parse(path).getroot().findtext("metadatos/estatus_derogacion"), "S", path.name)
        for name in ("mei", "solidaridad", "tope_maximo"):
            self.assertTrue(DATA.legal[name]["fuente"]["norma"].startswith("BOE-A-"))
            self.assertEqual(DATA.legal[name]["fuente"]["publicacion"], "20230317")


class LegalCalendars(unittest.TestCase):
    def test_mei_scale(self) -> None:
        expected = {2023: 0.6, 2024: 0.7, 2025: 0.8, 2026: 0.9, 2027: 1.0, 2028: 1.1, 2029: 1.2}
        for year, rate in expected.items():
            self.assertEqual(DATA.mei_rate(year), rate, year)
        self.assertTrue(all(DATA.mei_rate(y) == 1.2 for y in range(2030, 2051)))
        with self.assertRaises(ValidationError):
            DATA.mei_rate(2051)
        split = DATA.legal["mei"]["por_anio"]["2029"]
        self.assertEqual((split["empresa"], split["trabajador"]), (1.0, 0.2))

    def test_solidarity_scale(self) -> None:
        self.assertEqual(DATA.solidarity_rates(2024), (0, 0, 0))
        self.assertEqual(DATA.solidarity_rates(2025), (0.92, 1.0, 1.17))
        self.assertEqual(DATA.solidarity_rates(2026), (1.15, 1.25, 1.46))
        self.assertEqual(DATA.solidarity_rates(2035), (3.21, 3.5, 4.08))
        for year in (2045, 2046, 2060):
            self.assertEqual(DATA.solidarity_rates(year), (5.5, 6.0, 7.0))
        for year in range(2025, 2045):
            for now, later in zip(DATA.solidarity_rates(year), DATA.solidarity_rates(year + 1)):
                self.assertLess(now, later)
        self.assertEqual(DATA.legal["solidaridad"]["tramos_sobre_tope"], [0.0, 0.10, 0.50])

    def test_maximum_base_rule(self) -> None:
        published = 5101.20 / 4909.50
        self.assertAlmostEqual(item(2026).cap_index(1.0, 9.9), published, places=12)  # cuantia publicada
        self.assertAlmostEqual(item(2027).cap_index(published, 2.0), published * 1.032, places=12)
        self.assertAlmostEqual(item(2027).cap_index(1.0, -1.5), 1.012, places=12)  # suelo 0 del art. 58.3
        self.assertAlmostEqual(item(2050).cap_index(1.0, 2.0), 1.032, places=12)
        self.assertAlmostEqual(item(2051).cap_index(1.0, 2.0), 1.020, places=12)  # fin de la DT 38

    def test_general_rates(self) -> None:
        self.assertEqual(DATA.legal["tipos_generales_2026"]["pct"], {
            "contingencias_comunes": 28.3, "desempleo": 7.05, "fogasa": 0.2, "formacion_profesional": 0.7})


class Bases(unittest.TestCase):
    def test_mei_base_reproduces_2025_collection(self) -> None:
        self.assertAlmostEqual(DATA.mei_accrual_rate_2025_pct, (0.7 + 11 * 0.8) / 12, places=12)
        base = item(2026).mei_base_2025_meur
        self.assertAlmostEqual(base * DATA.mei_accrual_rate_2025_pct / 100, 4934.81, places=6)
        self.assertLess(base, DATA.calibration["remuneracion_asalariados_meur"]["2025"])

    def test_salary_tail_is_exact_at_published_brackets(self) -> None:
        rows = [(0.0, 10.0, 100.0), (1.0, 6.0, 120.0), (3.0, 2.0, 90.0)]
        tail = con.salary_tail(rows, 10.0)
        self.assertEqual(tail.knots, ((10.0, 210.0 - 10.0 * 8), (30.0, 90.0 - 30.0 * 2)))
        self.assertAlmostEqual(tail.excess(10.0), 130.0)
        self.assertAlmostEqual(tail.excess(30.0), 30.0)

    def test_salary_tail_decreases_and_does_not_extrapolate(self) -> None:
        low, high = DATA.tail.knots[0][0], DATA.tail.knots[-1][0]
        grid = [low * (high / low) ** (k / 60) for k in range(61)]
        grid[-1] = high
        values = [DATA.tail.excess(x) for x in grid]
        self.assertTrue(all(a > b > 0 for a, b in zip(values, values[1:])))
        for outside in (low * 0.9, high * 1.1):
            with self.assertRaises(ValidationError):
                DATA.tail.excess(outside)

    def test_solidarity_bands(self) -> None:
        flat = con.solidarity_quota_share(DATA, (1.0, 1.0, 1.0), 1.0)
        cap = 4909.5 * 12 / DATA.wage_growth_2025
        self.assertAlmostEqual(flat, 0.01 * DATA.tail.share(cap), places=14)  # tipo unico = todo el exceso
        self.assertEqual(con.solidarity_quota_share(DATA, (0, 0, 0), 1.0), 0)
        self.assertLess(con.solidarity_quota_share(DATA, (1, 1, 1), 1.1), flat)  # tope mas alto, menos exceso

    def test_2025_solidarity_estimate_against_press_check(self) -> None:
        estimate = accounts(2026).solidarity_frozen_meur
        self.assertAlmostEqual(estimate, 522.65, delta=0.1)
        # Contraste, no calibracion: la cifra de prensa anualizada es 460,8 M EUR.
        self.assertLess(abs(estimate / (422.41 * 12 / 11) - 1), 0.15)

    def test_only_the_increment_over_2025_rules_is_added(self) -> None:
        nothing = accounts(2040, cap_index=1.3, wage=1.1, compensation=1.5, measures=())
        self.assertEqual((nothing.total_meur, nothing.relative_cap, nothing.mei_rate_pct), (0, 1.0, 0.8))
        mei = accounts(2030, compensation=1.2, measures=("mei",))
        self.assertAlmostEqual(mei.total_meur, 0.004 * item(2030).mei_base_2025_meur * 1.2, places=6)
        self.assertEqual((mei.cap_extra_base_meur, mei.solidarity_meur), (0, 0))

    def test_cap_moves_base_and_solidarity_in_opposite_directions(self) -> None:
        higher = accounts(2030, cap_index=1.10, measures=("base_maxima",))
        self.assertGreater(higher.cap_extra_base_meur, 0)
        self.assertLess(higher.solidarity_meur, 0)
        self.assertGreater(higher.total_meur, 0)
        self.assertAlmostEqual(higher.cap_pension_meur, higher.cap_extra_base_meur * (28.3 + 0.8) / 100, places=8)
        self.assertAlmostEqual(higher.cap_other_meur, higher.cap_extra_base_meur * (7.05 + 0.2 + 0.7) / 100,
                               places=8)
        # Si el salario sube igual que el tope, no hay base adicional.
        same = accounts(2030, cap_index=1.10, wage=1.10)
        self.assertAlmostEqual(same.cap_extra_base_meur, 0, places=8)
        lower = accounts(2030, cap_index=1.0, wage=1.05, measures=("base_maxima",))
        self.assertLess(lower.cap_extra_base_meur, 0)

    def test_mei_applies_to_the_extra_base_once(self) -> None:
        both = accounts(2030, cap_index=1.10, measures=("mei", "base_maxima"))
        cap_only = accounts(2030, cap_index=1.10, measures=("base_maxima",))
        mei_only = accounts(2030, measures=("mei",))
        cross = both.total_meur - cap_only.total_meur - mei_only.total_meur
        self.assertAlmostEqual(cross, 0.004 * cap_only.cap_extra_base_meur, places=6)

    def test_linearity_and_collection(self) -> None:
        one = accounts(2035, cap_index=1.2, wage=1.1)
        double = accounts(2035, cap_index=1.2, wage=1.1, compensation=2.0)
        half = accounts(2035, cap_index=1.2, wage=1.1, collection_ratio=0.5)
        self.assertAlmostEqual(double.total_meur, 2 * one.total_meur, places=6)
        self.assertAlmostEqual(half.total_meur, 0.5 * one.total_meur, places=6)

    def test_assumptions_are_validated(self) -> None:
        for bad in ({"measures": ("reta",)}, {"collection_ratio": 1.2}, {"excess_mass_scale": 0.0},
                    {"mei_calibration_rate_pct": -1.0}):
            with self.assertRaises(ValidationError):
                con.ContributionAssumptions("prueba", **bad)
        with self.assertRaises(MissingValueError):
            con.contribution_assumptions_from_dict({})
        with self.assertRaises(ValidationError):
            con.contribution_assumptions_from_dict({"basis": "x", "tipo_mei": 2.0})  # los tipos son legales


class Integration(unittest.TestCase):
    def test_no_measures_equals_current_scenario(self) -> None:
        for exogenous in (variant(measures=()), variant(collection_ratio=0.0)):
            same = results_csv(run(exogenous)).replace(exogenous.scenario_id, CURRENT.scenario_id)
            self.assertEqual(same, results_csv(CURRENT))

    def test_current_scenario_reproduces_version_0_8_0(self) -> None:
        stored = ROOT / "resultados/motor_0.8.0/pensiones/pensiones_central_v1/results.csv"
        if stored.is_file():
            self.assertEqual(stored.read_text(encoding="utf-8").splitlines(), results_csv(CURRENT).splitlines())

    def test_revenue_and_household_income_use_the_same_increment_once(self) -> None:
        for record in LEGAL.records:
            m = record.contribution_measures
            self.assertAlmostEqual(record.revenue.social_contributions, m.frozen_rules_meur + m.total_meur,
                                   delta=1e-5)
            self.assertAlmostEqual(record.social_contributions, record.revenue.social_contributions, delta=1e-5)
            self.assertAlmostEqual(m.total_meur, m.mei_meur + m.solidarity_meur + m.cap_pension_meur
                                   + m.cap_other_meur, places=8)
            self.assertGreater(m.total_meur, 0)

    def test_identities_exist_and_detect_incoherence(self) -> None:
        record, previous = LEGAL.records[8], LEGAL.records[7].state
        self.assertEqual(len(identity_results(record, previous, LEGAL.calibration, P)), 46)
        require_identities(record, previous, LEGAL.calibration, P)
        m = record.contribution_measures
        broken = (
            replace(record, revenue=replace(record.revenue,
                                            social_contributions=record.revenue.social_contributions + m.total_meur)),
            replace(record, contribution_measures=replace(m, mei_meur=m.mei_meur * 2)),
            replace(record, contribution_measures=replace(m, solidarity_meur=0.0)),
            replace(record, state=replace(record.state, max_base_index=record.state.max_base_index * 1.01)),
        )
        for case in broken:
            with self.assertRaises(AccountingError):
                require_identities(case, previous, LEGAL.calibration, P)

    def test_fiscal_effect_reaches_balance_and_debt(self) -> None:
        for year in YEARS:
            before, after = CURRENT.record(year).values, LEGAL.record(year).values
            self.assertGreater(after["social_contributions_gdp_pct"], before["social_contributions_gdp_pct"])
            self.assertGreater(after["balance_gdp_pct"], before["balance_gdp_pct"])
            self.assertLess(after["debt_meur"], before["debt_meur"])
        self.assertLess(LEGAL.final.values["debt_gdp_pct"], CURRENT.final.values["debt_gdp_pct"] - 4)
        # Incidencia supuesta: la cuota reduce la renta disponible.
        self.assertLess(LEGAL.final.values["disposable_income_real_meur_2025"],
                        CURRENT.final.values["disposable_income_real_meur_2025"])

    def test_spending_rules_are_untouched(self) -> None:
        self.assertEqual(LEGAL_EXO.pensions.assumptions, CURRENT_EXO.pensions.assumptions)
        self.assertEqual(LEGAL_EXO.pensions.years, CURRENT_EXO.pensions.years)
        previous = LEGAL.initial_state
        for record in LEGAL.records:
            expected = LEGAL_EXO.pensions.assumptions.revaluation_pct(previous.cpi_inflation_pct)
            self.assertEqual(record.pensions.revaluation_pct, expected)
            self.assertEqual(record.pensions.composition_pct,
                             CURRENT.record(record.period).pensions.composition_pct)
            previous = record.state

    def test_system_balance_includes_only_social_security_measures(self) -> None:
        rows = {r["periodo"]: r for r in pension_table(LEGAL, LEGAL_EXO.pensions)}
        record = LEGAL.final
        m = record.contribution_measures
        base = LEGAL_EXO.pensions.year(2025).system_contributions_base_meur
        frozen = base * m.frozen_rules_meur / LEGAL.reference_revenue.social_contributions
        self.assertAlmostEqual(rows["2046"]["cotizaciones_sistema_ss_meur"], frozen + m.system_meur, places=4)
        self.assertEqual(rows["2046"]["cotizaciones_medidas_sistema_meur"], m.system_meur)
        self.assertGreater(m.cap_other_meur, 0)  # desempleo, FOGASA y FP quedan fuera del sistema

    def test_cap_path_follows_the_law_on_simulated_inflation(self) -> None:
        previous = LEGAL.initial_state
        for record in LEGAL.records:
            expected = LEGAL_EXO.contributions.year(record.period).cap_index(
                previous.max_base_index, previous.cpi_inflation_pct)
            self.assertAlmostEqual(record.state.max_base_index, expected, places=12)
            previous = record.state

    def test_runs_are_deterministic_and_complete(self) -> None:
        self.assertEqual(LEGAL.periods[-1], "2046")
        self.assertEqual(results_csv(run(LEGAL_EXO)), results_csv(LEGAL))
        self.assertEqual(len(LEGAL.warnings), 0)
        coherent = run(load_exogenous(ROOT / "escenarios/ingresos/ingresos_legislados_demanda_coherente_v1.json"))
        self.assertEqual(len(coherent.warnings), 0)

    def test_scope(self) -> None:
        with self.assertRaises(MissingValueError):
            LEGAL_EXO.contributions.year(2025)
        test_mode = load_exogenous(ROOT / "escenarios" / "pensiones" / "pensiones_central_v1.json")
        self.assertIsNone(test_mode.contributions)
        with self.assertRaises((OutOfScopeError, ValidationError)):
            simulate(INITIAL, P, replace(LEGAL_EXO, mode=type(LEGAL_EXO.mode).TEST), NEUTRAL)

    def test_outputs_trace_law_and_hypotheses(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            write_trajectory(Path(folder), LEGAL, LEGAL_EXO, NEUTRAL)
            manifest = json.loads((Path(folder) / "manifest.json").read_text(encoding="utf-8"))
            block = manifest["bloque_ingresos_legislados"]
            self.assertEqual(block["hipotesis"]["collection_ratio"], 1.0)
            self.assertEqual(block["normas"]["mei"]["norma"], "BOE-A-2023-6967")
            text = (Path(folder) / "ingresos_legislados.csv").read_text(encoding="utf-8")
            self.assertIn("2046,tipo_mei_pct,1.2,% de la base,legal", text)


if __name__ == "__main__":
    unittest.main()
