"""Paquetes, batería y etiquetas. Solo paquetes inventados: los reales no se ejecutan antes del bloque 21."""

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import paquetes_cobertura  # noqa: E402

from comparacion import bateria, paquetes  # noqa: E402
from comparacion.laboratorio import entorno  # noqa: E402
from motor.sensitivity import STRUCTURAL_VARIANTS  # noqa: E402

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
