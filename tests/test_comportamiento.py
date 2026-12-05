"""Pruebas de comportamiento de la referencia (v1) y la variante experimental (v3).

Separan tres cosas que no deben mezclarse:
  - ESTABILIDAD: el efecto de un choque se va apagando (envolvente decreciente);
  - MAGNITUD: signo y orden de las respuestas. El tamanio NO es criterio de aprobado:
    no hay evidencia en el repositorio que fije que multiplicador es el correcto;
  - CONVERGENCIA: hacia donde va el modelo con las dos anclas de inflacion.

No hay umbrales heredados de v1. Las tolerancias que quedan son numericas. La
ventana de la envolvente (30 anios) se eligio mas larga que el ciclo y despues de
haber visto resultados anteriores: no es un criterio ciego. Superar estas pruebas no
dice que el modelo sea rapido, realista ni valido para prever. Los tamanios y la
velocidad de amortiguacion estan en resultados/motor_0.6.0/comercio/.
"""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import comercio_compara as compare  # noqa: E402
from motor import load_exogenous, load_initial_state, load_parameters, prices, simulate  # noqa: E402
from motor.inputs import DEFAULT_PARAMETERS, INSTRUMENTS, PolicyChange, PolicyInputs, Shock  # noqa: E402
from motor.outputs import manifest  # noqa: E402
from motor.prices import long_run_anchors  # noqa: E402
from motor.sensitivity import coherent_anchors, one_at_a_time, with_constants  # noqa: E402
from nucleo_contable import schema  # noqa: E402

CONFIGURATIONS = {"v1": compare.parameters("v1"), "v3": compare.parameters("v3")}
V1, V3 = CONFIGURATIONS["v1"], CONFIGURATIONS["v3"]
INITIAL = load_initial_state()
EXO = load_exogenous(ROOT / "escenarios" / "tecnico_constante_v1.json")
NUMERICAL = 1e-6


def decreasing(values) -> bool:
    return all(b < a for a, b in zip(values, values[1:]))


def run(parameters, exogenous=EXO, policy=PolicyInputs()):
    return simulate(INITIAL, parameters, exogenous, policy)


class Reference(unittest.TestCase):
    def test_v1_is_the_development_reference(self) -> None:
        self.assertEqual(DEFAULT_PARAMETERS.name, "motor_parametros_v1.json")
        self.assertEqual(load_parameters().set_id, "motor_parametros_v1")

    def test_unit_elasticities_are_declared_hypotheses_not_estimates(self) -> None:
        for name in ("eps_xd", "eps_md"):
            self.assertEqual(V1[name], 1.0)
        for name in ("eps_xd", "eta_x", "eps_md", "eta_m"):
            self.assertEqual(V1.specs[name].parameter.kind, schema.ParameterKind.HYPOTHESIS, name)
        for name in ("eps_xd_lr", "eps_md_lr"):
            self.assertEqual(V3.specs[name].parameter.kind, schema.ParameterKind.HYPOTHESIS, name)


class WageUnits(unittest.TestCase):
    def test_wage_growth_composes_the_log_trend_with_percent_rates(self) -> None:
        w = prices.wage_growth_pct(V1, previous_cpi_inflation_pct=2.0, previous_unemployment_pct=V1["u_n"])
        self.assertAlmostEqual(math.log1p(w / 100), math.log(1.02) + V1["g_A"], places=14)
        self.assertAlmostEqual(prices.unit_labour_cost_growth_pct(w, V1["g_A"]), 2.0, places=12)

    def test_gap_is_zero_when_real_wage_grows_with_efficiency(self) -> None:
        for inflation in (0.0, 2.0, 7.0):
            wage = 100 * ((1 + inflation / 100) * math.exp(0.006) - 1)
            self.assertAlmostEqual(prices.real_wage_gap_pp(wage, inflation, 0.006), 0.0, places=12)

    def test_engine_gap_matches_the_levels_every_year(self) -> None:
        for p in CONFIGURATIONS.values():
            trajectory = run(p)
            previous = trajectory.initial_state
            for record in trajectory.records:
                s = record.state
                levels = 100 * (math.log((s.wage_eur / s.pd) / (previous.wage_eur / previous.pd)) - p["g_A"])
                self.assertAlmostEqual(s.real_wage_gap_pp, levels, places=10)
                previous = s

    def test_initial_gap_uses_the_same_definition(self) -> None:
        start = run(V1).initial_state
        self.assertAlmostEqual(start.real_wage_gap_pp, prices.real_wage_gap_pp(
            INITIAL.wage_growth_pct, INITIAL.deflator_inflation_pct, V1["g_A"]), places=12)


