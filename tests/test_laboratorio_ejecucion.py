"""Ejecucion del laboratorio. Las decisiones son impulsos artificiales, sin relacion con ningun partido."""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from comparacion import laboratorio
from comparacion.laboratorio import PAIS, comparar, ejecutar_escenario, exportar, main
from comparacion.ramas import Decision, Gobierno, derivar, neutral
from motor.inputs import INSTRUMENTS
from motor.outputs import results_csv
from nucleo_contable.schema import ValidationError

ROOT = Path(__file__).resolve().parents[1]
BASE = neutral("base", "Base")


def con(id, economia, *decisiones, origen=BASE):
    return derivar(origen, id, id, economia, Gobierno(2027, "usuario", "Gobierno X", decisiones))


def csv(resultado, economia) -> str:
    return results_csv(resultado.economias[economia].world[PAIS])


UNO = Decision("d1", "iva", 1.0, 2027, None, "F0")
DOS = Decision("d2", "g", 0.5, 2029, None, "F0")


class Ejecucion(unittest.TestCase):
    def test_neutral_identico_a_la_referencia(self) -> None:
        stored = (ROOT / "resultados/motor_0.8.3/cohortes_moderada_v2/results.csv").read_text(encoding="utf-8")
        result = ejecutar_escenario(BASE)
        self.assertEqual(csv(result, "A"), stored)
        self.assertEqual(csv(result, "B"), stored)

    def test_intercambio_de_a_y_b(self) -> None:
        one = ejecutar_escenario(con("y", "B", DOS, origen=con("x", "A", UNO)))
        two = ejecutar_escenario(con("w", "B", UNO, origen=con("z", "A", DOS)))
        self.assertEqual(csv(one, "A"), csv(two, "B"))
        self.assertEqual(csv(one, "B"), csv(two, "A"))

    def test_la_cache_no_se_puede_alterar(self) -> None:
        rama = con("x", "A", Decision("d1", "g", 0.5, 2028, None, "F2"))
        row = ejecutar_escenario(rama).economias["A"].financiacion[0]
        with self.assertRaises(TypeError):
            row["compensacion_meur"] = 0.0

    def test_mismo_puente(self) -> None:
        result = ejecutar_escenario(con("x", "A", UNO))
        base = ejecutar_escenario(BASE)
        bridge = base.economias["A"].world[PAIS].record(2026).values
        for name in ("A", "B"):
            self.assertEqual(result.economias[name].world[PAIS].record(2026).values, bridge)


def unica(instrumento, valor, inicio=2028, financiacion="F0", fin=None):
    return ejecutar_escenario(con("u", "A", Decision("d1", instrumento, valor, inicio, fin, financiacion)))


def extremo():
    values = {n: (INSTRUMENTS[n].maximum if n in ("iva", "irpf", "is") else INSTRUMENTS[n].minimum)
              for n in ("iva", "irpf", "is", "g", "ig")}
    return con("e", "A", *(Decision(n, n, v, 2027, None, "F0") for n, v in values.items()))


class Financiacion(unittest.TestCase):
    def test_caso_resuelto(self) -> None:
        item = unica("g", 1.0, financiacion="F2").economias["A"]
        rows = {r["periodo"]: r for r in item.financiacion}
        self.assertEqual(item.pasadas, 4)
        for year, euros in (("2028", 18792), ("2029", 19306), ("2036", 22827), ("2046", 30211)):
            self.assertEqual(round(-rows[year]["saldo_decisiones_meur"]), euros)
            self.assertEqual(round(rows[year]["compensacion_meur"]), euros)
        self.assertEqual(round(rows["2028"]["desfase_retardos_meur"]), 3758)
        record = item.world[PAIS].record(2028)
        self.assertAlmostEqual(record.policy["irpf"], 1.019248, places=5)
        self.assertAlmostEqual(record.policy["g"], 0.8, places=12)

    def test_entregable(self) -> None:
        rows = comparar(ejecutar_escenario(BASE), "A", unica("irpf", 1.0), "A")
        got = {(r["periodo"], r["variable"]): r for r in rows}
        for year, gdp, balance, debt in (("2028", -0.668, 0.692, 0.072), ("2036", -0.286, 1.080, -5.301),
                                         ("2046", -0.105, 1.711, -16.760)):
            self.assertAlmostEqual(got[year, "gdp_real_meur_2025"]["diferencia_pct"], gdp, places=3)
            self.assertAlmostEqual(got[year, "balance_gdp_pct"]["diferencia"], balance, places=3)
            self.assertAlmostEqual(got[year, "debt_gdp_pct"]["diferencia"], debt, places=3)
        self.assertIsNone(got["2030", "debt_gdp_pct"]["diferencia_pct"])
        self.assertEqual({r["variable"] for r in rows}, set(laboratorio.INDICADORES))

    def test_extremos_convergen(self) -> None:
        for name, limits in INSTRUMENTS.items():
            for value in (limits.minimum, limits.maximum):
                for mode in ("F0", "F1", "F2"):
                    if (name, mode) in (("g", "F1"), ("irpf", "F2"), ("cot_trab", "F2")):
                        continue
                    with self.subTest(name=name, value=value, mode=mode):
                        state = unica(name, value, 2027, mode).economias["A"].estado
                        self.assertIn(state, ("ejecutable", "fuera_de_rango"))


