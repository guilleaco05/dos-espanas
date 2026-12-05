"""Correccion 0.8.3: viudedad por fallecimientos, resto de diciembre a diciembre y retraso."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path

from motor import cohorts as coh
from motor import load_exogenous, load_initial_state, load_parameters, simulate
from motor.checks import identity_results, require_identities
from motor.demography import RetirementShift
from motor.inputs import PolicyInputs, apply_blocks
from motor.widowhood import DATASET, load_correction_data, survivor_potential
from nucleo_contable.schema import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import correccion_normaliza as normaliser  # noqa: E402
from pensiones_normaliza import sidecars  # noqa: E402

INITIAL = load_initial_state()
P = load_parameters()
DATA = load_correction_data()
VARIANTS = ("cohortes_moderada", "cohortes_salarios", "cohortes_contenida")


def scenario(name: str):
    return load_exogenous(ROOT / "escenarios" / "cohortes" / f"{name}.json")


def run(exogenous):
    return simulate(INITIAL, P, exogenous, PolicyInputs())


EXO = {n: scenario(n) for v in VARIANTS for n in (f"{v}_v1", f"{v}_v2")}
RUNS = {n: run(e) for n, e in EXO.items()}
MODERATE = "cohortes_moderada_v2"
PLAN = EXO[MODERATE].pensions.cohorts


def with_changes(*, cohorts=None, **pension_changes):
    base = EXO[MODERATE]
    assumptions = replace(base.pensions.assumptions, **pension_changes)
    if cohorts:
        assumptions = replace(assumptions, cohorts=replace(assumptions.cohorts, **cohorts))
    return apply_blocks(base, base.labour, assumptions)


def table(name: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO((ROOT / DATASET / name).read_text(encoding="utf-8"))))


class Datos(unittest.TestCase):
    def test_originales_coinciden_con_su_huella(self) -> None:
        metas = normaliser.raw_files()
        self.assertEqual(len(metas), 5)
        for meta in metas.values():
            self.assertTrue(meta["url_peticion"].startswith("https://"))
            self.assertEqual(hashlib.sha256((ROOT / meta["fichero"]).read_bytes()).hexdigest(), meta["sha256"])

    def test_la_normalizacion_es_reproducible(self) -> None:
        book = sidecars()["ss_libro_pensiones_202610"]
        flows, payroll = normaliser.flows_by_sex(book), normaliser.monthly_payroll(book)
        rates = normaliser.revaluation(normaliser.raw_files())
        for name, rows in (("movimientos_sexo.csv", flows), ("nomina_mensual.csv", payroll),
                           ("resto_diciembre.csv", normaliser.december_residual(flows, payroll, rates))):
            stored = [list(r.values()) for r in table(name)]
            self.assertEqual(stored, [[str(v) for v in row] for row in rows], name)

    def test_revalorizacion_general_del_boe(self) -> None:
        self.assertEqual(dict(DATA.revaluation_pct), {2023: 8.5, 2024: 3.8, 2025: 2.8, 2026: 2.7})

    def test_estado_civil_es_una_proporcion(self) -> None:
        self.assertTrue(all(0.0 <= v <= 1.0 for v in DATA.married_share.values()))
        self.assertEqual(DATA.married_share["F", 10], 0.0)
        self.assertGreater(DATA.married_share["M", 82], DATA.married_share["F", 82])

    def test_diferencia_de_edad_es_la_media_observada(self) -> None:
        gaps = [float(r["diferencia"]) for r in table("edad_matrimonio.csv")]
        self.assertAlmostEqual(DATA.age_gap_years, sum(gaps) / len(gaps))

    def test_el_resto_usa_solo_2024_y_2025(self) -> None:
        self.assertEqual(sorted(DATA.december), [2023, 2024, 2025])  # ningun anio 2026
        self.assertAlmostEqual(DATA.residual_pct(),
                               (DATA.december[2024]["resto_pct"] + DATA.december[2025]["resto_pct"]) / 2)
        self.assertAlmostEqual(PLAN.residual_start_pct, DATA.residual_pct())

    def test_el_resto_cierra_la_ecuacion_del_modelo(self) -> None:
        for year in (2023, 2024, 2025):
            before, after = DATA.payroll[f"{year - 1}-12-31", "total"][1], DATA.payroll[f"{year}-12-31", "total"][1]
            entry = DATA.flows[str(year), "alta", "T", "total"]
            exit_ = DATA.flows[str(year), "baja", "T", "total"]
            kept = (1 + DATA.revaluation_pct[year] / 100) * before - exit_[0] * exit_[1] / 1e6
            rebuilt = kept * (1 + DATA.december[year]["resto_pct"] / 100) + entry[0] * entry[1] / 1e6
            self.assertAlmostEqual(rebuilt, after, delta=0.02)

    def test_meses_de_2025_deducidos_cuadran_con_diciembre(self) -> None:
        # El 1 de enero de 2025 tiene las pensiones del 31 de diciembre de 2024.
        self.assertAlmostEqual(DATA.payroll["2025-01-01", "total"][0], DATA.payroll["2024-12-31", "total"][0],
                               delta=1.0)

    def test_variacion_interanual_de_octubre(self) -> None:
        growth = DATA.payroll["2026-10-01", "total"][1] / DATA.payroll["2025-10-01", "total"][1] - 1
        self.assertAlmostEqual(100 * growth, 6.3189, places=3)

    def test_traslados_no_estan_en_las_altas(self) -> None:
        for kind in coh.CLASSES:
            self.assertGreater(DATA.flows["2025", "alta", "T", kind][0], 0)
        total = sum(DATA.flows["2025", "alta", "T", k][0] for k in coh.CLASSES)
        self.assertAlmostEqual(total, DATA.flows["2025", "alta", "T", "total"][0], delta=0.5)


class Potencial(unittest.TestCase):
    @staticmethod
    def deaths(sex, age, value=100.0):
        return lambda s, a: value if (s, a) == (sex, age) else 0.0

    def test_muere_un_hombre_y_queda_una_mujer_mas_joven(self) -> None:
        result = survivor_potential(self.deaths("M", 80), 2.0)
        self.assertAlmostEqual(result["F"][78], 100.0)
        self.assertEqual(sum(result["M"]), 0.0)

    def test_muere_una_mujer_y_queda_un_hombre_mayor(self) -> None:
        result = survivor_potential(self.deaths("F", 80), 2.0)
        self.assertAlmostEqual(result["M"][82], 100.0)

    def test_diferencia_fraccionaria_y_extremos_no_pierden_personas(self) -> None:
        result = survivor_potential(self.deaths("M", 80), 2.25)
        self.assertAlmostEqual(result["F"][77], 25.0)
        self.assertAlmostEqual(result["F"][78], 75.0)
        for sex, age in (("F", 100), ("M", 16)):
            self.assertAlmostEqual(sum(map(sum, survivor_potential(self.deaths(sex, age), 5.0).values())), 100.0)

    def test_diferencia_absurda(self) -> None:
        with self.assertRaises(ValidationError):
            survivor_potential(self.deaths("M", 80), 40.0)


class Viudedad(unittest.TestCase):
    def test_flujos_sinteticos_sin_bajas_forzadas(self) -> None:
        previous, target, extra = [0.0] * coh.CELLS, [0.0] * coh.CELLS, [0.0] * coh.CELLS
        previous[coh.cell(coh.WIDOWHOOD, 1, 80)] = 100.0
        extra[coh.cell(coh.WIDOWHOOD, 1, 81)] = 7.0
        flows = coh.demographic_flows(previous, target, lambda s, a: 0.1, [1.0] * 5, extra)
        self.assertAlmostEqual(flows.counts[coh.cell(coh.WIDOWHOOD, 1, 81)], 97.0)  # el perfil (0) no recorta
        self.assertAlmostEqual(sum(flows.deaths), 10.0)
        self.assertEqual(sum(flows.other_exits), 0.0)
        self.assertAlmostEqual(sum(flows.entries), 7.0)

    def test_las_proporciones_reproducen_las_altas_de_2025(self) -> None:
        self.assertEqual(set(PLAN.widow_ratios), {"M", "F"})
        self.assertAlmostEqual(sum(DATA.observed_entries(2025).values()),
                               DATA.flows["2025", "alta", "T", "viudedad"][0])
        self.assertTrue(all(0.0 < v < 1.0 for v in PLAN.widow_ratios.values()))

    def test_bajas_del_primer_anio_calibradas(self) -> None:
        widow = RUNS[MODERATE].record("2026").pensions.cohort.classes["viudedad"]
        self.assertAlmostEqual(widow.deaths + widow.other_exits, DATA.flows["2025", "baja", "T", "viudedad"][0],
                               delta=1.0)

    def test_la_cobertura_no_mueve_la_viudedad(self) -> None:
        shifted = with_changes(retirement_age=RetirementShift(1.0, 2027, 2035)).pensions.cohorts
        for year in (2026, 2035, 2046):
            self.assertEqual(shifted.widow_entries[year], PLAN.widow_entries[year])

    def test_las_altas_dependen_de_la_diferencia_de_edad(self) -> None:
        other = with_changes(cohorts={"widow_age_gap_years": 5.0}).pensions.cohorts
        self.assertNotEqual(other.widow_entries[2035], PLAN.widow_entries[2035])

    def test_opciones_invalidas(self) -> None:
        for changes in ({"widowhood": "otra"}, {"residual_basis": "otra"}, {"widow_age_gap_years": 2.0},
                        {"widow_ratio_change_pct": 1.0}, {"delay_pension_pct_per_year": -1.0},
                        {"delay_pension_pct_per_year": 20.0}):
            with self.assertRaises(ValidationError, msg=str(changes)):
                coh.CohortAssumptions(**changes)


class Identidades(unittest.TestCase):
    def test_todas_las_identidades_de_las_variantes_corregidas(self) -> None:
        for variant in VARIANTS:
            trajectory = RUNS[f"{variant}_v2"]
            previous = trajectory.initial_state
            for record in trajectory.records:
                require_identities(record, previous, trajectory.calibration, P)
                previous = record.state

    def test_identidades_nuevas_presentes(self) -> None:
        trajectory = RUNS[MODERATE]
        record, previous = trajectory.records[1], trajectory.records[0].state
        names = {c.name for c in identity_results(record, previous, trajectory.calibration, P)}
        self.assertLessEqual({"clase_stock_encadenado", "clase_nomina_por_flujos",
                              "viudedad_altas_segun_fallecimientos", "viudedad_sin_traslados"}, names)

    def test_altas_bajas_traslados_y_stock_por_categoria(self) -> None:
        for variant in VARIANTS:
            stock = {k: sum(PLAN.base_counts[i] for i in coh.block(j)) for j, k in enumerate(coh.CLASSES)}
            for record in RUNS[f"{variant}_v2"].records:
                detail = record.pensions.cohort
                for kind, c in detail.classes.items():
                    self.assertAlmostEqual(c.previous, stock[kind], delta=1e-5)
                    self.assertAlmostEqual(c.previous - c.deaths - c.other_exits - c.transfers_out
                                           + c.transfers_in + c.entries, c.stock, delta=1e-5)
                    kept = c.previous_payroll - c.exit_payroll - c.transfer_out_payroll + c.transfer_in_payroll
                    self.assertAlmostEqual(kept + c.uprating_payroll + c.entry_payroll, c.payroll, delta=1e-5)
                    self.assertGreaterEqual(min(c.deaths, c.other_exits, c.entries, c.stock), 0.0)
                    stock[kind] = c.stock
                self.assertAlmostEqual(detail.total("transfers_in"), detail.total("transfers_out"), delta=1e-6)
                self.assertAlmostEqual(detail.total("transfer_in_payroll"), detail.total("transfer_out_payroll"),
                                       delta=1e-6)
                self.assertAlmostEqual(record.pensions.expenditure["contributivas_ss"], detail.payroll)

    def test_los_escenarios_v1_reproducen_la_0_8_2(self) -> None:
        path = ROOT / "resultados" / "motor_0.8.2" / "cohortes" / "comparacion.csv"
        stored = {(r["modelo"], r["periodo"]): float(r["debt_gdp_pct"])
                  for r in csv.DictReader(io.StringIO(path.read_text(encoding="utf-8")))}
        for variant in VARIANTS:
            for year in ("2026", "2046"):
                self.assertAlmostEqual(RUNS[f"{variant}_v1"].record(year).values["debt_gdp_pct"],
                                       stored[f"{variant}_v1", year], places=5)

    def test_v2_solo_cambia_las_dos_reglas_corregidas(self) -> None:
        for variant in VARIANTS:
            old, new = (EXO[f"{variant}_{v}"].pensions.assumptions for v in ("v1", "v2"))
            restored = replace(new.cohorts, widowhood="cobertura", residual_basis="intraanual")
            self.assertEqual(restored, old.cohorts)
            self.assertEqual(replace(new, cohorts=old.cohorts, basis=old.basis), old)

    def test_determinismo(self) -> None:
        again = run(scenario(MODERATE))
        self.assertEqual(again.record("2046").values, RUNS[MODERATE].record("2046").values)


class Retraso(unittest.TestCase):
    SHIFT = RetirementShift(1.0, 2027, 2035)

    def test_sin_cambio_de_edad_no_hay_efecto(self) -> None:
        trajectory = run(with_changes(cohorts={"delay_pension_pct_per_year": coh.LEGAL_DELAY_BONUS_PCT}))
        self.assertEqual(trajectory.record("2046").values, RUNS[MODERATE].record("2046").values)

    def test_solo_sube_la_pension_inicial_de_jubilacion(self) -> None:
        flat = with_changes(retirement_age=self.SHIFT).pensions.cohorts
        raised = with_changes(retirement_age=self.SHIFT,
                              cohorts={"delay_pension_pct_per_year": 4.0}).pensions.cohorts
        self.assertAlmostEqual(raised.delay_factor(2046), 1.04)
        self.assertAlmostEqual(raised.delay_factor(2026), 1.0)
        for kind in range(len(coh.CLASSES)):
            ratio = raised.entry_pension(kind, 0, 2046, 1.0) / flat.entry_pension(kind, 0, 2046, 1.0)
            self.assertAlmostEqual(ratio, 1.04 if kind == coh.RETIREMENT else 1.0)
        self.assertEqual(raised.flows[2046].counts, flat.flows[2046].counts)

    def test_gasto_y_deuda_coherentes(self) -> None:
        results = []
        for pct in (0.0, coh.LEGAL_ACCRUAL_POINTS_PER_YEAR, coh.LEGAL_DELAY_BONUS_PCT):
            trajectory = run(with_changes(retirement_age=self.SHIFT, cohorts={"delay_pension_pct_per_year": pct}))
            previous = trajectory.initial_state
            for record in trajectory.records:
                require_identities(record, previous, trajectory.calibration, P)
                previous = record.state
            results.append(trajectory.record("2046"))
        spending = [r.pensions.total for r in results]
        self.assertEqual(spending, sorted(spending))
        self.assertEqual(len({r.pensions.cohort.classes["jubilacion"].stock for r in results}), 1)

    def test_parametros_legales(self) -> None:
        self.assertAlmostEqual(coh.LEGAL_ACCRUAL_POINTS_PER_YEAR, 2.28)
        self.assertEqual(coh.LEGAL_DELAY_BONUS_PCT, 4.0)
        raw = (ROOT / "data" / "raw" / "ingresos_pensiones" / "boe" / "BOE-A-2015-11724_consolidado.xml")
        text = raw.read_text(encoding="utf-8")
        for fragment in ("0,19 por ciento", "4 por ciento por cada"):
            self.assertIn(fragment, text)


class Manifiesto(unittest.TestCase):
    def test_huellas_de_cohortes_v2(self) -> None:
        manifest = json.loads((ROOT / DATASET / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["ficheros_sha256"]), 7)


if __name__ == "__main__":
    unittest.main()
