"""Pruebas del registro de fechas de publicacion."""

from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("trazabilidad_fechas", ROOT / "scripts" / "trazabilidad_fechas.py")
dates = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = dates
spec.loader.exec_module(dates)


class Registry(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.built = dates.build()

    def test_saved_registry_is_up_to_date(self) -> None:
        self.assertEqual(json.loads(dates.OUT.read_text(encoding="utf-8")), self.built)

    def test_covers_every_original_and_observed_panel_series(self) -> None:
        self.assertEqual(self.built["resumen"]["ficheros_originales"], 32)
        self.assertEqual(len(self.built["core_v2"]), 58)

    def test_no_publication_date_without_exact_official_evidence(self) -> None:
        for link in self.built["observaciones_con_comunicado"]:
            if link["estado"] == dates.VERIFIED:
                self.assertEqual(link["fecha_publicacion"],
                                 dates.EVIDENCE[link["comunicado"]]["fecha_publicacion"])
            else:
                self.assertIsNone(link["fecha_publicacion"], link["serie"])
        for candidate in self.built["candidatas_no_verificadas"]:
            self.assertIsNone(candidate["fecha_publicacion"])

    def test_panel_observations_remain_unknown(self) -> None:
        for name, entry in self.built["core_v2"].items():
            self.assertIsNone(entry["fecha_publicacion_por_observacion"], name)
            self.assertEqual(entry["estado_fecha_publicacion"], "desconocida")

    def test_dataset_dissemination_comes_from_the_original(self) -> None:
        for source in self.built["originales"]:
            if "/eurostat/" in source["fichero"]:
                cube = dates.read_json(ROOT / source["fichero"])
                self.assertEqual(source["difusion_conjunto"], dates.eurostat_dissemination(cube))
                self.assertIsNotNone(source["difusion_conjunto"])
            else:
                self.assertIsNone(source["difusion_conjunto"])

    def test_missing_or_ambiguous_stamp_is_unknown(self) -> None:
        stamp = {"type": "DISSEMINATION_TIMESTAMP_DATA", "date": "x"}
        self.assertIsNone(dates.eurostat_dissemination({}))
        self.assertIsNone(dates.eurostat_dissemination({"extension": {"annotation": [stamp, stamp]}}))

    def test_ine_period_lookup(self) -> None:
        series = {"Data": [{"Fecha": 1790805600000, "Anyo": 2026, "Valor": 7}]}  # 2026-10-01 00:00 +02:00
        self.assertEqual(dates.ine_value(series, "2026-10-01"), 7.0)
        with self.assertRaises(ValueError):
            dates.ine_value(series, "2026-07-01")


if __name__ == "__main__":
    unittest.main()
