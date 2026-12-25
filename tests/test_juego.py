"""«Te toca gobernar»: cuentas en euros, traduccion al motor y lo que no debe volver a decirse mal."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from comparacion import laboratorio, ramas
from interfaz import juego, servidor

ESTATICOS = Path(__file__).resolve().parents[1] / "interfaz" / "static"
NADA = {"gasto": {}, "impuestos": {}}


def pais(gasto=None, impuestos=None):
    return {"gasto": gasto or {}, "impuestos": impuestos or {}}


class Datos(unittest.TestCase):
    def test_las_partidas_cubren_todo_el_gasto_una_sola_vez(self) -> None:
        total = juego.leer("TE")
        for i, anio in enumerate(juego.ANIOS):
            suma = sum(p["serie"][i] for p in juego.partidas().values())
            self.assertLess(abs(suma - total["TOTAL", anio]), 20, anio)  # Eurostat redondea cada funcion

    def test_todas_las_lineas_tienen_el_mismo_tope_relativo(self) -> None:
        for linea in (*(p for p in juego.partidas().values() if p["movil"]), *juego.impuestos().values()):
            hoy = linea["hoy"] if "hoy" in linea else linea["serie"][-1]
            self.assertAlmostEqual(100 * linea["tope"] / hoy, juego.TOPE_PCT, delta=0.7, msg=linea["nombre"])

    def test_los_ingresos_y_lo_prestado_suman_el_gasto(self) -> None:
        self.assertAlmostEqual(sum(juego.config()["ingresos"].values()), juego._core()["gov_expenditure_meur", "2024"])


class Traduccion(unittest.TestCase):
    def test_los_euros_no_se_pierden_al_pasar_a_puntos(self) -> None:
        pp = juego.niveles(pais({"sanidad": 5000, "defensa": -1000}, {"irpf": 2000}))
        pib = juego._core()["gdp_nominal_meur", "2025"]
        self.assertAlmostEqual((pp["g"] + pp["ig"]) * pib / 100, 4000)
        self.assertAlmostEqual(pp["irpf"] * pib / 100, 2000)

    def test_rechaza_lo_que_no_se_puede_cambiar(self) -> None:
        tope = juego.partidas()["sanidad"]["tope"]
        for malo in (pais({"vejez": 100}), pais({"otra": 100}), pais({"sanidad": tope + 100}), pais({"sanidad": "5"}),
                     pais({"sanidad": True}), pais({"sanidad": float("nan")}), {"gasto": {}}, pais([1])):
            with self.assertRaises(juego.ValidationError):
                juego.niveles(malo)


class Efectos(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.credito = juego.presupuesto({"A": pais({"sanidad": 15000}), "B": NADA})

    def test_sin_tocar_nada_no_cambia_nada(self) -> None:
        for senda in self.credito["paises"]["B"]["cambio"].values():
            self.assertEqual({v for par in senda for v in par}, {0.0})

    def test_gastar_a_credito_siempre_deja_mas_deuda_en_euros(self) -> None:
        cambio = self.credito["paises"]["A"]["cambio"]
        for anio in range(2028, 2047):
            self.assertGreater(cambio["deuda"][self.credito["periodos"].index(anio)][0], 0, anio)
        # Por esto no basta el porcentaje: en 2030 baja aunque se deba mas.
        self.assertLess(cambio["deuda_pct"][self.credito["periodos"].index(2030)][1], 0)

    def test_las_dos_espanas_son_intercambiables(self) -> None:
        otra = juego.presupuesto({"A": NADA, "B": pais({"sanidad": 15000})})
        self.assertEqual(otra["paises"]["B"]["cambio"], self.credito["paises"]["A"]["cambio"])
        for ida, vuelta in zip(otra["diferencia"]["deuda"], self.credito["diferencia"]["deuda"]):
            self.assertEqual(ida, [-vuelta[1], -vuelta[0]])

    def test_coincide_con_el_laboratorio(self) -> None:
        caso, pp = juego.casos()[0], self.credito["paises"]["A"]["niveles_pp"]
        neutral = ramas.neutral("neutral", "Neutral", *caso[:2])
        rama = ramas.derivar(neutral, "prueba", "Prueba", "A", ramas.Gobierno(2027, "usuario", None, tuple(
            ramas.Decision(f"d-{n}", n, v, 2027, None, "F0") for n, v in pp.items())))
        filas = laboratorio.comparar(*(laboratorio.ejecutar_escenario(r, caso[2]) for r in (neutral,)), "A",
                                     laboratorio.ejecutar_escenario(rama, caso[2]), "A", ("gdp_real_meur_2025",))
        self.assertEqual(list(juego.correr(caso, tuple(pp.items()))["series"]["produccion"]),
                         [f["alternativa"] for f in filas])

    def test_los_extremos_se_calculan_o_se_avisa(self) -> None:
        todo = {k: p["tope"] for k, p in juego.partidas().items() if p["movil"]}
        datos = juego.presupuesto({"A": pais(todo), "B": pais({k: -v for k, v in todo.items()})})
        for p in datos["paises"].values():
            self.assertTrue(p["viable"] and p["extrapola"])


class Pagina(unittest.TestCase):
    def test_cada_partida_dice_que_no_se_sabe_y_quien_decide(self) -> None:
        texto = (ESTATICOS / "juego.js").read_text(encoding="utf-8")
        for id, p in juego.partidas().items():
            if p["movil"]:
                self.assertRegex(texto, rf"\n  {id}: {{ nosabe: \".+\", ley: \[")

    def test_no_usa_estilos_ni_codigo_en_linea(self) -> None:
        """La politica de contenido los bloquearia sin avisar."""
        for nombre in ("juego.html", "juego.js"):
            self.assertIsNone(re.search(r"style=|\son\w+=\"", (ESTATICOS / nombre).read_text(encoding="utf-8")), nombre)

    def test_la_configuracion_es_json(self) -> None:
        json.dumps(juego.config(), allow_nan=False)
        self.assertIs(servidor.ACCIONES["/api/presupuesto"], juego.presupuesto)


if __name__ == "__main__":
    unittest.main()
