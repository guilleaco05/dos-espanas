"""Interfaz local: rutas, protecciones y que la respuesta sea la del laboratorio. Impulsos artificiales."""

from __future__ import annotations

import io
import json
import re
import tempfile
import threading
import unittest
import zipfile
from http.client import HTTPConnection
from pathlib import Path
from unittest import mock

from comparacion import laboratorio, ramas
from interfaz import servidor

ROOT = Path(__file__).resolve().parents[1]
ESTATICOS = ROOT / "interfaz" / "static"


def peticion(valor=1.0, economia="A", id="prueba", **decision):
    base = ramas.rama_a_dict(ramas.neutral("base", "Base"))
    economias = base["economias"]
    economias = json.loads(json.dumps(economias))
    economias[economia][0] = {
        "legislatura": 2027, "tipo": "usuario", "nombre": None, "revocaciones": [],
        "decisiones": [{"id": "d1", "instrumento": "irpf", "valor_pp": valor, "inicio": 2028, "fin": None,
                        "financiacion": "F0", **decision}]}
    return {"id": id, "nombre": "Prueba", "padre": None, "entorno": base["entorno"], "economias": economias}


class Servidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.carpeta = tempfile.TemporaryDirectory()
        cls.parche = mock.patch.object(ramas, "RAMAS", Path(cls.carpeta.name))
        cls.parche.start()
        cls.server = servidor.crear(0)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.parche.stop()
        cls.carpeta.cleanup()

    def pedir(self, metodo, ruta, cuerpo=None, **cabeceras):
        conexion = HTTPConnection("127.0.0.1", self.port, timeout=120)
        self.addCleanup(conexion.close)
        if cuerpo is not None and not isinstance(cuerpo, (bytes, str)):
            cuerpo = json.dumps(cuerpo)
            cabeceras.setdefault("Content-Type", "application/json")
        conexion.request(metodo, ruta, cuerpo, cabeceras)
        respuesta = conexion.getresponse()
        return respuesta.status, respuesta.headers, respuesta.read()

    def json(self, metodo, ruta, cuerpo=None):
        estado, _, datos = self.pedir(metodo, ruta, cuerpo)
        return estado, json.loads(datos)

    def test_sirve_la_pagina_y_nada_mas(self) -> None:
        for ruta in ("/", "/app.js", "/estilo.css"):
            estado, cabeceras, _ = self.pedir("GET", ruta)
            self.assertEqual(estado, 200, ruta)
            self.assertEqual(cabeceras["Content-Security-Policy"], "default-src 'self'")
        for ruta in ("/servidor.py", "/../AGENTS.md", "/static/app.js", "/api/rama/..%2F..%2FAGENTS"):
            self.assertIn(self.pedir("GET", ruta)[0], (400, 404), ruta)

    def test_escucha_solo_en_local_y_rechaza_otros_host(self) -> None:
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.assertEqual(self.pedir("GET", "/api/config", Host="malo.example")[0], 403)
        self.assertEqual(self.pedir("POST", "/api/guardar", {"rama": peticion()}, Host="malo.example")[0], 403)

    def test_post_exige_json_y_limita_el_cuerpo(self) -> None:
        texto = json.dumps({"rama": peticion()})
        self.assertEqual(self.pedir("POST", "/api/guardar", texto, **{"Content-Type": "text/plain"})[0], 415)
        grande = " " * (servidor.MAX_CUERPO + 1)
        self.assertEqual(self.pedir("POST", "/api/guardar", grande, **{"Content-Type": "application/json"})[0], 413)
        self.assertEqual(self.pedir("POST", "/api/guardar", "{", **{"Content-Type": "application/json"})[0], 400)
        self.assertEqual(self.pedir("POST", "/api/otra", {"rama": peticion()})[0], 404)

    def test_ejecutar_coincide_con_el_laboratorio(self) -> None:
        estado, datos = self.json("POST", "/api/ejecutar", {"rama": peticion(), "origen": None})
        self.assertEqual(estado, 200)
        rama = servidor.borrador(peticion())
        directo = laboratorio.ejecutar_escenario(rama)
        neutral = laboratorio.ejecutar_escenario(ramas.neutral("neutral", "Neutral"))
        self.assertEqual(datos["huella"], directo.huella)
        filas = [r for r in laboratorio.comparar(neutral, "A", directo, "A") if r["variable"] == "debt_gdp_pct"]
        self.assertEqual(datos["diferencias"]["A_origen"]["debt_gdp_pct"]["diferencia"],
                         [r["diferencia"] for r in filas])
        self.assertEqual(datos["economias"]["A"]["series"]["debt_gdp_pct"], [r["alternativa"] for r in filas])
        self.assertEqual(datos["neutral"]["debt_gdp_pct"], [r["base"] for r in filas])
        self.assertEqual(sorted(datos["diferencias"]), ["A_origen", "B_A", "B_origen"])
        self.assertEqual(set(datos["neutral"]), set(laboratorio.INDICADORES))

    def test_una_economia_fuera_de_rango_no_publica_series_ni_diferencias(self) -> None:
        estado, datos = self.json("POST", "/api/ejecutar", {"rama": peticion(99.0), "origen": None})
        self.assertEqual(estado, 200)
        self.assertEqual(datos["economias"]["A"]["estado"], "fuera_de_rango")
        self.assertIsNone(datos["economias"]["A"]["series"])
        self.assertIsNone(datos["diferencias"]["B_A"])
        self.assertIsNone(datos["diferencias"]["A_origen"])
        self.assertIsNotNone(datos["diferencias"]["B_origen"])

    def test_los_errores_de_validacion_llegan_con_su_motivo(self) -> None:
        estado, datos = self.json("POST", "/api/ejecutar", {"rama": peticion(financiacion="F2"), "origen": None})
        self.assertEqual(estado, 400)
        self.assertIn("financiarse consigo mismo", datos["error"])
        estado, datos = self.json("POST", "/api/ejecutar", {"rama": peticion(), "origen": "no-existe"})
        self.assertEqual(estado, 400)
        self.assertIn("no existe la rama", datos["error"])
        rara = peticion()
        rara["economias"]["A"][0]["decisiones"][0]["instrumento"] = []
        self.assertEqual(self.json("POST", "/api/ejecutar", {"rama": rara, "origen": None})[0], 400)

    def test_guardar_no_sobrescribe_y_el_origen_guardado_anade_el_neutral(self) -> None:
        estado, guardada = self.json("POST", "/api/guardar", {"rama": peticion(id="guardada")})
        self.assertEqual(estado, 200)
        estado, datos = self.json("POST", "/api/guardar", {"rama": peticion(2.0, id="guardada")})
        self.assertEqual(estado, 400)
        self.assertIn("no se sobrescribe", datos["error"])
        estado, leida = self.json("GET", "/api/rama/guardada")
        self.assertEqual((estado, leida["huella"]), (200, guardada["huella"]))
        self.assertIn("guardada", self.json("GET", "/api/config")[1]["ramas"])
        datos = self.json("POST", "/api/ejecutar", {"rama": peticion(), "origen": "guardada"})[1]
        self.assertIn("A_neutral", datos["diferencias"])
        self.assertEqual(max(abs(v) for v in datos["diferencias"]["A_origen"]["debt_gdp_pct"]["diferencia"]), 0)
        self.assertGreater(max(abs(v) for v in datos["diferencias"]["A_neutral"]["debt_gdp_pct"]["diferencia"]), 0)

    def test_no_se_guarda_un_origen_que_no_es_el_guardado(self) -> None:
        rama = {**peticion(id="hija-falsa"), "padre": {"id": "no-guardada", "huella": "0" * 64}}
        estado, datos = self.json("POST", "/api/guardar", {"rama": rama})
        self.assertEqual(estado, 400, datos)

    def test_el_rango_cubre_las_seis_combinaciones(self) -> None:
        estado, datos = self.json("POST", "/api/rango", {"rama": peticion()})
        self.assertEqual(estado, 200)
        self.assertEqual(datos["ejecutadas"] + len(datos["excluidas"]), 12)
        deuda = datos["economias"]["A"]["debt_gdp_pct"]
        self.assertTrue(all(a <= b for a, b in zip(deuda["min"], deuda["max"])))
        self.assertEqual(set(datos["economias"]["B"]["debt_gdp_pct"]["max"]), {0.0})

    def test_el_rango_repite_con_theta_si_se_mueve_la_inversion(self) -> None:
        estado, datos = self.json("POST", "/api/rango", {"rama": peticion(0.5, instrumento="ig", partida="defensa")})
        self.assertEqual(estado, 200)
        self.assertEqual((datos["theta_ig"], datos["ejecutadas"], datos["extrapoladas"]), ([1.0, 0.0], 24, 0))

    def test_el_rango_repite_con_los_extremos_de_la_cuota_empresarial(self) -> None:
        estado, datos = self.json("POST", "/api/rango", {"rama": peticion(-1.0, instrumento="cot_emp")})
        self.assertEqual(estado, 200)
        self.assertEqual((datos["rho_emp"], datos["ejecutadas"]), ([1.0, 0.0], 24))

    def test_exportar_devuelve_un_zip(self) -> None:
        estado, cabeceras, datos = self.pedir("POST", "/api/exportar", {"rama": peticion()})
        self.assertEqual(estado, 200)
        self.assertEqual(cabeceras["Content-Type"].split(";")[0], "application/zip")
        nombres = zipfile.ZipFile(io.BytesIO(datos)).namelist()
        self.assertIn("prueba/rama.json", nombres)
        self.assertIn("prueba/A/results.csv", nombres)


