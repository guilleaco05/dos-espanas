"""Bloque demografico y laboral: datos, construccion, integracion y comportamiento.

Las trayectorias de actividad y horas son supuestos de prueba. Ninguna es una
prevision ni un escenario de gobierno.
"""

from __future__ import annotations

import hashlib
import json
import math
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from motor import load_exogenous, load_initial_state, load_parameters, simulate
from motor import demography as demo
from motor.checks import require_identities
from motor.inputs import EXPERIMENTAL_PARAMETERS, PolicyInputs, SeriesType, Shock
from motor.outputs import write_trajectory
from nucleo_contable.schema import AccountingError, MissingValueError, ValidationError

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "escenarios" / "laboral"
INITIAL = load_initial_state()
P = load_parameters()
NEUTRAL = PolicyInputs()
DATA = demo.load_demography()
EXO = {path.stem: load_exogenous(path) for path in sorted(FOLDER.glob("*.json"))}
RUNS = {name: simulate(INITIAL, P, exo, NEUTRAL) for name, exo in EXO.items()}
PATHS = {name: demo.build_labour_path(exo.labour) for name, exo in EXO.items()}
CENTRAL = "laboral_central_v1"


def table(name: str) -> dict[str, dict]:
    return {r["periodo"]: r for r in demo.labour_table(RUNS[name], PATHS[name])}


