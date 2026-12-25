"""Bloque 6: ramas y herencia. Las decisiones son impulsos artificiales, sin relacion con ningun partido."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from comparacion.escenarios import PERIODS
from comparacion.ramas import (
    Decision, Gobierno, Revocacion, cargar, compensacion, derivar, guardar, neutral,
    niveles, rama_a_dict, rama_desde_dict, vigentes,
)
from nucleo_contable.schema import ValidationError

ROOT = Path(__file__).resolve().parents[1]
UNO = (1.0,) * len(PERIODS)
EJEMPLO = json.loads(re.search(r"```json\n(.*?)```",
                               (ROOT / "docs/DISENO_FASE_1.md").read_text(encoding="utf-8"), re.S)[1])


def decision(id="d1", instrumento="irpf", valor=1.0, inicio=2028, fin=None, financiacion="F0") -> Decision:
    return Decision(id, instrumento, valor, inicio, fin, financiacion)


def usuario(year, *decisiones, revocaciones=(), nombre="G") -> Gobierno:
    return Gobierno(year, "usuario", nombre, decisiones, revocaciones)


BASE = neutral("base", "Base")


def nivel(rama, instrumento, year, economia="A") -> float:
    return niveles(vigentes(rama, economia), UNO)[instrumento][PERIODS.index(str(year))]


class Documento(unittest.TestCase):
    def test_el_ejemplo_se_lee_guarda_y_relee_igual(self) -> None:
        stored = cargar("ejemplo-irpf-2028")
        document = {**EJEMPLO, "huella": stored.huella}
        self.assertEqual(rama_a_dict(stored), document)
        self.assertEqual(rama_a_dict(rama_desde_dict(document)), document)
        with tempfile.TemporaryDirectory() as folder:
            guardar(stored, Path(folder))
            self.assertEqual(rama_a_dict(cargar(stored.id, Path(folder))), document)
            with self.assertRaises(ValidationError):
                guardar(stored, Path(folder))


class Validacion(unittest.TestCase):
    def rechaza(self, cambio) -> None:
        data = rama_a_dict(BASE)
        cambio(data)
        with self.assertRaises(ValidationError):
            rama_desde_dict(data)

    def gobierno(self, data, **values) -> None:
        d = {"id": "d1", "instrumento": "irpf", "valor_pp": 1.0, "inicio": 2028, "fin": None,
             "financiacion": "F0", **values}
        data["economias"]["A"][0] = {"legislatura": 2027, "tipo": "usuario", "nombre": None,
                                     "decisiones": [d], "revocaciones": []}

    def test_reglas(self) -> None:
        cases = {
            "clave de mas": lambda d: d.update(extra=1),
            "id con ruta": lambda d: d.update(id="../x"),
            "falta una legislatura": lambda d: d["economias"]["A"].pop(),
            "sin economia B": lambda d: d["economias"].pop("B"),
            "sin_cambios con nombre": lambda d: d["economias"]["A"][0].update(nombre="G"),
            "plantilla": lambda d: d.update(procedencia=["psoe"]),
            "variante": lambda d: d["entorno"].update(variante_pensiones="otra"),
            "parametros v2": lambda d: d["entorno"].update(parametros="motor_parametros_v2"),
            "huella": lambda d: d.update(huella="0" * 64),
            "valor cero": lambda d: self.gobierno(d, valor_pp=0),
            "valor no numerico": lambda d: self.gobierno(d, valor_pp="1"),
            "anio puente": lambda d: self.gobierno(d, inicio=2026),
            "otra legislatura": lambda d: self.gobierno(d, inicio=2031),
            "fin anterior": lambda d: self.gobierno(d, fin=2027),
            "instrumento": lambda d: self.gobierno(d, instrumento="smi"),
            "g con F1": lambda d: self.gobierno(d, instrumento="g", financiacion="F1"),
            "irpf con F2": lambda d: self.gobierno(d, financiacion="F2"),
        }
        for name, change in cases.items():
            with self.subTest(name):
                self.rechaza(change)

    def test_revocaciones_invalidas(self) -> None:
        first = usuario(2027, decision(fin=2032))
        for year, revocations in ((2031, (Revocacion("otra", 2031),)), (2035, (Revocacion("d1", 2035),)),
                                  (2027, (Revocacion("d1", 2028),)),
                                  (2031, (Revocacion("d1", 2031), Revocacion("d1", 2032)))):
            with self.subTest(revocations=revocations), self.assertRaises(ValidationError):
                governments = ([first, usuario(year, revocaciones=revocations)] if year != 2027
                               else [usuario(2027, decision(fin=2032), revocaciones=revocations)])
                derivar(BASE, "r", "r", "A", *governments)

    def test_id_de_decision_repetido(self) -> None:
        with self.assertRaises(ValidationError):
            derivar(BASE, "r", "r", "A", usuario(2027, decision()), usuario(2031, decision(inicio=2031)))


class Huella(unittest.TestCase):
    def rama(self, d=None, id="r", nombre="R", gobierno="G"):
        return derivar(BASE, id, nombre, "A", usuario(2027, d or decision(), nombre=gobierno))

    def test_no_cambia_con_rotulos(self) -> None:
        same = (self.rama(id="otra"), self.rama(nombre="Otro"), self.rama(gobierno="Z"),
                self.rama(decision(id="zz")), self.rama(decision(fin=2046)))
        self.assertEqual({r.huella for r in same}, {self.rama().huella})

    def test_cambia_con_el_contenido(self) -> None:
        other = [self.rama(d).huella for d in (decision(valor=2.0), decision(inicio=2029),
                                               decision(financiacion="F1"), decision(fin=2030))]
        other += [BASE.huella, neutral("b", "b", "cohortes_salarios_v2").huella,
                  neutral("c", "c", parametros="motor_parametros_v3").huella]
        self.assertEqual(len({self.rama().huella, *other}), len(other) + 1)

    def test_fichero_editado_a_mano(self) -> None:
        data = rama_a_dict(self.rama())
        data["economias"]["A"][0]["decisiones"][0]["valor_pp"] = 2.0
        with self.assertRaises(ValidationError):
            rama_desde_dict(data)


class Herencia(unittest.TestCase):
    def test_derivar_no_altera_el_origen_y_guarda_el_padre(self) -> None:
        before = rama_a_dict(BASE)
        child = derivar(BASE, "hija", "Hija", "A", usuario(2027, decision()))
        self.assertEqual(rama_a_dict(BASE), before)
        self.assertEqual(dict(child.padre), {"id": "base", "huella": BASE.huella})

    def test_derivar_rechaza_dos_gobiernos_del_mismo_mandato(self) -> None:
        uno, dos = Gobierno(2027, "usuario"), Gobierno(2027, "usuario", "Otro")
        with self.assertRaisesRegex(ValidationError, "repetidas"):
            derivar(neutral("base", "Base"), "doble", "Doble", "A", uno, dos)

    def test_vencimiento_vuelve_al_acumulado(self) -> None:
        rama = derivar(BASE, "r", "r", "A",
                       usuario(2027, decision(), decision("d2", valor=0.5, inicio=2029, fin=2030)))
        self.assertEqual([nivel(rama, "irpf", y) for y in (2027, 2028, 2029, 2030, 2031)],
                         [0.0, 1.0, 1.5, 1.5, 1.0])

    def test_silencio_conserva_y_revocacion_quita(self) -> None:
        rama = derivar(BASE, "r", "r", "A", usuario(2027, decision(financiacion="F1")))
        self.assertEqual(nivel(rama, "irpf", 2040), 1.0)
        self.assertEqual(nivel(rama, "g", 2040), 1.0)
        revoked = derivar(rama, "s", "s", "A", usuario(2035, revocaciones=(Revocacion("d1", 2036),)))
        for instrument in ("irpf", "g"):
            self.assertEqual(nivel(revoked, instrument, 2035), 1.0)
            self.assertEqual(nivel(revoked, instrument, 2036), 0.0)

    def test_el_orden_de_los_gobiernos_no_importa(self) -> None:
        a, b = 0.1, 0.7
        one = derivar(BASE, "r", "r", "A", usuario(2027, decision("x", valor=a, inicio=2027)),
                      usuario(2031, decision("y", valor=b, inicio=2031)))
        two = derivar(BASE, "s", "s", "A", usuario(2027, decision("y", valor=b, inicio=2027)),
                      usuario(2031, decision("x", valor=a, inicio=2031)))
        self.assertEqual(nivel(one, "irpf", 2031), nivel(two, "irpf", 2031))

    def test_compensacion(self) -> None:
        rho = 0.9
        cases = {("iva", "F1"): ("g", 1.8), ("iva", "F2"): ("irpf", -2.0),
                 ("g", "F2"): ("irpf", 2.0 / rho), ("ig", "F1"): ("g", -2.0),
                 ("ig", "F2"): ("irpf", 2.0 / rho), ("irpf", "F1"): ("g", 1.8), ("is", "F0"): None}
        for (instrument, mode), expected in cases.items():
            got = compensacion(decision(instrumento=instrument, valor=2.0, financiacion=mode), rho)
            with self.subTest(instrument=instrument, mode=mode):
                if expected is None:
                    self.assertIsNone(got)
                else:
                    self.assertEqual(got[0], expected[0])
                    self.assertAlmostEqual(got[1], expected[1], places=12)


if __name__ == "__main__":
    unittest.main()