class Fichas(unittest.TestCase):
    def test_una_ficha_por_indicador_y_los_ids_del_diccionario_existen(self) -> None:
        fichas = json.loads((ROOT / "interfaz" / "indicadores.json").read_text(encoding="utf-8"))["indicadores"]
        self.assertEqual(set(fichas), set(laboratorio.INDICADORES))
        diccionario = (ROOT / "docs" / "DICCIONARIO_INDICADORES.md").read_text(encoding="utf-8")
        for clave, ficha in fichas.items():
            if ficha["diccionario"] is not None:
                self.assertIn(f"| `{ficha['diccionario']}` |", diccionario, clave)
        self.assertEqual(len(servidor.config()["indicadores"]), len(laboratorio.INDICADORES))


class Neutralidad(unittest.TestCase):
    def test_la_pagina_no_nombra_partidos_ni_usa_colores(self) -> None:
        texto = " ".join(p.read_text(encoding="utf-8") for p in ESTATICOS.iterdir())
        self.assertIsNone(re.search(r"(?i)\b(psoe|pp\.es|vox|sumar|podemos|ciudadanos|ganador(?!a))\b", texto))
        colores = re.findall(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", (ESTATICOS / "estilo.css").read_text())
        for color in colores:
            largo = color if len(color) == 6 else "".join(c * 2 for c in color)
            self.assertEqual(len({largo[0:2], largo[2:4], largo[4:6]}), 1, f"#{color} no es un gris")


if __name__ == "__main__":
    unittest.main()
