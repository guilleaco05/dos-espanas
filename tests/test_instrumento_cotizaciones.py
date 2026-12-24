"""El diseno del instrumento de cotizaciones es el que se sello."""

from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Sellado(unittest.TestCase):
    def test_el_diseno_y_la_revision_no_han_cambiado(self) -> None:
        registro = json.loads((ROOT / "politicas/instrumento_cotizaciones_registro.json").read_text(encoding="utf-8"))
        for clave, campo in (("diseno", "fichero"), ("revision", "informe")):
            item = registro[clave]
            contenido = (ROOT / item[campo]).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(hashlib.sha256(contenido).hexdigest(), item["sha256_lf"], item[campo])


if __name__ == "__main__":
    unittest.main()
