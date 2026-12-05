"""Fase 2.3: elasticidades de corto y largo plazo del comercio.

Demuestran coherencia de la ecuacion de ajuste, no que las elasticidades sean
correctas. Estabilidad, magnitud y convergencia estan en test_comportamiento.py.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import sys
import tempfile
import unittest
import zipfile
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import comercio_compara as compare  # noqa: E402
from motor import demand, load_initial_state, load_parameters, simulate  # noqa: E402
from motor.checks import identity_results  # noqa: E402
from motor.inputs import PolicyInputs, Shock  # noqa: E402
from motor.sensitivity import with_constants  # noqa: E402
from nucleo_contable import schema  # noqa: E402

NEW = ("eps_xd_lr", "eta_x_lr", "eps_md_lr", "eta_m_lr", "lambda_x", "lambda_m")
SHORT = ("eps_xd", "eta_x", "eps_md", "eta_m")
V1, V2, V3 = (compare.parameters(n) for n in ("v1", "v2", "v3"))
INITIAL = load_initial_state()
EXO = compare.technical()
NO_PRICES = {"eta_x": 0.0, "eta_m": 0.0, "eta_x_lr": 0.0, "eta_m_lr": 0.0}


def run(parameters=V3, exogenous=EXO, **kwargs):
    return simulate(INITIAL, parameters, exogenous, PolicyInputs(), **kwargs)


def load_edited(edit) -> object:
    data = json.loads((ROOT / "parametros" / "motor_parametros_v3.json").read_text(encoding="utf-8"))
    edit(data)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "p.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return load_parameters(path)


class Configuration(unittest.TestCase):
    def test_short_run_values_come_from_v2(self) -> None:
        for name in SHORT:
            self.assertEqual(V3[name], V2[name], name)
        for name in V2.specs:
            if name not in NEW:
                self.assertEqual(V3[name], V2[name], name)

    def test_estimates_are_labelled_provisional_and_not_causal(self) -> None:
        for name in ("eps_xd", "eta_x", "eps_md"):
            basis = V3.specs[name].parameter.basis
            self.assertIn("PROVISIONAL", basis)
            self.assertIn("no causal", basis)
            self.assertEqual(V3.specs[name].parameter.kind, schema.ParameterKind.ESTIMATED)

    def test_long_run_values_are_hypotheses(self) -> None:
        self.assertEqual((V3["eps_xd_lr"], V3["eps_md_lr"]), (1.0, 1.0))
        self.assertEqual((V3["eta_x_lr"], V3["eta_m_lr"]), (V1["eta_x"], V1["eta_m"]))
        self.assertEqual((V3["lambda_x"], V3["lambda_m"]), (0.3, 0.3))
        for name in NEW:
            self.assertEqual(V3.specs[name].parameter.kind, schema.ParameterKind.HYPOTHESIS, name)

    def test_previous_sets_load_with_adjustment_disabled(self) -> None:
        for old in (V1, V2):
            self.assertEqual((old["lambda_x"], old["lambda_m"]), (0.0, 0.0))
            self.assertIn("ajuste desactivado", old.specs["lambda_x"].parameter.basis)

    def test_missing_new_parameters_are_not_filled_silently(self) -> None:
        with self.assertRaisesRegex(schema.MissingValueError, "lambda_m"):
            load_edited(lambda d: d["parameters"].pop("lambda_m"))
        with self.assertRaises(schema.MissingValueError):
            load_edited(lambda d: [d["parameters"].pop(n) for n in NEW])

        def partial_old_id(data) -> None:
            data["id"] = "motor_parametros_v2"
            data["parameters"].pop("lambda_m")

        with self.assertRaises(schema.MissingValueError):
            load_edited(partial_old_id)

    def test_speed_limits(self) -> None:
        for bad in (-0.1, 1.1):
            with self.assertRaises(schema.ValidationError):
                V3.with_values(lambda_x=bad)


class Equivalences(unittest.TestCase):
    def assert_same_path(self, first, second) -> None:
        for name in ("gdp_real_meur_2025", "exports_real_meur_2025", "imports_real_meur_2025", "debt_gdp_pct"):
            for a, b in zip(first.series(name), second.series(name)):
                self.assertAlmostEqual(a / b, 1.0, places=9, msg=name)

    def test_zero_speed_reproduces_the_single_elasticity_equation(self) -> None:
        self.assert_same_path(run(V3.with_values(lambda_x=0.0, lambda_m=0.0)), run(V2))

    def test_engine_050_is_preserved_for_the_stored_results(self) -> None:
        """La correccion salarial cambia las cifras: los resultados anteriores se reproducen con esta copia."""
        stored = json.loads((ROOT / "resultados" / "tecnico_constante_v3" / "manifest.json")
                            .read_text(encoding="utf-8"))["codigo_sha256_lf"]
        with zipfile.ZipFile(ROOT / "resultados" / "codigo_motor_0.5.0.zip") as archive:
            for name, digest in stored.items():
                content = archive.read(name).replace(b"\r\n", b"\n")
                self.assertEqual(hashlib.sha256(content).hexdigest(), digest, name)

    def test_equal_short_and_long_run_is_the_unit_reference_for_any_speed(self) -> None:
        for speed in (0.1, 0.3, 1.0):
            same = V3.with_values(eps_xd=1.0, eps_md=1.0, eta_x=0.8, eta_m=0.5, lambda_x=speed, lambda_m=speed)
            self.assert_same_path(run(same), run(V1))


class Dynamics(unittest.TestCase):
    def test_trade_adjustment_arithmetic(self) -> None:
        self.assertAlmostEqual(demand.trade_adjustment(
            0.02, speed=0.25, demand_elasticity_excess=0.3, demand_change_log=0.1,
            price_elasticity_excess=-0.5, price_change_log=0.04), 0.75 * 0.02 + 0.03 - 0.02)

    def test_first_year_responds_with_short_run_elasticities(self) -> None:
        record = run().records[0]
        start = run().calibration
        price = record.state.trade_price_ratio
        self.assertAlmostEqual(
            math.log(record.volumes.exports / start.reference_exports),
            V3["eps_xd"] * math.log(1.006) - V3["eta_x"] * math.log(price), places=10)
        z = record.state.import_demand_weighted / start.reference_weighted_demand
        self.assertAlmostEqual(
            math.log(record.volumes.imports / start.reference_imports),
            V3["eps_md"] * math.log(z) + V3["eta_m"] * math.log(price), places=10)

    def test_permanent_demand_step_moves_from_short_to_long_run(self) -> None:
        parameters = V3.with_values(**NO_PRICES)
        flat = with_constants(EXO, foreign_demand_growth_pct=0.0)
        step = flat.with_shocks({str(y): Shock(foreign_demand_log=0.10) for y in range(2026, 2047)})
        ratios = [math.log(a / b) / 0.10 for a, b in zip(
            run(parameters, step).series("exports_real_meur_2025"),
            run(parameters, flat).series("exports_real_meur_2025"))]
        self.assertAlmostEqual(ratios[0], V3["eps_xd"])
        self.assertTrue(all(b < a for a, b in zip(ratios, ratios[1:])))
        self.assertAlmostEqual(ratios[-1], 1.0, delta=0.001)

    def test_temporary_shock_leaves_no_permanent_deviation(self) -> None:
        parameters = V3.with_values(**NO_PRICES)  # con precios, la respuesta de q tambien mueve d
        base = run(parameters, with_constants(EXO, foreign_demand_growth_pct=0.0))
        shocked = run(parameters, with_constants(EXO, foreign_demand_growth_pct=0.0).with_shocks(
            {"2027": Shock(foreign_demand_log=0.05)}))

        def gap(year: str) -> float:
            return (shocked.record(year).state.exports_adjustment - base.record(year).state.exports_adjustment)

        self.assertGreater(gap("2027"), 0.0)
        self.assertLess(abs(gap("2046")), 1e-4)

    def test_constant_growth_gives_a_constant_deviation_not_a_drift(self) -> None:
        trajectory = run(V3.with_values(**NO_PRICES), with_constants(EXO, foreign_demand_growth_pct=3.0))
        expected = (V3["eps_xd"] - 1.0) * math.log(1.03) / V3["lambda_x"]
        self.assertAlmostEqual(trajectory.final.state.exports_adjustment, expected, delta=0.001 * expected)

    def test_adjustment_identities_detect_an_altered_state(self) -> None:
        trajectory = run()
        record, previous = trajectory.records[1], trajectory.records[0].state
        broken = replace(record, state=replace(record.state,
                                               exports_adjustment=record.state.exports_adjustment + 1e-3))
        failed = {c.name for c in identity_results(broken, previous, trajectory.calibration, V3) if not c.passed}
        self.assertIn("ajuste_exportaciones", failed)

    def test_gdp_identity_holds_with_adjustment(self) -> None:
        for record in run().records:
            v = record.volumes
            self.assertAlmostEqual(
                v.household_consumption + v.government_consumption + v.private_investment
                + v.government_investment + v.inventories + v.exports - v.imports, record.state.gdp, delta=1e-5)


class Reproducibility(unittest.TestCase):
    def test_stored_comparison_is_reproducible(self) -> None:
        for content, name in zip(compare.build(), ("trayectorias.csv", "diagnosticos_v1_v3.csv")):
            stored = (compare.OUTPUT / name).read_text(encoding="utf-8").replace("\r\n", "\n")
            self.assertEqual(list(csv.reader(io.StringIO(content))), list(csv.reader(io.StringIO(stored))), name)


if __name__ == "__main__":
    unittest.main()
