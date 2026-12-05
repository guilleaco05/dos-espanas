"""Pruebas del bloque de sector exterior: originales, normalizacion y diagnostico."""

from __future__ import annotations

import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import exterior_normaliza as ext  # noqa: E402


class OriginalAndOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.originals = ext.load_originals()
        cls.rows = ext.build_rows()
        cls.values = ext.series_values(cls.rows)

    def test_originals_match_their_hashes_and_have_traceability(self) -> None:
        self.assertEqual(len(self.originals), 9)
        for meta, data in self.originals.values():
            self.assertEqual(meta["tamano_bytes"], len(data))
            self.assertTrue(meta["url_peticion"].startswith("https://"))
            self.assertEqual(meta["http_status"], 200)
            self.assertTrue(meta["fecha_descarga_utc"].endswith("Z"))

    def test_tampered_original_is_rejected(self) -> None:
        real = Path.read_bytes

        def altered(path: Path) -> bytes:
            data = real(path)
            return data + b" " if path.name.startswith("ecb_EXR") else data

        with mock.patch.object(Path, "read_bytes", altered):
            with self.assertRaisesRegex(ext.ExternalDataError, "alterado"):
                ext.load_originals()

    def test_committed_outputs_are_reproducible(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            ext.write_outputs(Path(folder))
            for name in ("series_long.csv", "catalog.json", "diagnostico.json"):
                self.assertEqual((Path(folder) / name).read_bytes().replace(b"\r\n", b"\n"),
                                 (ext.OUT / name).read_bytes().replace(b"\r\n", b"\n"), name)

    def test_ecb_values_are_copied_verbatim_and_nothing_is_added(self) -> None:
        source = csv.DictReader(io.StringIO(self.originals["ecb_exr_hci_es"][1].decode("utf-8-sig")))
        expected = {(f"ecb.{r['KEY']}", r["TIME_PERIOD"]): r["OBS_VALUE"]
                    for r in source if r["EXR_SUFFIX"] == "A" and r["OBS_VALUE"]}
        found = {(r["series_id"], r["periodo"]): r["valor"]
                 for r in self.rows if r["organismo"] == "BCE"}
        self.assertEqual(found, expected)
        self.assertFalse([k for k in found if k[0].endswith(".T")])

    def test_oecd_values_are_copied_verbatim(self) -> None:
        text = self.originals["oecd_eo119_demanda_exterior"][1].decode("utf-8-sig")
        expected = {(f"oecd.{r['MEASURE']}", r["TIME_PERIOD"]): r["OBS_VALUE"]
                    for r in csv.DictReader(io.StringIO(text))}
        found = {(r["series_id"], r["periodo"]): r["valor"]
                 for r in self.rows if r["organismo"] == "OCDE"}
        self.assertEqual(found, expected)

    def test_estat_cube_positions(self) -> None:
        cube = json.loads(self.originals["eurostat_ert_eff_ic_a"][1])
        found = [r for r in self.rows if r["organismo"].startswith("Eurostat")]
        self.assertEqual(len(found), len(cube["value"]))
        sizes = dict(zip(cube["id"], cube["size"]))
        index = {d: cube["dimension"][d]["category"]["index"] for d in cube["id"]}
        position = ((index["exch_rt"]["REER_IC42_CPI"] * sizes["unit"] + index["unit"]["I15"])
                    * sizes["geo"] * sizes["time"] + index["time"]["2019"])
        self.assertEqual(self.values["estat.ert_eff_ic_a.REER_IC42_CPI.I15"][2019],
                         cube["value"][str(position)])

    def test_every_row_is_traceable_and_in_range(self) -> None:
        for row in self.rows:
            for field in ("organismo", "codigo_oficial", "unidad", "estado", "naturaleza", "url",
                          "fichero_original", "sha256_original", "verificacion_fecha"):
                self.assertTrue(row[field], (row["series_id"], field))
            self.assertIn(int(row["periodo"]), ext.YEARS)

    def test_unverified_release_date_stays_empty(self) -> None:
        for row in self.rows:
            if row["organismo"] == "BCE":
                self.assertEqual(row["fecha_publicacion"], "")
                self.assertTrue(row["verificacion_fecha"].startswith("no verificada"))

    def test_provisional_flags_survive(self) -> None:
        flagged = {int(r["periodo"]) for r in self.rows
                   if r["series_id"] == "ecb.EXR.A.H03.ESP.NRD0.A" and r["estado"] == "provisional"}
        self.assertIn(2025, flagged)
        self.assertNotIn(2000, flagged)

    def test_projection_years_are_rejected(self) -> None:
        with mock.patch.object(ext, "last_historical",
                               return_value={"XMKT": 2024, "XPERF": 2024, "XGSVD": 2024}):
            with self.assertRaisesRegex(ext.ExternalDataError, "proyeccion"):
                ext.oecd_rows(self.originals)

    def test_oecd_identity(self) -> None:
        for year in ext.YEARS:
            ratio = self.values["oecd.XGSVD"][year] / self.values["oecd.XMKT"][year]
            self.assertAlmostEqual(ratio / self.values["oecd.XPERF"][year], 1.0, delta=1e-4)

    def test_comparison_is_base_independent_and_detects_sign_changes(self) -> None:
        first = {2000: 100.0, 2001: 110.0, 2002: 99.0}
        same = {y: v * 3 for y, v in first.items()}
        result = ext.compare(first, same)
        self.assertEqual(result["diferencia_media_absoluta_pp"], 0.0)
        self.assertEqual(result["correlacion"], 1.0)
        other = ext.compare(first, {2000: 100.0, 2001: 90.0, 2002: 85.5})
        self.assertEqual(other["anos_con_signo_distinto"], [2001])
        self.assertEqual(other["diferencia_maxima_pp"], 20.0)

    def test_engine_reaches_external_data_only_through_one_module(self) -> None:
        """Ningun escenario usa los datos; en el motor solo motor/exterior.py conoce su ruta."""
        for folder in ("motor", "nucleo_contable", "escenarios"):
            for path in (ROOT / folder).rglob("*"):
                if path.suffix in (".py", ".json"):
                    text = path.read_text(encoding="utf-8")
                    self.assertNotIn("raw/exterior", text, path)
                    if path.name != "exterior.py":
                        self.assertNotIn('"exterior_model_v1"', text, path)


if __name__ == "__main__":
    unittest.main()