class InflationAnchors(unittest.TestCase):
    def test_base_scenario_has_coherent_anchors(self) -> None:
        for name, p in CONFIGURATIONS.items():
            trajectory = run(p)
            declared = manifest(trajectory, EXO, PolicyInputs())["anclas_inflacion"]
            self.assertTrue(declared["coherent"] and declared["steady_state"], name)
            self.assertAlmostEqual(declared["output_gap_pct"], 0.0, delta=NUMERICAL)
            self.assertAlmostEqual(declared["real_wage_drift_pp"], 0.0, delta=NUMERICAL)

    def test_the_two_anchors_are_independent_inputs(self) -> None:
        """Cambiar el objetivo no toca el precio exterior, y al reves no cambia el parametro."""
        higher = run(V1.with_values(pi_obj=3.0))
        self.assertEqual([r.state.foreign_price for r in higher.records],
                         [r.state.foreign_price for r in run(V1).records])
        abroad = run(V1, with_constants(EXO, foreign_inflation_pct=3.0))
        self.assertEqual(abroad.parameters["pi_obj"], 2.0)

    def test_different_anchors_are_allowed_and_declared(self) -> None:
        for target, foreign in ((3.0, 2.0), (1.5, 2.0), (2.0, 3.0)):
            with self.subTest(target=target, foreign=foreign):
                exogenous = with_constants(EXO, foreign_inflation_pct=foreign)
                trajectory = run(V1.with_values(pi_obj=target), exogenous)
                declared = manifest(trajectory, exogenous, PolicyInputs())["anclas_inflacion"]
                self.assertFalse(declared["coherent"])
                self.assertFalse(declared["steady_state"])
                self.assertIn("NO HAY ESTADO ESTABLE", declared["note"])
                self.assertEqual(declared["output_gap_pct"] > 0, foreign > target)
                self.assertEqual(declared["real_wage_drift_pp"] > 0, target > foreign)

    def test_a_higher_domestic_target_costs_competitiveness(self) -> None:
        for name, p in CONFIGURATIONS.items():
            with self.subTest(configuration=name):
                base, higher = run(p), run(p.with_values(pi_obj=3.0))
                for variable in ("price_level_consumption", "relative_price_domestic_foreign"):
                    self.assertGreater(higher.final.values[variable], base.final.values[variable])
                self.assertLess(higher.final.values["exports_real_meur_2025"],
                                base.final.values["exports_real_meur_2025"])
                self.assertGreater(higher.series("inflation_cpi_pct")[1], base.series("inflation_cpi_pct")[1])

    def test_higher_foreign_inflation_improves_competitiveness(self) -> None:
        for name, p in CONFIGURATIONS.items():
            with self.subTest(configuration=name):
                base, abroad = run(p), run(p, with_constants(EXO, foreign_inflation_pct=3.0))
                self.assertLess(abroad.final.values["relative_price_domestic_foreign"],
                                base.final.values["relative_price_domestic_foreign"])
                self.assertGreater(abroad.final.values["exports_real_meur_2025"],
                                   base.final.values["exports_real_meur_2025"])

    def test_no_anchor_without_price_response_in_trade(self) -> None:
        silent = V1.with_values(eta_x=0.0, eta_m=0.0, eta_x_lr=0.0, eta_m_lr=0.0)
        self.assertIsNone(long_run_anchors(silent, 3.0).inflation_pct)

    def test_sensitivity_labels_and_separates_anchor_cases(self) -> None:
        mixed = one_at_a_time(INITIAL, V1, EXO, PolicyInputs(), ("pi_obj",))
        self.assertTrue(all("anclas pueden diferir" in r.detail for r in mixed))
        together = coherent_anchors(INITIAL, V1, EXO, PolicyInputs())
        self.assertTrue(all("foreign_inflation_pct" in r.detail for r in together))
        low, high = (r.outcomes["inflation_cpi_pct"] for r in together)
        self.assertLess(low, high)


class Stability(unittest.TestCase):
    """(con choque) - (sin choque), 150 anios, anclas coherentes y sin prima de deuda.

    Necesaria, no suficiente: v2 la supera aunque su senda SIN choque no se asienta.
    Eso lo detecta Convergence.test_trade_ratios_settle.
    """

    VARIABLES = ("output_gap_pct", "inflation_cpi_pct", "unemployment_pct")

    def assert_fades(self, other, quiet, label) -> None:
        for variable in self.VARIABLES:
            found = compare.envelope(compare.deviation(other, quiet, variable))
            self.assertTrue(decreasing(found), (label, variable, found))

    def test_shocks_fade_for_central_values_and_price_extremes(self) -> None:
        for name, p in CONFIGURATIONS.items():
            variants = {"central": p, **{k: compare.price_extreme(p, *v)
                                         for k, v in compare.PRICE_EXTREMES.items()}}
            for variant, q in variants.items():
                for shock_name, shock in compare.SHOCKS.items():
                    with self.subTest(configuration=name, variant=variant, shock=shock_name):
                        self.assert_fades(*compare.shock_response(q, shock), shock_name)

    def test_permanent_policy_effect_on_the_gap_fades(self) -> None:
        for name, p in CONFIGURATIONS.items():
            for instrument in INSTRUMENTS:
                with self.subTest(configuration=name, instrument=instrument):
                    other, quiet = compare.policy_response(p, instrument)
                    effect = compare.deviation(other, quiet, "output_gap_pct")
                    found = compare.envelope(effect, start=2)  # desde el cambio, en t3
                    self.assertTrue(decreasing(found), found)


