"""El diseno del instrumento de cotizaciones es el que se sello."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import unittest
from pathlib import Path

from comparacion.laboratorio import PAIS, ejecutar_escenario, main
from comparacion.ramas import Decision, Gobierno, derivar, neutral
from motor.outputs import results_csv
from nucleo_contable.schema import ValidationError

ROOT = Path(__file__).resolve().parents[1]


class Sellado(unittest.TestCase):
    def test_el_diseno_y_la_revision_no_han_cambiado(self) -> None:
        registro = json.loads((ROOT / "politicas/instrumento_cotizaciones_registro.json").read_text(encoding="utf-8"))
        for clave, campo in (("diseno", "fichero"), ("revision", "informe")):
            item = registro[clave]
            contenido = (ROOT / item[campo]).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(hashlib.sha256(contenido).hexdigest(), item["sha256_lf"], item[campo])

BASE = neutral("base", "Base")


def con(id, economia, instrumento, valor, financiacion="F0", origen=BASE):
    gobierno = Gobierno(2027, "usuario", None, (Decision("d1", instrumento, valor, 2028, None, financiacion),))
    return derivar(origen, id, id, economia, gobierno)


def trayectoria(instrumento, valor, rho=None):
    rama = BASE if instrumento is None else con("u", "A", instrumento, valor)
    return ejecutar_escenario(rama, None, rho).economias["A"].world[PAIS]


class Palancas(unittest.TestCase):
    def test_recaudacion_ex_ante(self) -> None:
        for name in ("cot_trab", "cot_emp"):
            for rho in (1.0, 0.0):
                with self.subTest(name=name, rho=rho):
                    record = trayectoria(name, 1.0, rho).record(2030)
                    extra = record.revenue.social_contributions - record.social_contributions
                    firm = (1 - rho) * 0.01 * record.state.pd * record.state.gdp if name == "cot_emp" else 0.0
                    self.assertAlmostEqual(extra, firm, places=4)
                    self.assertEqual(record.policy[name], 1.0)

    def test_la_cuota_del_trabajador_actua_como_el_irpf(self) -> None:
        a, b = trayectoria("cot_trab", 1.0), trayectoria("irpf", 1.0)
        for name in ("gdp_real_meur_2025", "employment_ths", "debt_gdp_pct", "labour_force_ths",
                     "gasto_pensiones_pct_pib"):
            if name in a.final.values:
                for x, y in zip(a.series(name), b.series(name)):
                    self.assertAlmostEqual(x, y, places=6, msg=name)
        for x, y in zip(a.records, b.records):
            self.assertAlmostEqual(x.pensions.total, y.pensions.total, places=4)

    def test_con_rho_uno_las_dos_cuotas_son_iguales(self) -> None:
        self.assertEqual(results_csv(trayectoria("cot_emp", 1.0, 1.0)), results_csv(trayectoria("cot_trab", 1.0)))

    def test_con_rho_cero_la_cuota_empresarial_baja_la_inversion(self) -> None:
        base, firm = trayectoria(None, 0.0), trayectoria("cot_emp", 1.0, 0.0)
        self.assertLess(firm.record(2028).volumes.private_investment, base.record(2028).volumes.private_investment)
        self.assertEqual(firm.record(2029).state.labour_force_ths, base.record(2029).state.labour_force_ths)
        self.assertGreater(firm.record(2030).employer_incidence.total, 0)

    def test_intercambio_de_a_y_b(self) -> None:
        one = con("y", "B", "cot_emp", -1.0, origen=con("x", "A", "cot_trab", 0.5))
        two = con("w", "B", "cot_trab", 0.5, origen=con("z", "A", "cot_emp", -1.0))
        ab, ba = ejecutar_escenario(one, rho_emp=0.0), ejecutar_escenario(two, rho_emp=0.0)
        for left, right in (("A", "B"), ("B", "A")):
            self.assertEqual(results_csv(ab.economias[left].world[PAIS]), results_csv(ba.economias[right].world[PAIS]))

    def test_financiar_con_irpf(self) -> None:
        with self.assertRaisesRegex(ValidationError, "equivalente"):
            con("p", "A", "cot_trab", 1.0, "F2")
        result = ejecutar_escenario(con("p", "A", "cot_emp", 1.0, "F2"))
        self.assertTrue(any("se anula" in a for a in result.avisos))

    def test_linea_de_comandos_muestra_los_dos_extremos(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["--economia", "A", "--instrumento", "cot_emp", "--valor", "-1", "--desde", "2028",
                         "--financiacion", "F0"])
        self.assertEqual(code, 0)
        self.assertIn("rho_emp = 0", out.getvalue())


if __name__ == "__main__":
    unittest.main()
