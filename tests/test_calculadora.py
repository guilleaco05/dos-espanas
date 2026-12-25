"""Calculadora estatica: formulas con casos resueltos, separacion y datos archivados."""

from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

import calculadora
from calculadora import banda, datos, efecto
from calculadora.__main__ import main
from nucleo_contable.schema import ValidationError

ROOT = Path(__file__).resolve().parents[1]
BASES = {"ejercicios": {"irpf": 2024, "iva": 2025, "is": 2024},
         "pib_eur": {"2024": 1000.0, "2025": 2000.0},
         "irpf_deducciones": {"552": {"nombre": "x", "importe_eur": 100.0}},
         "iva_consumo": {"Total": 999.0, "Pan": 110.0, "Leche": 55.0},
         "is_bases": {"tramos": [{"desde_miles": 0, "hasta_miles": 50, "base_eur": 100.0},
                                 {"desde_miles": 50, "hasta_miles": 100, "base_eur": 200.0},
                                 {"desde_miles": 100, "hasta_miles": None, "base_eur": 5000.0}]}}


def script(nombre: str):
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        return __import__(nombre)
    finally:
        sys.path.pop(0)


class Formulas(unittest.TestCase):
    def test_deduccion_con_la_variacion_relativa_del_porcentaje(self) -> None:
        antes = {"partida": "552", "porcentaje": 0.40}
        subida = efecto("irpf", "irpf_deduccion", antes, {"porcentaje": 0.50}, BASES)
        self.assertAlmostEqual(subida.euros, -25.0)  # mas deduccion, menos recaudacion
        self.assertAlmostEqual(subida.pp_pib, -2.5)
        self.assertAlmostEqual(efecto("irpf", "irpf_deduccion", antes, {"porcentaje": 0.0}, BASES).euros, 100.0)

    def test_reclasificacion_quita_el_iva_del_gasto(self) -> None:
        antes = {"categorias": ["Pan", "Leche"], "tipo": 0.10}
        baja = efecto("iva", "iva_reclasifica", antes, {"tipo": 0.04}, BASES)
        self.assertAlmostEqual(baja.euros, -0.06 * 165.0 / 1.10)
        self.assertEqual(baja.ejercicio, 2025)
        self.assertEqual(efecto("iva", "iva_reclasifica", antes, {"tipo": 0.10}, BASES).euros, 0.0)

    def test_sociedades_suma_los_tramos_hasta_el_limite(self) -> None:
        antes = {"cifra_negocios_hasta_miles": 100, "tipo": 0.25}
        self.assertAlmostEqual(efecto("is", "is_tipo", antes, {"tipo": 0.23}, BASES).euros, -6.0)
        self.assertGreater(efecto("is", "is_tipo", antes, {"tipo": 0.30}, BASES).euros, 0)

    def test_rechaza_lo_que_no_se_puede_calcular(self) -> None:
        casos = [
            ("irpf", "irpf_escala_general", {}, {}, "rendimientos"),
            ("iva", "iva_tipo", {}, {}, "ventas entre empresas"),
            ("iva", "is_tipo", {}, {}, "desconocida"),
            ("irpf", "irpf_deduccion", {"partida": "999", "porcentaje": 0.1}, {"porcentaje": 0.2}, "sin datos"),
            ("irpf", "irpf_deduccion", {"partida": "552", "porcentaje": 40}, {"porcentaje": 0.2}, "fraccion"),
            ("irpf", "irpf_deduccion", {"partida": "552", "porcentaje": 0.0}, {"porcentaje": 0.2}, "no existe"),
            ("iva", "iva_reclasifica", {"categorias": ["Total"], "tipo": 0.1}, {"tipo": 0.2}, "sin datos"),
            ("iva", "iva_reclasifica", {"categorias": ["Pan", "Pan"], "tipo": 0.1}, {"tipo": 0.2}, "repetidos"),
            ("is", "is_tipo", {"cifra_negocios_hasta_miles": 70, "tipo": 0.25}, {"tipo": 0.2}, "no es un limite"),
            ("is", "is_tipo", {"cifra_negocios_hasta_miles": 50, "tipo": 0.25}, {"tipo": 0.2, "x": 1}, "campos"),
        ]
        for impuesto, categoria, antes, despues, texto in casos:
            with self.subTest(categoria=categoria, texto=texto), self.assertRaisesRegex(ValidationError, texto):
                efecto(impuesto, categoria, antes, despues, BASES)

    def test_la_banda_es_por_tamano_del_efecto(self) -> None:
        for valor in (-100.0, 100.0):
            baja, alta = banda(valor, [-0.2, 0.2])
            self.assertAlmostEqual(abs(baja), 80.0)
            self.assertAlmostEqual(abs(alta), 120.0)
        self.assertEqual(banda(100.0, [0.5]), (100.0, 150.0))
        self.assertIsNone(banda(100.0, []))
        self.assertIsNone(banda(100.0, [-1.0, 0.1]))


class Datos(unittest.TestCase):
    def test_los_originales_son_los_usados_y_el_derivado_se_reconstruye(self) -> None:
        archivados = datos()
        for fichero, huella in archivados["originales_sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT / fichero).read_bytes()).hexdigest(), huella, fichero)
        self.assertEqual(script("fiscal_normaliza").construir(), archivados)

    def test_el_inventario_se_reconstruye_y_ninguna_reforma_entra(self) -> None:
        archivado = json.loads((ROOT / "data/processed/fiscal_v1/inventario_reformas.json").read_text("utf-8"))
        self.assertEqual(script("fiscal_inventario").construir(), archivado)
        self.assertFalse(any(c["entra"] for c in archivado["candidatas"]))
        self.assertEqual(archivado["reformas_que_cumplen"], {"irpf": [], "iva": [], "is": []})

    def test_con_los_datos_reales_se_calcula_por_la_linea_de_comandos(self) -> None:
        cambio = {"impuesto": "is", "categoria": "is_tipo",
                  "antes": {"cifra_negocios_hasta_miles": 1000, "tipo": 0.25}, "despues": {"tipo": 0.23}}
        with tempfile.TemporaryDirectory() as folder:
            fichero = Path(folder) / "cambio.json"
            fichero.write_text(json.dumps(cambio), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as salida:
                self.assertEqual(main([str(fichero)]), 0)
        self.assertIn("-542 millones", salida.getvalue())
        self.assertIn("no se usa en los paquetes", salida.getvalue())


class Separacion(unittest.TestCase):
    def test_no_importa_la_comparacion_ni_lee_fichas(self) -> None:
        for path in Path(calculadora.__file__).parent.glob("*.py"):
            texto = path.read_text(encoding="utf-8")
            for nodo in ast.walk(ast.parse(texto)):
                modulos = ([a.name for a in nodo.names] if isinstance(nodo, ast.Import)
                           else [nodo.module or ""] if isinstance(nodo, ast.ImportFrom) else [])
                self.assertFalse([m for m in modulos if m.startswith(("comparacion", "scripts"))], path.name)
            for prohibido in ("politicas", "perfiles", "extraccion"):
                self.assertNotIn(prohibido, texto, path.name)


if __name__ == "__main__":
    unittest.main()
