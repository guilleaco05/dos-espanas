"""Fase 0.9: referencia, integracion de bloques, arquitectura de escenarios y catalogo.

Las politicas de estas pruebas son impulsos ARTIFICIALES para comprobar el codigo.
No representan a ningun partido y no se publica ningun resultado.
"""

from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

from comparacion import perfiles
from comparacion.escenarios import (
    NEUTRAL,
    PERIODS,
    Environment,
    differences,
    override_years,
    run_world,
)
from motor import __version__, load_exogenous, load_initial_state, load_parameters, simulate
from motor.inputs import INSTRUMENTS, PolicyChange, PolicyInputs, Shock
from motor.outputs import manifest, results_csv
from nucleo_contable.init_state import normalised_sha256
from nucleo_contable.schema import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import catalogo_documenta as documenter  # noqa: E402


def read(path) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


REFERENCE = read("comparacion/referencia_v3.json")
PREVIOUS = read("comparacion/referencia_v2.json")
CATALOG = read("politicas/catalogo_v1.json")
INITIAL = load_initial_state()
P = load_parameters()
EXO = {s["id"]: load_exogenous(ROOT / s["fichero"]) for s in REFERENCE["escenarios"]}
ENV = Environment(INITIAL, P, EXO["cohortes_moderada_v2"])

POLICY_1 = PolicyInputs("A", (PolicyChange("iva", "2027", 1.0), PolicyChange("ig", "2029", 0.5)))
POLICY_2 = PolicyInputs("B", (PolicyChange("irpf", "2028", -1.0), PolicyChange("g", "2027", 0.5)))
WORLD = run_world(ENV, {"neutral": NEUTRAL, "A": POLICY_1, "B": POLICY_2})


class Referencia(unittest.TestCase):
    def test_versiones_y_huellas(self) -> None:
        self.assertEqual(REFERENCE["version_motor"], __version__)
        for item in (REFERENCE["parametros"], *REFERENCE["escenarios"]):
            self.assertEqual(normalised_sha256(ROOT / item["fichero"]), item["sha256_lf"], item["fichero"])
        archive = REFERENCE["archivo_codigo"]
        self.assertEqual(hashlib.sha256((ROOT / archive["fichero"]).read_bytes()).hexdigest(), archive["sha256"])

    def test_el_cambio_de_motor_no_mueve_la_referencia(self) -> None:
        """0.10.0 frente a 0.9.0: mismas cifras byte a byte; la referencia anterior no se toca."""
        archive = PREVIOUS["archivo_codigo"]
        self.assertEqual(hashlib.sha256((ROOT / archive["fichero"]).read_bytes()).hexdigest(), archive["sha256"])
        for old, new in zip(PREVIOUS["escenarios"], REFERENCE["escenarios"], strict=True):
            self.assertEqual(old["id"], new["id"])
            self.assertEqual((ROOT / old["resultados"] / "results.csv").read_bytes(),
                             (ROOT / new["resultados"] / "results.csv").read_bytes(), old["id"])

    def test_los_resultados_de_referencia_se_reproducen(self) -> None:
        for item in REFERENCE["escenarios"]:
            exogenous = EXO[item["id"]]
            trajectory = simulate(INITIAL, P, exogenous, NEUTRAL)
            stored = (ROOT / item["resultados"] / "results.csv").read_text(encoding="utf-8")
            self.assertEqual(results_csv(trajectory), stored, item["id"])
            self.assertEqual(manifest(trajectory, exogenous, NEUTRAL)["definicion_sha256"],
                             item["definicion_sha256"], item["id"])


class Integracion(unittest.TestCase):
    def test_cada_instrumento_en_sus_extremos_con_todos_los_bloques(self) -> None:
        """Las identidades se comprueban en cada periodo: un fallo detiene la simulacion."""
        for exogenous in EXO.values():
            self.assertIsNotNone(exogenous.labour)
            self.assertIsNotNone(exogenous.pensions.cohorts)
            self.assertIsNotNone(exogenous.contributions)
        packs = [(PolicyChange(n, "2027", v),) for n, i in INSTRUMENTS.items() for v in (i.minimum, i.maximum)]
        packs += [tuple(PolicyChange(n, "2027", getattr(i, side)) for n, i in INSTRUMENTS.items())
                  for side in ("minimum", "maximum")]
        for changes in packs:
            trajectory = simulate(INITIAL, P, ENV.exogenous, PolicyInputs("extremo", changes))
            self.assertEqual(trajectory.periods, PERIODS)


