"""Paquetes, batería y etiquetas. Solo paquetes inventados: los reales no se ejecutan antes del bloque 21."""

import copy
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import paquetes_cobertura  # noqa: E402

from comparacion import bateria, paquetes  # noqa: E402
from comparacion.laboratorio import entorno  # noqa: E402
from motor.sensitivity import STRUCTURAL_VARIANTS  # noqa: E402
from nucleo_contable.schema import ValidationError  # noqa: E402

FIJO = {"ficha": "x-1", "instrumento": "ig", "forma": "importe_fijo", "signo": 1,
        "importes_meur": {"2027": 4000, "2031": 6000}}
PARAMETRICO = {"ficha": "y-1", "instrumento": "iva", "forma": "parametrico", "signo": -1, "importe_meur": 3000,
               "anio_cifra": 2023, "pib_anio_cifra_meur": 1500000, "inicio": 2027,
               "lecturas_duracion": {"temporal": 2030, "permanente": None}}


def env():
    return entorno("cohortes_moderada_v2", "motor_parametros_v1")


def year(world, path, instrument, when):
    return path[instrument][world[paquetes.PAIS].periods.index(str(when))]


class Conversion(unittest.TestCase):
    def test_un_importe_fijo_conserva_los_euros_con_el_pib_propio(self) -> None:
        world, path = paquetes.ejecutar(env(), [FIJO])
        record = next(r for r in world[paquetes.PAIS].records if r.period == "2027")
        euros = year(world, path, "ig", 2027) / 100 * record.state.pd * record.state.potential
        self.assertAlmostEqual(euros, 4000, delta=0.1)
        self.assertEqual(year(world, path, "ig", 2028), 0)

    def test_modalidades_y_lecturas_de_duracion(self) -> None:
        world, mandate = paquetes.ejecutar(env(), [FIJO], modalidad="B1")
        self.assertEqual(year(world, mandate, "ig", 2031), 0)
        for lectura, expected in (("temporal", 0), ("permanente", -0.2)):
            world, path = paquetes.ejecutar(env(), [PARAMETRICO], lectura=lectura, inicio=2028)
            self.assertEqual(year(world, path, "iva", 2027), 0)
            self.assertAlmostEqual(year(world, path, "iva", 2028), -0.2)
            self.assertAlmostEqual(year(world, path, "iva", 2031), expected)
        world, nothing = paquetes.ejecutar(env(), [PARAMETRICO], modalidad="B0")
        self.assertFalse(any(any(v) for v in nothing.values()))

    def test_financiacion_compensa_con_otro_instrumento(self) -> None:
        world, path = paquetes.ejecutar(env(), [PARAMETRICO], financiacion="F1")
        self.assertLess(year(world, path, "g", 2027), 0)
        world, path = paquetes.ejecutar(env(), [FIJO], financiacion="F2")
        self.assertGreater(year(world, path, "irpf", 2027), 0)

    def test_un_importe_acumulado_mantiene_la_proporcion_y_b1_congela_lo_decidido(self) -> None:
        amounts = {"2027": 2000, "2028": 4000, "2029": 6000, "2030": 8000, "2031": 10000}
        base = {"ficha": "base", "instrumento": "irpf", "forma": "acumulado_pct_senda", "signo": 1,
                "importes_meur": amounts, "financiacion": "F0"}
        quita = {"ficha": "z-1", "instrumento": "irpf", "forma": "acumulado_pct_senda", "signo": -1,
                 "importes_meur": amounts, "congela_b1": 2030}
        _, path = paquetes.ejecutar(env(), [base, quita])
        self.assertFalse(any(any(v) for v in path.values()))
        world, path = paquetes.ejecutar(env(), [base, quita], financiacion="F2")
        self.assertGreater(year(world, path, "irpf", 2046), 0)  # se compensa la medida, no la capa común
        world, path = paquetes.ejecutar(env(), [base, quita], modalidad="B1")
        self.assertEqual(year(world, path, "irpf", 2030), 0)
        self.assertGreater(year(world, path, "irpf", 2046), 0)

    def test_fuera_de_la_zona_validada_es_inviable(self) -> None:
        with self.assertRaises(paquetes.Inviable):
            paquetes.ejecutar(env(), [{**PARAMETRICO, "importe_meur": 90000}])


