"""Partidas de gasto, ig dividido y zonas de validez. Las decisiones son impulsos artificiales."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
import unittest
from pathlib import Path

from comparacion.laboratorio import PAIS, ejecutar_escenario, main
from comparacion.partidas import repartir
from comparacion.ramas import (
    Decision,
    Gobierno,
    decisiones_partida,
    derivar,
    neutral,
    rama_a_dict,
    rama_desde_dict,
)
from motor.inputs import INSTRUMENTS, PolicyChange
from motor.outputs import results_csv
from nucleo_contable.schema import ValidationError

ROOT = Path(__file__).resolve().parents[1]
COMPOSICION = ROOT / "data" / "processed" / "cofog_v1" / "composicion.json"


class Datos(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.datos = json.loads(COMPOSICION.read_text(encoding="utf-8"))

    def test_los_originales_son_los_usados(self) -> None:
        for fichero, huella in self.datos["originales_sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT / fichero).read_bytes()).hexdigest(), huella, fichero)

    def test_el_derivado_se_reconstruye(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.pop, 0)
        import cofog_normaliza
        self.assertEqual(cofog_normaliza.construir(), self.datos)

    def test_cada_partida_reparte_todo_y_suman_el_total(self) -> None:
        for nombre, partida in self.datos["partidas"].items():
            self.assertAlmostEqual(partida["s_g"] + partida["s_ig"], 1.0, msg=nombre)
            self.assertTrue(0 <= partida["s_g"] <= 1, nombre)
        for anio in self.datos["anios"]:
            for clave in ("g", "ig", "te"):
                self.assertAlmostEqual(sum(p["por_anio_meur"][anio][clave] for p in self.datos["partidas"].values()),
                                       self.datos["total_por_anio_meur"][anio][clave], msg=f"{anio} {clave}")

    def test_ningun_codigo_de_i_mas_d_se_cuenta_dos_veces(self) -> None:
        codigos = self.datos["codigos_i_mas_d"]
        self.assertEqual(len(codigos), len(set(codigos)))
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.pop, 0)
        from cofog_normaliza import PARTIDAS
        for nombre in ("defensa", "sanidad", "educacion"):
            mas, menos = PARTIDAS[nombre]
            self.assertTrue(set(menos) <= set(codigos), nombre)
            self.assertFalse(set(mas) & set(codigos), nombre)

BASE = neutral("base", "Base")


def con(id, economia, decisiones, origen=BASE):
    return derivar(origen, id, id, economia, Gobierno(2027, "usuario", None, tuple(decisiones)))


def trayectoria(resultado, economia="A"):
    return resultado.economias[economia].world[PAIS]


def una(instrumento, valor, financiacion="F0"):
    return con("u", "A", [Decision("d1", instrumento, valor, 2028, None, financiacion)])


class Partidas(unittest.TestCase):
    def test_equivale_a_sus_dos_instrumentos(self) -> None:
        by_item = con("p", "A", decisiones_partida("d1", "defensa", 0.5, 2028, None, "F0"))
        by_lever = con("q", "A", [Decision(f"x-{n}", n, v, 2028, None, "F0") for n, v in repartir("defensa", 0.5)])
        self.assertEqual(by_item.huella, by_lever.huella)
        self.assertEqual(results_csv(trayectoria(ejecutar_escenario(by_item))),
                         results_csv(trayectoria(ejecutar_escenario(by_lever))))

    def test_no_evaluable_con_su_motivo(self) -> None:
        with self.assertRaisesRegex(ValidationError, "no tiene un canal propio"):
            decisiones_partida("d1", "proteccion_social_no_contributiva", 1.0, 2028, None, "F0")

    def test_no_se_recorta_mas_de_lo_que_se_gasta(self) -> None:
        con("p", "A", decisiones_partida("d1", "defensa", -0.7, 2028, None, "F0"))
        with self.assertRaisesRegex(ValidationError, "mayor que lo que se gasta"):
            con("p", "A", decisiones_partida("d1", "defensa", -0.9, 2028, None, "F0"))
        with self.assertRaisesRegex(ValidationError, "mayor que lo que se gasta"):
            con("p", "A", [*decisiones_partida("d1", "defensa", -0.5, 2028, None, "F0"),
                           *decisiones_partida("d2", "defensa", -0.5, 2029, None, "F0")])

    def test_el_rotulo_solo_aparece_donde_lo_hay_y_vuelve_igual(self) -> None:
        rama = con("p", "A", [*decisiones_partida("d1", "sanidad", 0.3, 2028, None, "F0"),
                              Decision("d2", "iva", 0.5, 2028, None, "F0")])
        datos = json.loads(json.dumps(rama_a_dict(rama)))
        rotulos = [d.get("partida") for d in datos["economias"]["A"][0]["decisiones"]]
        self.assertEqual(rotulos, ["sanidad", "sanidad", None])
        self.assertNotIn("partida", datos["economias"]["A"][0]["decisiones"][2])
        self.assertEqual(rama_desde_dict(datos), rama)

    def test_financiada_con_gasto_avisa_y_se_anula_en_g(self) -> None:
        result = ejecutar_escenario(con("p", "A", decisiones_partida("d1", "defensa", 0.5, 2028, None, "F1")))
        self.assertTrue(any("se anula" in a for a in result.avisos))
        # La parte de consumo se anula; la de inversion se paga recortando consumo.
        policy = trayectoria(result).record(2030).policy
        investment = dict(repartir("defensa", 0.5))["ig"]
        self.assertAlmostEqual(policy["ig"], investment)
        self.assertAlmostEqual(policy["g"], -investment)
        with self.assertRaises(ValidationError):
            una("g", 0.5, "F1")

    def test_intercambio_de_a_y_b(self) -> None:
        one = decisiones_partida("d1", "i_mas_d", 0.4, 2028, None, "F0")
        two = decisiones_partida("d2", "educacion", -0.4, 2028, None, "F2")
        ab = ejecutar_escenario(con("y", "B", two, origen=con("x", "A", one)))
        ba = ejecutar_escenario(con("w", "B", one, origen=con("z", "A", two)))
        self.assertEqual(results_csv(trayectoria(ab, "A")), results_csv(trayectoria(ba, "B")))
        self.assertEqual(results_csv(trayectoria(ab, "B")), results_csv(trayectoria(ba, "A")))

    def test_linea_de_comandos(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["--economia", "A", "--partida", "defensa", "--valor", "0.5", "--desde", "2028",
                         "--financiacion", "F0"])
        self.assertEqual(code, 0)
        self.assertIn("theta_ig = 0", out.getvalue())


class Theta(unittest.TestCase):
    def test_sin_decision_de_ig_no_cambia_nada(self) -> None:
        rama = una("g", 0.5)
        self.assertEqual(results_csv(trayectoria(ejecutar_escenario(rama, 0.0))),
                         results_csv(trayectoria(ejecutar_escenario(rama, 1.0))))
        self.assertEqual(ejecutar_escenario(rama).avisos, ())

    def test_con_theta_cero_el_capital_publico_no_se_mueve(self) -> None:
        def capital(resultado):
            return trayectoria(resultado).series("public_capital_vs_reference")

        base = capital(ejecutar_escenario(BASE))
        none = ejecutar_escenario(una("ig", 1.0), 0.0)
        full = ejecutar_escenario(una("ig", 1.0))
        for a, b in zip(capital(none), base):
            self.assertAlmostEqual(a, b, places=10)
        self.assertGreater(capital(full)[-1], base[-1] + 0.05)
        self.assertEqual((none.theta_ig, full.theta_ig), (0.0, 1.0))
        self.assertTrue(any("theta_ig = 1" in a for a in full.avisos))


class Zonas(unittest.TestCase):
    def test_bordes_del_motor(self) -> None:
        for name, limits in INSTRUMENTS.items():
            for edge, guard, step in ((limits.minimum, limits.guard_minimum, -0.001),
                                      (limits.maximum, limits.guard_maximum, 0.001)):
                with self.subTest(name=name, edge=edge):
                    PolicyChange(name, "2028", edge)
                    with self.assertRaises(ValidationError):
                        PolicyChange(name, "2028", edge + step)
                    PolicyChange(name, "2028", guard, extrapolate=True)
                    with self.assertRaises(ValidationError):
                        PolicyChange(name, "2028", guard + step, extrapolate=True)

    def test_el_laboratorio_marca_la_extrapolacion(self) -> None:
        inside = ejecutar_escenario(una("irpf", 3.0)).economias["A"]
        self.assertEqual(inside.extrapolacion, ())
        outside = ejecutar_escenario(una("irpf", 3.5)).economias["A"]
        self.assertEqual(outside.estado, "ejecutable")
        self.assertEqual(outside.extrapolacion[0], ("irpf", 2028, 3.5, 3.0))
        self.assertEqual(len(outside.extrapolacion), 2046 - 2028 + 1)

    def test_en_las_guardas_no_se_rompe(self) -> None:
        for name, limits in INSTRUMENTS.items():
            for value in (limits.guard_minimum, limits.guard_maximum):
                for theta, rho in [(t, r) for t in ((1.0, 0.0) if name == "ig" else (None,))
                                   for r in ((1.0, 0.0) if name == "cot_emp" else (None,))]:
                    with self.subTest(name=name, value=value, theta=theta, rho=rho):
                        item = ejecutar_escenario(una(name, value), theta, rho).economias["A"]
                        self.assertIn(item.estado, ("ejecutable", "no_convergente", "fuera_de_dominio"),
                                      item.detalle)


if __name__ == "__main__":
    unittest.main()