class Arquitectura(unittest.TestCase):
    def test_neutral_coincide_con_la_referencia(self) -> None:
        stored = (ROOT / "resultados/motor_0.8.3/cohortes_moderada_v2/results.csv").read_text(encoding="utf-8")
        self.assertEqual(results_csv(WORLD["neutral"]), stored)

    def test_mismo_estado_inicial_y_mismo_puente(self) -> None:
        first = WORLD["neutral"]
        for country in ("A", "B"):
            self.assertEqual(WORLD[country].initial_state, first.initial_state)
            self.assertEqual(WORLD[country].calibration, first.calibration)
            self.assertEqual(WORLD[country].record(2026).values, first.record(2026).values)

    def test_politicas_distintas_dan_trayectorias_distintas(self) -> None:
        self.assertNotEqual(WORLD["A"].final.values["debt_meur"], WORLD["B"].final.values["debt_meur"])

    def test_simetria_etiqueta_e_intercambio(self) -> None:
        same = run_world(ENV, {"A": POLICY_1, "B": PolicyInputs("otra etiqueta", POLICY_1.changes)})
        self.assertEqual([r.values for r in same["A"].records], [r.values for r in same["B"].records])
        swapped = run_world(ENV, {"B": POLICY_1, "A": POLICY_2})
        self.assertEqual(results_csv(swapped["B"]), results_csv(WORLD["A"]))
        self.assertEqual(results_csv(swapped["A"]), results_csv(WORLD["B"]))

    def test_independencia_ejecutar_solo_o_acompanado(self) -> None:
        alone = run_world(ENV, {"B": POLICY_2})
        self.assertEqual(results_csv(alone["B"]), results_csv(WORLD["B"]))
        self.assertEqual(alone.environment_sha256, WORLD.environment_sha256)

    def test_shocks_compartidos(self) -> None:
        shocked_env = ENV.with_shocks({"2031": Shock(demand_pp=-2.0, energy_price_pp=1.0)})
        shocked = run_world(shocked_env, {"neutral": NEUTRAL, "A": POLICY_1, "B": POLICY_2})
        for country in ("neutral", "A", "B"):
            self.assertEqual(shocked[country].record(2031).exogenous.shock,
                             shocked_env.exogenous.shocks["2031"])
            self.assertEqual(shocked[country].record(2030).values, WORLD[country].record(2030).values)
            self.assertNotEqual(shocked[country].record(2031).values, WORLD[country].record(2031).values)
        self.assertNotIn("2031", ENV.exogenous.shocks)
        self.assertNotEqual(shocked.environment_sha256, WORLD.environment_sha256)

    def test_no_compara_entornos_distintos(self) -> None:
        for other_env in (ENV.with_shocks({"2031": Shock(demand_pp=-1.0)}),
                          Environment(INITIAL, P, EXO["cohortes_salarios_v2"]),
                          Environment(INITIAL, P.with_values(chi=1.0), ENV.exogenous)):
            other = run_world(other_env, {"A": POLICY_1})
            with self.assertRaises(ValidationError):
                differences(WORLD, "A", other, "A", ["debt_gdp_pct"])

    def test_rama_de_un_anio_sin_retroactividad_ni_cambio_del_original(self) -> None:
        before = results_csv(WORLD["A"])
        original_changes = POLICY_1.changes
        branch_policy = override_years(POLICY_1, "iva", 2031, -1.0)
        old, new = (p.decided_path(PERIODS, 1) for p in (POLICY_1, branch_policy))
        for name in INSTRUMENTS:
            for period, a, b in zip(PERIODS, old[name], new[name]):
                self.assertEqual(b, -1.0 if (name, period) == ("iva", "2031") else a, (name, period))
        branch = run_world(ENV, {"A_alternativa": branch_policy})
        rows = differences(WORLD, "A", branch, "A_alternativa", ["gdp_real_meur_2025", "debt_gdp_pct"])
        self.assertTrue(all(r["diferencia"] == 0 for r in rows if r["periodo"] < "2031"))
        self.assertTrue(any(r["diferencia"] != 0 for r in rows if r["periodo"] >= "2031"))
        self.assertEqual({r["variable"] for r in rows}, {"gdp_real_meur_2025", "debt_gdp_pct"})
        self.assertEqual(POLICY_1.changes, original_changes)
        self.assertEqual(results_csv(WORLD["A"]), before)

    def test_el_motor_vuelve_a_cero_al_acabar_una_duracion(self) -> None:
        """Motivo de `override_years`: si el motor cambia, esta prueba lo avisa."""
        naive = POLICY_1.with_change(PolicyChange("iva", "2031", -1.0, duration=1))
        self.assertEqual(naive.decided_path(PERIODS, 1)["iva"][PERIODS.index("2032")], 0.0)

    def test_override_valida_entradas(self) -> None:
        for arguments in (("iva", 2026, 1.0), ("iva", 2047, 1.0), ("iva", 2030, 9.0), ("smi", 2030, 1.0)):
            with self.assertRaises(ValidationError):
                override_years(POLICY_1, *arguments)
        with self.assertRaises(ValidationError):
            override_years(POLICY_1, "iva", 2030, 1.0, years=0)

    def test_la_revalorizacion_de_pensiones_aun_no_admite_anio_de_inicio(self) -> None:
        """Bloqueo documentado: una regla distinta actua ya en el anio puente."""
        other = load_exogenous(ROOT / "escenarios/pensiones/revalorizacion_mas_v1.json")
        central = load_exogenous(ROOT / "escenarios/pensiones/pensiones_central_v1.json")
        a, b = (simulate(INITIAL, P, e, NEUTRAL) for e in (central, other))
        self.assertNotEqual(a.record(2026).values["debt_meur"], b.record(2026).values["debt_meur"])