class Bateria(unittest.TestCase):
    data = {"correspondencia": {"A": "uno", "B": "dos"}, "lecturas_alternativas": {},
            "paquetes": {"uno": {"central": [], "sensibilidad": [PARAMETRICO]},
                         "dos": {"central": [], "sensibilidad": [FIJO]}}}
    battery = {"horizontes": [2030], "alternativas": [],
               "cruce": {"pensiones": ["cohortes_moderada_v2"], "financiacion": ["F0"], "modalidad": ["A"],
                         "parametros": ["motor_parametros_v1"]},
               "conjuntos": [{"id": "central", "paquete": "central", "lectura": "temporal"},
                             {"id": "sensibilidad_temporal", "paquete": "sensibilidad", "lectura": "temporal"}]}

    def test_central_vacio_da_cero_e_intercambiar_etiquetas_invierte(self) -> None:
        rows, failed = bateria.run(self.data, self.battery)
        self.assertEqual(failed, [])
        swapped = copy.deepcopy(self.data)
        swapped["correspondencia"] = {"A": "dos", "B": "uno"}
        other, _ = bateria.run(swapped, self.battery)
        self.assertEqual([r["a_menos_b"] for r in rows], [-r["a_menos_b"] for r in other])
        self.assertTrue(all(r["a_menos_b"] == 0 for r in rows if r["conjunto"] == "central"))
        self.assertTrue(any(r["a_menos_b"] != 0 for r in rows if r["conjunto"] != "central"))

    def test_una_lectura_alternativa_se_informa_aparte(self) -> None:
        data = {**self.data, "lecturas_alternativas": {"otra": {"anade": {"uno": [FIJO]}}}}
        battery = {**self.battery, "alternativas": [{"id": "otra", "lectura_alternativa": "otra"}]}
        rows, failed = bateria.run(data, battery)
        main = bateria.conclusions(rows, failed, False)
        other = bateria.conclusions(rows, failed, False, "otra")
        self.assertTrue(all(r["central_max"] == 0 for r in main))
        self.assertTrue(any(r["central_max"] != 0 for r in other))

    def test_deuda_y_deficit_no_pasan_de_lectura_contable(self) -> None:
        rows = [{"lectura": "", "modalidad": "A", "horizonte": "2030", "conjunto": c, "anulada": 0, "a_menos_b": 1.0,
                 "indicador": i} for c in ("central", "sensibilidad") for i in ("debt_gdp_pct", "employment_ths")]
        tags = {r["indicador"]: r["etiqueta"] for r in bateria.conclusions(rows, [], False)}
        self.assertEqual(tags, {"debt_gdp_pct": "No concluyente por cobertura", "employment_ths": "Condicional"})

    def test_etiquetas_en_el_orden_del_protocolo(self) -> None:
        tag = lambda c, s, **kw: bateria.etiqueta(c, s, **{"canal": True, "excluidas": False, "faltan": False, **kw})
        self.assertEqual(tag([1], [1], canal=False), "No evaluable")
        self.assertEqual(tag([1], [1], excluidas=True), "No concluyente por cobertura")
        self.assertEqual(tag([0, 0], [1, 2]), "Exploratorio")
        self.assertEqual(tag([0], [0, 1]), "No concluyente por sensibilidad")
        self.assertEqual(tag([1], [-1]), "No concluyente por sensibilidad")
        self.assertEqual(tag([1, 0], [1]), "No concluyente por sensibilidad")
        self.assertEqual(tag([1], [1], faltan=True), "No concluyente por sensibilidad")
        self.assertEqual(tag([0, 0], [1, 2], faltan=True), "No concluyente por sensibilidad")
        self.assertEqual(tag([1, 2], [3]), "Condicional")