class Inviabilidad(unittest.TestCase):
    def test_fuera_de_rango(self) -> None:
        item = unica("irpf", 10.5).economias["A"]
        self.assertEqual(item.estado, "fuera_de_rango")
        self.assertEqual(item.fuera_de_rango[0], ("irpf", 2028, 10.5, 10.0))
        self.assertIsNone(item.world)

    def test_la_suma_manda(self) -> None:
        result = ejecutar_escenario(con("s", "A", Decision("x", "g", 3.0, 2027, None, "F0"),
                                        Decision("y", "g", -2.0, 2027, None, "F0")))
        self.assertEqual(result.economias["A"].estado, "ejecutable")

    def test_fuera_de_dominio_y_comparacion(self) -> None:
        result = ejecutar_escenario(extremo())
        item = result.economias["A"]
        self.assertEqual((item.estado, item.anio), ("fuera_de_dominio", 2042))
        self.assertFalse(result.comparable)
        with self.assertRaises(ValidationError):
            comparar(result, "A", result, "B")
        self.assertIsNotNone(result.economias["B"].world)

    def test_no_convergente(self) -> None:
        laboratorio._CACHE.clear()
        with mock.patch.object(laboratorio, "MAX_PASADAS", 1):
            item = unica("g", 1.0, financiacion="F2").economias["A"]
        laboratorio._CACHE.clear()
        self.assertEqual(item.estado, "no_convergente")


class Entrada(unittest.TestCase):
    def test_cache_y_etiqueta(self) -> None:
        laboratorio._CACHE.clear()
        first = unica("iva", 1.0)
        with mock.patch.object(laboratorio, "run_world", side_effect=AssertionError("no debe simular")):
            again = ejecutar_escenario(con("otro", "A", Decision("zz", "iva", 1.0, 2028, None, "F0")))
        self.assertEqual(again.rama.id, "otro")
        self.assertEqual(again.economias, first.economias)
        self.assertEqual(first.economias["A"].world.policies[PAIS].label, "laboratorio")

    def test_exportar(self) -> None:
        result = unica("g", 1.0, financiacion="F2")
        with tempfile.TemporaryDirectory() as folder:
            one, two = Path(folder) / "uno", Path(folder) / "dos"
            exportar(result, one)
            exportar(result, two)
            files = sorted(p.relative_to(one).as_posix() for p in one.rglob("*") if p.is_file())
            for name in ("rama.json", "resultado.json", "financiacion.csv", "diferencias.csv", "A/results.csv"):
                self.assertIn(name, files)
            for name in files:
                if name != "resultado.json":
                    self.assertEqual((one / name).read_bytes(), (two / name).read_bytes(), name)
            self.assertTrue(json.loads((one / "resultado.json").read_text())["comparable"])
            with self.assertRaises(ValidationError):
                exportar(result, one)

    def test_linea_de_comandos(self) -> None:
        args = "--economia A --instrumento irpf --valor 1 --desde 2028 --financiacion F0".split()
        previous = os.getcwd()
        with tempfile.TemporaryDirectory() as folder:
            os.chdir(folder)
            try:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = main(args)
                self.assertEqual(os.listdir(folder), [])
            finally:
                os.chdir(previous)
        self.assertEqual(code, 0)
        self.assertIn("A frente al neutral", output.getvalue())


if __name__ == "__main__":
    unittest.main()