class ShockMagnitude(unittest.TestCase):
    """Signos y orden. Los tamanios se informan en la comparacion, sin umbral."""

    def impact(self, p, size: float) -> float:
        shocked = run(p, EXO.with_shocks({"2030": Shock(demand_pp=size)}))
        return shocked.record("2030").values["output_gap_pct"] - run(p).record("2030").values["output_gap_pct"]

    def test_demand_shock_has_its_sign_and_grows_with_its_size(self) -> None:
        for name, p in CONFIGURATIONS.items():
            with self.subTest(configuration=name):
                small, large, positive = (self.impact(p, s) for s in (-1.0, -3.0, 1.0))
                self.assertLess(large, small)
                self.assertLess(small, 0.0)
                self.assertGreater(positive, 0.0)

    def test_policy_impact_signs(self) -> None:
        signs = {"iva": -1, "irpf": -1, "is": -1, "g": 1, "ig": 1}
        for name, p in CONFIGURATIONS.items():
            base = run(p)
            for instrument, sign in signs.items():
                with self.subTest(configuration=name, instrument=instrument):
                    other = run(p, policy=PolicyInputs().with_change(PolicyChange(instrument, "2027", 1.0)))
                    effect = (other.record("2027").values["output_gap_pct"]
                              - base.record("2027").values["output_gap_pct"])
                    self.assertGreater(sign * effect, 0.0)

    def test_short_run_elasticities_change_the_impact_in_the_expected_direction(self) -> None:
        """v3 importa mas ante la demanda a corto plazo: el mismo choque mueve menos el PIB."""
        self.assertLess(abs(self.impact(V3, -3.0)), abs(self.impact(V1, -3.0)))


class Convergence(unittest.TestCase):
    YEARS = 300

    def assert_steady_state(self, p, trajectory) -> None:
        values = trajectory.final.values
        self.assertAlmostEqual(values["output_gap_pct"], 0.0, delta=NUMERICAL)
        self.assertAlmostEqual(values["inflation_cpi_pct"], p["pi_obj"], delta=NUMERICAL)
        self.assertAlmostEqual(values["unemployment_pct"], p["u_n"], delta=NUMERICAL)
        self.assertAlmostEqual(trajectory.final.state.real_wage_gap_pp, 0.0, delta=NUMERICAL)

    def test_coherent_anchors_reach_the_steady_state(self) -> None:
        shock = {"t3": compare.SHOCKS["demanda_menos5_inflacion_mas2"]}
        for name, p in CONFIGURATIONS.items():
            for target in (1.5, 2.0):
                with self.subTest(configuration=name, target=target):
                    q = p.with_values(pi_obj=target)
                    self.assert_steady_state(q, compare.stress(q, self.YEARS, shocks=shock))

    def test_structural_unemployment_is_reached(self) -> None:
        for u_n in (8.0, 14.0):
            q = V1.with_values(u_n=u_n)
            self.assert_steady_state(q, compare.stress(q, self.YEARS))

    @staticmethod
    def ratio_moves(p, variable: str) -> list[float]:
        """Recorrido del ratio en cada tramo de 60 anios, sin choques."""
        path = compare.stress(p, 240).series(variable)
        return [max(path[i:i + 60]) - min(path[i:i + 60]) for i in range(0, 240, 60)]

    def test_trade_ratios_settle(self) -> None:
        for name, p in CONFIGURATIONS.items():
            for variable in ("exports_gdp_pct", "imports_gdp_pct"):
                moves = self.ratio_moves(p, variable)
                self.assertTrue(decreasing(moves), (name, variable, moves))

    def test_trade_ratio_criterion_rejects_the_single_elasticity_set(self) -> None:
        """Contraste: v2 se conserva para comparar y este criterio la distingue."""
        moves = self.ratio_moves(compare.parameters("v2"), "imports_gdp_pct")
        self.assertFalse(decreasing(moves), moves)

    def test_different_anchors_pull_inflation_abroad_without_a_steady_state(self) -> None:
        for name, p in CONFIGURATIONS.items():
            with self.subTest(configuration=name):
                q = p.with_values(pi_obj=1.5)
                trajectory = compare.stress(q, self.YEARS, foreign_inflation=2.0)
                values = trajectory.final.values
                # La inflacion queda mucho mas cerca de la exterior que del objetivo...
                self.assertLess(abs(values["inflation_cpi_pct"] - 2.0), abs(values["inflation_cpi_pct"] - 1.5))
                self.assertGreater(values["output_gap_pct"], 0.0)
                self.assertGreater(abs(trajectory.final.state.real_wage_gap_pp), NUMERICAL)
                # ...pero el reparto de la renta sigue moviendose: no hay estado estable.
                share = [r.state.compensation / (r.state.pd * r.state.gdp) for r in trajectory.records]
                self.assertLess(share[-1], share[199])
                self.assertLess(share[199], share[99])


if __name__ == "__main__":
    unittest.main()
