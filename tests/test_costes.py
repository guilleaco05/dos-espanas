"""Registro de la búsqueda de costes (bloque 18)."""

import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class BusquedaDeCostes(unittest.TestCase):
    def setUp(self) -> None:
        self.data = read("politicas/costes_v1/busquedas.json")

    def test_toda_medida_con_palanca_o_de_cotizaciones_tiene_busqueda(self) -> None:
        searched = {i for search in self.data["busquedas"] for i in search["medidas"]}
        known, lever = set(), set()
        for party in ("psoe", "pp"):
            for area, block in read(f"politicas/perfiles/{party}.json")["areas"].items():
                for measure in block["medidas"]:
                    known.add(measure["policy_id"])
                    motor = (measure["instrumento"] or {}).get("motor")
                    if motor in {"iva", "irpf", "is", "g", "ig"} or area == "cotizaciones":
                        lever.add(measure["policy_id"])
        self.assertLessEqual(searched, known)
        self.assertEqual(lever - searched, set())
        self.assertEqual(set(self.data["fichas_sin_busqueda"]), known - searched)

    def test_cada_cifra_tiene_original_y_ninguna_es_central(self) -> None:
        for figure in self.data["cifras"]:
            self.assertIn(figure["nivel_protocolo"], (None, "E3", "E4"), figure["id"])
            source = figure["fuente"]
            digest = hashlib.sha256((ROOT / source["fichero"]).read_bytes()).hexdigest()
            self.assertEqual(digest, source["sha256"], figure["id"])


if __name__ == "__main__":
    unittest.main()