class Catalogo(unittest.TestCase):
    def test_cubre_las_diecisiete_areas(self) -> None:
        areas = perfiles.catalog_areas(CATALOG)
        self.assertEqual(len(areas), 17)
        self.assertEqual({m["area"] for m in CATALOG["medidas"]}, set(areas))

    def test_cada_ficha_tiene_los_mismos_campos(self) -> None:
        keys = set(CATALOG["medidas"][0])
        for measure in CATALOG["medidas"]:
            self.assertEqual(set(measure), keys, measure["id"])
            self.assertIn(measure["disponibilidad"], CATALOG["disponibilidad"])

    def test_los_simulables_coinciden_con_el_motor(self) -> None:
        simulable = {m["instrumento_motor"]: m for m in CATALOG["medidas"] if m["disponibilidad"] == "simulable"}
        self.assertEqual(set(simulable), set(INSTRUMENTS))
        for name, measure in simulable.items():
            self.assertEqual(measure["rango_permitido"],
                             [INSTRUMENTS[name].minimum, INSTRUMENTS[name].maximum], name)
            self.assertTrue(measure["por_pais_y_anio"])
        for measure in CATALOG["medidas"]:
            if measure["disponibilidad"] != "simulable":
                self.assertFalse(measure["por_pais_y_anio"], measure["id"])
                self.assertIsNone(measure["instrumento_motor"], measure["id"])

    def test_referencias_numericas_coinciden_con_2025(self) -> None:
        trajectory = WORLD["neutral"]
        revenue, gdp = trajectory.reference_revenue, INITIAL.gdp
        ratios = trajectory.calibration.spending
        expected = {"iva": 100 * revenue.vat / gdp, "irpf": 100 * revenue.household_income_tax / gdp,
                    "sociedades": 100 * revenue.corporate_tax / gdp,
                    "consumo_publico": 100 * ratios.government_consumption,
                    "inversion_publica": 100 * ratios.government_investment}
        by_id = {m["id"]: m for m in CATALOG["medidas"]}
        for name, value in expected.items():
            self.assertIn(f"{value:.2f}".replace(".", ","), by_id[name]["valor_referencia"], name)

    def test_el_documento_esta_sincronizado(self) -> None:
        self.assertEqual(documenter.TARGET.read_text(encoding="utf-8"), documenter.render(CATALOG))


if __name__ == "__main__":
    unittest.main()