class SalidaBateria(unittest.TestCase):
    """Con paquetes y batería inventados."""

    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.data = {"correspondencia": {"A": "pp", "B": "psoe"}, "lecturas_alternativas": {"otra": {}},
                     "paquetes": {"pp": {"central": [], "sensibilidad": [PARAMETRICO]},
                                  "psoe": {"central": [], "sensibilidad": [FIJO]}}}
        self.battery = {"horizontes": [2030], "alternativas": [],
                        "cruce": {"pensiones": ["cohortes_moderada_v2"], "parametros": ["motor_parametros_v1"],
                                  "modalidad": ["A"], "financiacion": ["F0"]},
                        "conjuntos": [{"id": "central", "paquete": "central", "lectura": "temporal"}]}

    def main(self) -> Path:
        for name, content in (("paquetes", self.data), ("bateria", self.battery)):
            (self.folder / f"{name}.json").write_text(json.dumps(content), encoding="utf-8")
        out = self.folder / "salida"
        with mock.patch.object(bateria, "PAQUETES", self.folder / "paquetes.json"), \
                mock.patch.object(bateria, "BATERIA", self.folder / "bateria.json"), \
                mock.patch.object(bateria, "congelado", lambda: "abc"), \
                mock.patch.object(bateria, "verify", lambda: None), \
                mock.patch.object(bateria, "excluded_channels", lambda: False):
            bateria.main(["--salida", str(out)])
        return out

    def test_b0_se_comprueba_y_queda_en_el_manifiesto(self) -> None:
        out = self.main()
        control = json.loads((out / "manifiesto.json").read_text(encoding="utf-8"))["control_b0"]
        self.assertEqual(control, {"entornos": 1, "inviables": []})
        self.assertFalse(list(self.folder.glob("salida.parcial-*")))
        with self.assertRaises(ValidationError):
            self.main()

    def test_todo_inviable_se_declara_sin_fallar(self) -> None:
        huge = {**PARAMETRICO, "importe_meur": 900000}
        self.data["paquetes"]["pp"]["central"] = [huge]
        out = self.main()
        self.assertEqual(len((out / "diferencias.csv").read_text(encoding="utf-8").splitlines()), 1)
        self.assertTrue(json.loads((out / "inviables.json").read_text(encoding="utf-8")))
        rows = (out / "conclusiones.csv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(rows), 1 + len(bateria.INDICADORES))
        self.assertTrue(all("sensibilidad" in r or "cobertura" in r for r in rows[1:]))


    def test_el_desfase_de_la_compensacion_se_informa(self) -> None:
        self.data["paquetes"]["pp"]["central"] = [FIJO]
        self.battery["cruce"]["financiacion"] = ["F1"]
        out = self.main()
        with (out / "desfases.csv").open(encoding="utf-8") as handle:
            rows = {r["periodo"]: r for r in csv.DictReader(handle) if r["economia"] == "A"}
        # ig entra con retardos y g no: lo decidido queda compensado, lo efectivo no.
        self.assertAlmostEqual(float(rows["2027"]["saldo_decidido_meur"]), 0.0, delta=0.1)
        self.assertGreater(float(rows["2027"]["desfase_retardos_meur"]), 100.0)


class PaquetesReales(unittest.TestCase):
    """Comprueba los ficheros congelados sin simularlos."""

    data = json.loads((ROOT / "politicas" / "paquetes_v1" / "paquetes.json").read_text(encoding="utf-8"))

    def test_solo_cifras_admisibles_y_central_vacio(self) -> None:
        figures = {c["id"]: c for c in json.loads(
            (ROOT / "politicas" / "costes_v1" / "busquedas.json").read_text(encoding="utf-8"))["cifras"]}
        for party, package in self.data["paquetes"].items():
            self.assertEqual(package["central"], [], party)
            for component in package["sensibilidad"]:
                figure = figures[component["cifra"]]
                self.assertIn(component["ficha"], figure["medidas"])
                self.assertEqual(component["nivel"], figure["nivel_protocolo"])
                amounts = (list(component["importes_meur"].values()) if "importes_meur" in component
                           else [component["importe_meur"]])
                self.assertEqual(amounts, figure["importe_meur"])

    def test_lo_congelado_no_ha_cambiado(self) -> None:
        bateria.verify()

    def test_sin_etiqueta_no_se_ejecuta(self) -> None:
        with mock.patch.object(bateria, "ETIQUETA", "no-existe"), self.assertRaises(ValidationError):
            bateria.congelado()

    def test_los_resultados_son_posteriores_a_la_congelacion(self) -> None:
        manifest = bateria.SALIDA / "manifiesto.json"
        if not manifest.exists():
            self.skipTest("la batería no se ha ejecutado")
        commit = json.loads(manifest.read_text(encoding="utf-8"))["commit_congelado"]
        self.assertEqual(subprocess.run(("git", "merge-base", "--is-ancestor", commit, "HEAD"), cwd=ROOT).returncode, 0)

    def test_la_bateria_nombra_componentes_existentes(self) -> None:
        battery = json.loads(bateria.BATERIA.read_text(encoding="utf-8"))
        for alternative in battery["alternativas"]:
            if key := alternative.get("lectura_alternativa"):
                self.assertIn(key, self.data["lecturas_alternativas"])
        self.assertGreater(sum(1 for _ in bateria.configurations(battery)), 0)
        by_id = {a["id"]: a for a in battery["alternativas"]}
        for name, values in STRUCTURAL_VARIANTS.items():
            if name != "iva_traslado_integro":
                self.assertEqual(by_id[name]["parametros"], dict(values), name)
        for alternative in battery["alternativas"]:
            if "parametros" in alternative:
                bateria.environment("cohortes_moderada_v2", "motor_parametros_v3", alternative)

    def test_las_cifras_acumuladas_suman_la_de_la_fuente(self) -> None:
        record = json.loads((ROOT / "politicas" / "costes_v1" / "busquedas.json").read_text(encoding="utf-8"))
        annual = next(c for c in record["cifras"] if c["id"] == "C01")["importe_meur"][3:]
        expected = {str(2027 + i): sum(annual[:i + 1]) for i in range(len(annual))}
        reading = self.data["lecturas_alternativas"]["base_sin_deflactar"]
        for component in (*reading["capa_comun"], *reading["anade"]["pp"]):
            self.assertEqual(component["importes_meur"], expected)

    def test_la_cobertura_se_reproduce_y_ninguna_exclusion_queda_sin_canal(self) -> None:
        for name, content in paquetes_cobertura.build().items():
            self.assertEqual((paquetes_cobertura.FOLDER / name).read_text(encoding="utf-8"), content, name)
        self.assertTrue(bateria.excluded_channels())


if __name__ == "__main__":
    unittest.main()
