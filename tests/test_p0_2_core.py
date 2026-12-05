"""Tests de las transformaciones del nucleo P0.2.

Uso:  python -m unittest discover -s tests -v
"""

from __future__ import annotations

import csv
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


build = load("p0_2_core_build_v2")
download = load("p0_2_ext_descarga")

# Cubo 2 conceptos x 3 anios; falta (B, 2001).
CUBE = {
    "id": ["na_item", "time"],
    "size": [2, 3],
    "dimension": {
        "na_item": {"category": {"index": {"A": 0, "B": 1}}},
        "time": {"category": {"index": {"2000": 0, "2001": 1, "2002": 2}}},
    },
    "value": {"0": 1.0, "1": 2.0, "2": 3.0, "3": 10.0, "5": 30.0},
    "status": {"2": "p"},
}


class TransformTests(unittest.TestCase):
    def test_series_and_flags(self) -> None:
        values, flags = build.jsonstat_series(CUBE, na_item="A")
        self.assertEqual(values, {2000: 1.0, 2001: 2.0, 2002: 3.0})
        self.assertEqual(flags, {2002: "p"})

    def test_missing_value_stays_missing(self) -> None:
        values, _ = build.jsonstat_series(CUBE, na_item="B")
        self.assertNotIn(2001, values)

    def test_ambiguous_or_unknown_selector_fails(self) -> None:
        with self.assertRaises(ValueError):
            build.jsonstat_series(CUBE)
        with self.assertRaises(ValueError):
            build.jsonstat_series(CUBE, na_item="A", unit="X")

    def test_combine_uses_only_common_years(self) -> None:
        self.assertEqual(build.combine(lambda a, b: a + b, {1: 1.0, 2: 2.0}, {2: 5.0, 3: 1.0}), {2: 7.0})

    def test_growth_and_ratio(self) -> None:
        self.assertAlmostEqual(build.growth_pct({2000: 100.0, 2001: 103.0, 2003: 110.0})[2001], 3.0)
        self.assertNotIn(2003, build.growth_pct({2000: 100.0, 2001: 103.0, 2003: 110.0}))
        self.assertEqual(build.ratio_pct({1: 5.0, 2: 5.0}, {1: 50.0, 2: 0.0}), {1: 10.0})

    def test_empty_category_is_detected(self) -> None:
        cube = {**CUBE, "value": {"0": 1.0}}
        self.assertEqual(download.values_by_category(cube, "na_item"), {"A": 1, "B": 0})


class PanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with (build.OUT / "core_annual_wide.csv").open(encoding="utf-8") as fh:
            cls.rows = {int(r["year"]): r for r in csv.DictReader(fh)}

    def value(self, year: int, name: str) -> float:
        return float(self.rows[year][name])

    def test_raw_hashes(self) -> None:
        self.assertEqual(build.verify_raw_hashes(), [])

    def test_debt_identity(self) -> None:
        for year in range(1996, 2026):
            rebuilt = (self.value(year - 1, "gov_debt_meur") - self.value(year, "gov_net_lending_meur")
                       + self.value(year, "debt_stock_flow_adjustment_meur"))
            self.assertAlmostEqual(rebuilt, self.value(year, "gov_debt_meur"), delta=0.5)

    def test_primary_balance_identity(self) -> None:
        for year in range(1995, 2026):
            self.assertAlmostEqual(
                self.value(year, "gov_primary_balance_meur") - self.value(year, "gov_interest_meur"),
                self.value(year, "gov_net_lending_meur"), delta=0.5)

    def test_unpublished_values_are_blank(self) -> None:
        self.assertEqual(self.rows[2025]["cofog_old_age_meur"], "")
        self.assertEqual(self.rows[2000]["unemployment_rate_pct"], "")


if __name__ == "__main__":
    unittest.main()
