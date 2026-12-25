"""El metodo E5 registrado coincide con su huella."""

from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Registro(unittest.TestCase):
    def test_el_metodo_coincide_con_su_huella(self) -> None:
        registro = json.loads((ROOT / "politicas" / "metodo_e5_registro.json").read_text(encoding="utf-8"))
        texto = (ROOT / registro["metodo"]["fichero"]).read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(hashlib.sha256(texto).hexdigest(), registro["metodo"]["sha256_lf"])
        self.assertTrue((ROOT / registro["revision"]["informe"]).is_file())
        for fichero, huella in {**registro["codigo"], **registro["datos"]}.items():
            contenido = (ROOT / fichero).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(hashlib.sha256(contenido).hexdigest(), huella, fichero)


if __name__ == "__main__":
    unittest.main()