class Data(unittest.TestCase):
    def test_originals_match_their_hashes(self) -> None:
        manifest = json.loads((ROOT / "data/raw/demografia/manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["descargas"]), 11)
        for item in manifest["descargas"]:
            self.assertEqual(hashlib.sha256((ROOT / item["fichero"]).read_bytes()).hexdigest(), item["sha256"])
            self.assertTrue(item["url_peticion"].startswith("https://"))

    def test_every_series_declares_its_provenance(self) -> None:
        for name, series in DATA.manifest["series"].items():
            self.assertIn("unidad", series, name)
        sources = DATA.manifest["series"]["labour_force_survey.csv"]["fuentes"]
        for item in sources:
            self.assertTrue(all(item[k] for k in ("organismo", "url", "fecha_publicacion", "sha256")))

    def test_published_values_are_preserved(self) -> None:
        total = sum(DATA.people("central", 2026, s, a) for s in demo.SEXES for a in range(101))
        self.assertAlmostEqual(total, 49_590_099, delta=1)
        observed = sum(DATA.people("central", 2025, s, a) for s in demo.SEXES for a in range(101))
        self.assertEqual(observed, 49_128_297)

    def test_age_groups_are_compatible_between_sources(self) -> None:
        report = json.loads((ROOT / demo.DATASET / "compatibility.json").read_text(encoding="utf-8"))
        self.assertLess(max(abs(v) for v in report["grupos_epa_quinquenales_menos_15_74_miles"].values()), 1.0)
        self.assertLess(max(report["suma_de_edades_frente_a_total_publicado_max_personas"].values()), 5.0)
        self.assertEqual(tuple(demo.GROUPS)[0], "Y15-19")
        self.assertEqual(len(demo.GROUPS), 12)

    def test_survey_agrees_with_the_core_panel_in_2025(self) -> None:
        active = float(DATA.survey[2025, "T", "Y15-74"]["activos_miles"])
        self.assertAlmostEqual(active, INITIAL.labour_force_ths, delta=0.2)
        self.assertAlmostEqual(float(DATA.hours[2025]["horas_por_ocupado"]), INITIAL.hours_per_worker, delta=0.1)

    def test_missing_data_stops_instead_of_filling(self) -> None:
        with self.assertRaises(MissingValueError):
            DATA.people("central", 2060, "M", 30)
        with self.assertRaises(MissingValueError):
            DATA.activity_rate(1990, "M", "Y30-34")
        with self.assertRaises(MissingValueError):
            PATHS[CENTRAL].year(2048)


class Construction(unittest.TestCase):
    def test_horizon_and_anchor(self) -> None:
        path = PATHS[CENTRAL]
        self.assertEqual([y.year for y in path.years], list(range(2025, 2048)))
        self.assertEqual(path.year(2025).labour_force_ths, INITIAL.labour_force_ths)
        self.assertEqual(path.year(2025).hours_per_worker, INITIAL.hours_per_worker)
        self.assertAlmostEqual(path.anchor_factor, 1.0, delta=0.02)

    def test_labour_force_is_rates_times_population(self) -> None:
        path = PATHS[CENTRAL]
        item = path.year(2035)
        model = 0.0
        for sex in demo.SEXES:
            for group in demo.GROUPS:
                low, high = (int(x) for x in group[1:].split("-"))
                model += item.activity_rate_pct[sex, group] / 100.0 * DATA.annual_average(
                    "central", 2035, (sex,), range(low, high + 1))
        self.assertAlmostEqual(item.labour_force_ths, path.anchor_factor * model / 1000.0, places=6)

    def test_decomposition_adds_up_in_every_scenario_and_year(self) -> None:
        for name, path in PATHS.items():
            for item in path.years:
                self.assertAlmostEqual(
                    item.log_size + item.log_composition + item.log_participation,
                    math.log(item.labour_force_ths / INITIAL.labour_force_ths), places=12, msg=name)

    def test_constant_rates_leave_participation_term_at_zero(self) -> None:
        for item in PATHS[CENTRAL].years:
            self.assertAlmostEqual(item.log_participation, 0.0, places=12)
            self.assertEqual(item.activity_rate_pct, PATHS[CENTRAL].year(2025).activity_rate_pct)

    def test_ageing_lowers_aggregate_participation_at_constant_rates(self) -> None:
        path = PATHS[CENTRAL]
        self.assertLess(path.year(2046).log_composition, path.year(2035).log_composition)
        self.assertLess(path.year(2035).log_composition, 0.0)
        self.assertLess(path.year(2046).aggregate_activity_rate_pct,
                        path.year(2025).aggregate_activity_rate_pct)

    def test_participation_ramp(self) -> None:
        change = demo.ParticipationChange(("M",), ("Y55-59",), 6.0, 2027, 2040)
        self.assertEqual(change.at(2026), 0.0)
        self.assertAlmostEqual(change.at(2027), 6.0 / 14)
        self.assertEqual(change.at(2040), 6.0)
        self.assertEqual(change.at(2047), 6.0)

    def test_invalid_assumptions_are_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            demo.ParticipationChange(("M",), ("Y16-19",), 1.0, 2027, 2030)
        with self.assertRaises(ValidationError):
            demo.ParticipationChange(("M",), ("Y20-24",), 1.0, 2025, 2030)
        with self.assertRaises(ValidationError):
            demo.build_labour_path(demo.LabourAssumptions(
                "t", participation=(demo.ParticipationChange(("M",), ("Y35-39",), 20.0, 2027, 2030),)))
        with self.assertRaises(ValidationError):
            demo.assumptions_from_dict({"basis": "t", "horas": {}})
        with self.assertRaises(MissingValueError):
            demo.assumptions_from_dict({})
        with self.assertRaises(ValidationError):
            demo.LabourAssumptions("t", hours_growth_pct=0.1, hours_trend_years=(2000, 2019))

    def test_trend_hours_come_from_observations(self) -> None:
        first, last = (float(DATA.hours[y]["horas_por_ocupado"]) for y in (2000, 2019))
        expected = 100 * ((last / first) ** (1 / 19) - 1)
        self.assertAlmostEqual(PATHS["horas_tendencia_v1"].hours_growth_pct, expected, places=12)

    def test_series_keep_their_nature(self) -> None:
        series = EXO[CENTRAL].series
        self.assertEqual(series["labour_force_ths"].series_type, SeriesType.ASSUMPTION)
        self.assertIn("no es una proyeccion oficial", series["labour_force_ths"].basis)
        self.assertEqual(series["hours_per_worker"].series_type, SeriesType.ASSUMPTION)
        self.assertEqual(series["population_ths"].series_type, SeriesType.OFFICIAL_PROJECTION)
        self.assertEqual(series["population_ths"].source["organismo"], "INE")

    def test_foreign_demand_only_changes_when_declared(self) -> None:
        self.assertEqual(EXO[CENTRAL].series["foreign_demand_growth_pct"].amount, 0.6)
        coherent = EXO["central_demanda_coherente_v1"].series["foreign_demand_growth_pct"]
        path = PATHS["central_demanda_coherente_v1"]
        expected = 100 * (math.exp(0.006) * path.year(2030).labour_force_ths
                          / path.year(2029).labour_force_ths - 1)
        self.assertAlmostEqual(coherent.values[2030 - 2026], expected, places=10)
        self.assertEqual(coherent.series_type, SeriesType.ASSUMPTION)


class Integration(unittest.TestCase):
    def test_all_scenarios_reach_2046_without_warnings(self) -> None:
        for name, run in RUNS.items():
            self.assertEqual(run.periods[-1], "2046", name)
            self.assertEqual(run.warnings, (), name)

    def test_experimental_parameters_also_run(self) -> None:
        parameters = load_parameters(EXPERIMENTAL_PARAMETERS)
        for exo in EXO.values():
            self.assertEqual(simulate(INITIAL, parameters, exo, NEUTRAL).periods[-1], "2046")

    def test_engine_uses_the_block(self) -> None:
        for record in RUNS[CENTRAL].records:
            item = PATHS[CENTRAL].year(record.period)
            self.assertAlmostEqual(record.state.labour_force_ths, item.labour_force_ths, places=8)
            self.assertEqual(record.state.hours_per_worker, item.hours_per_worker)

    def test_employment_and_hours_are_coherent(self) -> None:
        for name in RUNS:
            for row in table(name).values():
                self.assertAlmostEqual(row["ocupados_miles"] + row["parados_miles"], row["activos_miles"],
                                       places=6)
                self.assertAlmostEqual(row["parados_miles"], row["activos_miles"] * row["paro_pct"] / 100,
                                       places=3 if row["periodo"] == "2025" else 6)
                self.assertAlmostEqual(row["horas_totales_modelo_millones"],
                                       row["ocupados_miles"] * row["horas_por_ocupado"] / 1000, places=6)

    def test_anchored_total_hours_start_at_the_observed_figure(self) -> None:
        self.assertAlmostEqual(table(CENTRAL)["2025"]["horas_totales_base_cn_millones"],
                               float(DATA.hours[2025]["horas_totales_miles"]) / 1000, places=6)

    def test_potential_growth_decomposition(self) -> None:
        rows = table("horas_menos_v1")
        for period, row in rows.items():
            if period == "2025":
                continue
            self.assertAlmostEqual(row["aportacion_eficiencia_log100"], 100 * P["g_A"], places=10)
            self.assertAlmostEqual(
                sum(row[f"aportacion_{k}_log100"] for k in ("eficiencia", "activos", "horas", "capital")),
                row["crecimiento_potencial_log100"], places=10)

    def test_new_identities_detect_incoherence(self) -> None:
        run = RUNS["horas_menos_v1"]
        record, previous = run.records[5], run.records[4].state
        require_identities(record, previous, run.calibration, P)
        for change in ({"wage_eur": record.state.wage_eur * 1.001},
                       {"hours_per_worker": record.state.hours_per_worker * 1.001},
                       {"employment_ths": record.state.employment_ths + 1}):
            with self.assertRaises(AccountingError):
                require_identities(replace(record, state=replace(record.state, **change)), previous,
                                   run.calibration, P)

    def test_pay_per_worker_follows_hours(self) -> None:
        run = RUNS["horas_menos_v1"]
        before, now = run.record(2029).state, run.record(2030).state
        self.assertAlmostEqual(now.wage_eur / before.wage_eur,
                               (1 + now.wage_growth_pct / 100) * (1 - 0.003), places=12)

    def test_runs_are_deterministic(self) -> None:
        again = simulate(INITIAL, P, load_exogenous(FOLDER / f"{CENTRAL}.json"), NEUTRAL)
        self.assertEqual([r.state for r in again.records], [r.state for r in RUNS[CENTRAL].records])

    def test_labour_outputs_are_written_with_the_trajectory(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            write_trajectory(Path(folder), RUNS[CENTRAL], EXO[CENTRAL], NEUTRAL)
            text = (Path(folder) / "laboral.csv").read_text(encoding="utf-8")
            manifest = json.loads((Path(folder) / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(text.splitlines()), 1 + 22 * len(demo.LABOUR_COLUMNS))
        self.assertIn("bloque_laboral", manifest)
        self.assertIn("data/processed/demografia_v1/population.csv",
                      manifest["bloque_laboral"]["datos_sha256_lf"])


class Behaviour(unittest.TestCase):
    """Signos y orden. El tamano no aprueba ni suspende."""

    def compare(self, higher: str, lower: str, key: str) -> None:
        for year in (2030, 2035, 2040, 2046):
            self.assertGreater(RUNS[higher].record(year).values[key], RUNS[lower].record(year).values[key],
                               f"{higher} > {lower} en {key} {year}")

    def test_bridge_year_is_common_to_all_hypotheses(self) -> None:
        reference = RUNS[CENTRAL].record(2026).state
        for name in ("actividad_alta_v1", "actividad_baja_v1", "horas_mas_v1", "horas_menos_v1",
                     "horas_tendencia_v1"):
            self.assertEqual(RUNS[name].record(2026).state, reference, name)

    def test_participation_moves_labour_force_and_potential(self) -> None:
        for key in ("labour_force_ths", "potential_gdp_meur_2025", "gdp_real_meur_2025", "employment_ths"):
            self.compare("actividad_alta_v1", CENTRAL, key)
            self.compare(CENTRAL, "actividad_baja_v1", key)

    def test_hours_move_potential_but_not_the_labour_force(self) -> None:
        self.compare("horas_mas_v1", CENTRAL, "potential_gdp_meur_2025")
        self.compare(CENTRAL, "horas_menos_v1", "potential_gdp_meur_2025")
        for name in ("horas_mas_v1", "horas_menos_v1"):
            self.assertEqual(RUNS[name].series("labour_force_ths"), RUNS[CENTRAL].series("labour_force_ths"))

    def test_hours_enter_potential_one_for_one_on_impact(self) -> None:
        # En 2027 el capital que entra en el potencial es aun el de 2026, comun a ambos.
        less, base = RUNS["horas_menos_v1"].record(2027).state, RUNS[CENTRAL].record(2027).state
        self.assertAlmostEqual(math.log(less.potential / base.potential), math.log(1 - 0.003), places=12)

    def test_demand_and_labour_shocks_die_out(self) -> None:
        for shock in (Shock(demand_pp=-3.0), Shock(labour_force_fraction=0.02), Shock(hours_fraction=-0.02)):
            for name in (CENTRAL, "central_demanda_coherente_v1"):
                other = simulate(INITIAL, P, EXO[name].with_shocks({"2027": shock}), NEUTRAL)
                gaps = [abs(a - b) for a, b in zip(other.series("output_gap_pct"),
                                                   RUNS[name].series("output_gap_pct"))]
                self.assertLess(max(gaps[-5:]), 0.35 * max(gaps), (name, shock))

    def test_coherent_demand_closes_the_gap(self) -> None:
        coherent = RUNS["central_demanda_coherente_v1"].final.values
        fixed = RUNS[CENTRAL].final.values
        self.assertLess(abs(coherent["output_gap_pct"]), abs(fixed["output_gap_pct"]))
        self.assertLess(abs(coherent["unemployment_pct"] - P["u_n"]), 0.25)

    def test_benefits_do_not_respond_to_ageing_documented_limitation(self) -> None:
        """Si esta prueba cambia, hay que actualizar la limitacion de la documentacion."""
        run = RUNS[CENTRAL]
        ratios = [r.expenditure.social_benefits / (r.state.pd * r.state.potential)
                  / (1 + P["theta_ben"] / 100 * (r.state.unemployment_pct - INITIAL.unemployment_pct))
                  for r in run.records]
        self.assertAlmostEqual(max(ratios), min(ratios), places=10)


if __name__ == "__main__":
    unittest.main()
