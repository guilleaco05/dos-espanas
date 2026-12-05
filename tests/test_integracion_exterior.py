"""Fase 2.2: integracion del bloque exterior en el motor.

Demuestran coherencia del codigo y de las transformaciones, no validan la economia.
"""

from __future__ import annotations

import json
import math
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import exterior_estima as estima  # noqa: E402
import exterior_transforma as transforma  # noqa: E402
from motor import load_exogenous, load_initial_state, load_parameters, simulate  # noqa: E402
from motor.backtest import (  # noqa: E402
    History,
    coefficient_set,
    exterior_conditioning,
    exterior_variants,
    run_exterior_backtest,
)
from motor.checks import identity_results  # noqa: E402
from motor.engine import Conditioning  # noqa: E402
from motor.exterior import ALTERNATIVE, PRINCIPAL, load_external  # noqa: E402
from motor.inputs import (  # noqa: E402
    ExogenousInputs,
    ExogenousSeries,
    Mode,
    PolicyInputs,
    SeriesType,
    Shock,
)
from motor.sensitivity import with_constants  # noqa: E402
from nucleo_contable import schema  # noqa: E402
from nucleo_contable.init_state import load_panel  # noqa: E402

P = load_parameters()
OLD = load_parameters(ROOT / "parametros" / "motor_parametros_v1.json")
SINGLE = load_parameters(ROOT / "parametros" / "motor_parametros_v2.json")
SPLIT = load_parameters(ROOT / "parametros" / "motor_parametros_v3.json")
LONG_RUN = ("eps_xd_lr", "eta_x_lr", "eps_md_lr", "eta_m_lr", "lambda_x", "lambda_m")
EXT = load_external(ROOT)
INITIAL = load_initial_state()
EXO = load_exogenous(ROOT / "escenarios" / "tecnico_constante_v1.json")
BASE = simulate(INITIAL, P, EXO, PolicyInputs())
ESTIMATES = json.loads(estima.OUTPUT.read_text(encoding="utf-8"))


def run(parameters=P, exogenous=EXO, initial=INITIAL, **kwargs):
    return simulate(initial, parameters, exogenous, PolicyInputs(), **kwargs)


class Transformations(unittest.TestCase):
    def test_dataset_is_reproducible_from_the_originals(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            transforma.write(Path(folder))
            for name in ("annual.csv", "manifest.json"):
                self.assertEqual((Path(folder) / name).read_bytes(),
                                 (transforma.OUT / name).read_bytes().replace(b"\r\n", b"\n"), name)

    def test_only_the_approved_series_enter_the_model(self) -> None:
        self.assertEqual(transforma.SERIES, {
            "xmkt": "oecd.XMKT", "reer_nrd0": "ecb.EXR.A.H03.ESP.NRD0.A", "reer_nrc0": "ecb.EXR.A.H03.ESP.NRC0.A"})
        self.assertEqual(set(EXT.levels), set(transforma.SERIES))
        for levels in EXT.levels.values():
            self.assertEqual(sorted(levels), list(range(2000, 2026)))

    def test_altered_dataset_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "data" / "processed" / "exterior_model_v1"
            transforma.write(target)
            path = target / "annual.csv"
            path.write_text(path.read_text(encoding="utf-8").replace("104.3319", "104.3320"), encoding="utf-8")
            with self.assertRaisesRegex(schema.ValidationError, "manifiesto"):
                load_external(Path(folder))

    def test_log_changes_and_percent_growth_are_not_confused(self) -> None:
        simple = EXT.demand_growth_pct(2025)
        self.assertAlmostEqual(math.log1p(simple / 100), EXT.log_change("xmkt", 2025))
        self.assertGreater(simple, 100 * EXT.log_change("xmkt", 2025))

    def test_rebasing_is_a_ratio_and_keeps_growth(self) -> None:
        a = [EXT.relative_price(PRINCIPAL, y, base_year=2025) for y in (2024, 2025)]
        b = [EXT.relative_price(PRINCIPAL, y, base_year=2013) for y in (2024, 2025)]
        self.assertEqual(a[1], 1.0)
        self.assertAlmostEqual(a[1] / a[0], b[1] / b[0])
        self.assertAlmostEqual(a[0], 102.4863 / 104.3319)

    def test_missing_year_is_not_filled(self) -> None:
        with self.assertRaises(schema.MissingValueError):
            EXT.relative_price(PRINCIPAL, 2026, base_year=2025)
        with self.assertRaises(schema.MissingValueError):
            EXT.demand_growth_pct(2000)

    def test_unknown_measure_is_rejected(self) -> None:
        with self.assertRaises(schema.ValidationError):
            load_initial_state(competitiveness="NRU1")


class LagAndSigns(unittest.TestCase):
    def test_first_year_reacts_to_the_last_observed_change(self) -> None:
        """X2026 = X2025 * F2026^eps * (REER2025/REER2024)^-eta."""
        record = BASE.records[0]
        ratio = EXT.level("reer_nrd0", 2025) / EXT.level("reer_nrd0", 2024)
        expected = (BASE.calibration.reference_exports * 1.006 ** P["eps_xd"] * ratio ** -P["eta_x"])
        self.assertAlmostEqual(record.volumes.exports, expected, delta=1e-6)

    def test_second_year_uses_endogenous_price_over_the_same_base(self) -> None:
        first, second = BASE.records[0].state, BASE.records[1]
        q = (first.pd / first.foreign_price) * EXT.level("reer_nrd0", 2025) / EXT.level("reer_nrd0", 2024)
        long_run = BASE.calibration.reference_exports * 1.006 ** (2 * P["eps_xd_lr"]) * q ** -P["eta_x_lr"]
        expected = long_run * math.exp(second.state.exports_adjustment)
        self.assertAlmostEqual(second.volumes.exports, expected, delta=1e-6)

    def test_prior_appreciation_lowers_exports_and_raises_imports(self) -> None:
        flat = replace(INITIAL, previous_relative_price=1.0)
        no_change, observed = run(initial=flat).records[0], BASE.records[0]
        self.assertLess(INITIAL.previous_relative_price, 1.0)  # el REER subio en 2025
        self.assertLess(observed.volumes.exports, no_change.volumes.exports)
        parameters = P.with_values(eps_md=0.0)  # aisla el precio de la demanda
        self.assertGreater(run(parameters, years=1, bridge_years=0).records[0].volumes.imports,
                           run(parameters, initial=flat, years=1, bridge_years=0).records[0].volumes.imports)

    def test_exports_respond_to_demand_with_the_stated_elasticity(self) -> None:
        high = run(exogenous=with_constants(EXO, foreign_demand_growth_pct=1.6))
        ratio = high.records[0].volumes.exports / BASE.records[0].volumes.exports
        self.assertAlmostEqual(ratio, (1.016 / 1.006) ** P["eps_xd"])

    def test_exports_respond_to_foreign_prices_with_one_lag(self) -> None:
        cheaper_us = run(exogenous=with_constants(EXO, foreign_inflation_pct=3.0))
        self.assertAlmostEqual(cheaper_us.records[0].volumes.exports, BASE.records[0].volumes.exports, delta=1e-6)
        self.assertGreater(cheaper_us.records[1].volumes.exports, BASE.records[1].volumes.exports)
        self.assertLess(cheaper_us.records[1].volumes.imports / cheaper_us.records[1].state.gdp,
                        BASE.records[1].volumes.imports / BASE.records[1].state.gdp)

    def test_trade_identities_and_gdp_identity_hold_every_year(self) -> None:
        previous = BASE.initial_state
        for record in BASE.records:
            checks = {c.name: c for c in identity_results(record, previous, BASE.calibration, P)}
            for name in ("ecuacion_exportaciones", "ecuacion_importaciones", "pib_volumen_demanda",
                         "pib_nominal_demanda", "aportaciones_al_pib"):
                self.assertTrue(checks[name].passed, (record.period, name))
            v = record.volumes
            self.assertAlmostEqual(
                v.household_consumption + v.government_consumption + v.private_investment
                + v.government_investment + v.inventories + v.exports - v.imports, record.state.gdp, delta=1e-5)
            previous = record.state


class ObservedCompetitiveness(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.history = History(load_panel())
        cls.runs = run_exterior_backtest(P)

    def test_backtest_exports_follow_observed_demand_and_lagged_price(self) -> None:
        exogenous, conditioning = exterior_conditioning(self.history, 2013, 2019, PRINCIPAL, True)
        initial = load_initial_state(year=2013)
        trajectory = simulate(initial, P.with_values(sigma_d=0.0), exogenous, PolicyInputs(), years=6,
                              bridge_years=0, conditioning=conditioning)
        for record in trajectory.records:
            year = int(record.period)
            demand_index = EXT.level("xmkt", year) / EXT.level("xmkt", 2013)
            price = EXT.level("reer_nrd0", year - 1) / EXT.level("reer_nrd0", 2012)
            long_run = (trajectory.calibration.reference_exports
                        * demand_index ** P["eps_xd_lr"] * price ** -P["eta_x_lr"])
            self.assertAlmostEqual(
                record.volumes.exports / (long_run * math.exp(record.state.exports_adjustment)), 1.0, places=10)
        self.assertEqual(exogenous.series["foreign_demand_growth_pct"].series_type, SeriesType.OBSERVED)

    def test_observed_competitiveness_cannot_enter_a_forward_simulation(self) -> None:
        steps = 21
        injected = (Conditioning(relative_price=1.0),) + (Conditioning(),) * (steps - 1)
        with self.assertRaisesRegex(schema.OutOfScopeError, "endogena"):
            run(conditioning=injected)

    def test_forward_run_does_not_depend_on_older_history(self) -> None:
        """Hacia delante solo cuenta q2024/q2025: es una condicion inicial, no una senda."""
        for record in BASE.records:
            self.assertIsNone(record.exogenous.conditioning.relative_price)
        self.assertEqual(EXO.series["foreign_demand_growth_pct"].amount, 0.6)
        self.assertEqual(EXO.series["foreign_demand_growth_pct"].series_type, SeriesType.ASSUMPTION)
        self.assertEqual(EXO.series["foreign_inflation_pct"].series_type, SeriesType.ASSUMPTION)

    def test_all_variants_run_and_are_labelled(self) -> None:
        self.assertEqual(len(self.runs), 3 * len(exterior_variants()))
        self.assertEqual([r.error for r in self.runs if r.error], [])

    def test_alternative_measure_changes_trade_and_gdp(self) -> None:
        def values(variant: str, variable: str) -> list[float]:
            return [x.model for r in self.runs if r.variant == variant for x in r.points if x.variable == variable]

        for variable in ("crecimiento_exportaciones", "crecimiento_importaciones", "crecimiento_pib_real"):
            self.assertNotEqual(values("exterior_NRD0", variable), values("exterior_NRC0", variable))
        alternative = run(initial=load_initial_state(competitiveness=ALTERNATIVE))
        self.assertNotEqual(alternative.final.state.gdp, BASE.final.state.gdp)
        self.assertEqual(alternative.calibration.competitiveness_measure, ALTERNATIVE)


class Estimation(unittest.TestCase):
    def test_estimates_are_reproducible(self) -> None:
        self.assertEqual(estima.serialise(estima.estimate()),
                         estima.OUTPUT.read_text(encoding="utf-8").replace("\r\n", "\n"))

    def test_ols_recovers_known_coefficients_and_t_quantile(self) -> None:
        x = [[1.0, a, b] for a, b in zip(range(10), (3, 1, 4, 1, 5, 9, 2, 6, 5, 3))]
        y = [2.0 + 0.5 * a - 1.5 * b for _, a, b in x]
        for found, true in zip(estima.ols(y, x, list(range(10)))["beta"], (2.0, 0.5, -1.5)):
            self.assertAlmostEqual(found, true)
        self.assertAlmostEqual(estima.t_quantile(0.975, 21), 2.0796, places=3)
        self.assertAlmostEqual(estima.t_quantile(0.975, 10), 2.2281, places=3)

    def test_samples_differ_exactly_by_the_exceptional_years(self) -> None:
        for equations in ESTIMATES["regresiones"].values():
            for fits in equations.values():
                full = fits["completa_con_constante"]
                reduced = fits["sin_excepcionales_con_constante"]
                self.assertEqual((full["n"], reduced["n"]), (24, 20))
                self.assertEqual(reduced["excluidos"], [2009, 2020, 2021, 2022])
                self.assertNotEqual(full["coeficientes"]["demanda"]["coef"],
                                    reduced["coeficientes"]["demanda"]["coef"])

    def test_price_sign_convention(self) -> None:
        fit = ESTIMATES["regresiones"][PRINCIPAL]["exportaciones"]["completa_con_constante"]
        view = ESTIMATES["parametros_por_variante"][PRINCIPAL]["eta_x"]["completa_con_constante"]
        self.assertAlmostEqual(view["estimacion"], -fit["coeficientes"]["precio"]["coef"])
        self.assertLessEqual(view["ic95"][0], view["ic95"][1])

    def test_parameter_file_follows_the_declared_rule(self) -> None:
        for name, decision in ESTIMATES["decisiones"].items():
            spec = SPLIT.specs[name]  # las estimaciones son el corto plazo de v3
            self.assertEqual(SPLIT[name], decision["valor_central"], name)
            self.assertEqual([spec.low, spec.high], decision["rango"], name)
            self.assertEqual(spec.parameter.kind.value, decision["etiqueta"], name)
            self.assertEqual(decision["adoptada"], all(decision["condiciones"].values()))
        self.assertEqual(SPLIT["eta_m"], OLD["eta_m"])
        self.assertEqual(SPLIT.specs["eta_m"].parameter.kind, schema.ParameterKind.HYPOTHESIS)

    def test_nothing_else_changed_between_parameter_sets(self) -> None:
        for name in OLD.specs:
            if name not in ESTIMATES["decisiones"] and name not in LONG_RUN:
                self.assertEqual((SPLIT[name], SPLIT.specs[name].low, SPLIT.specs[name].high,
                                  SPLIT.specs[name].parameter.kind),
                                 (OLD[name], OLD.specs[name].low, OLD.specs[name].high,
                                  OLD.specs[name].parameter.kind), name)

    def test_rule_rejects_unstable_or_wrong_sign_estimates(self) -> None:
        def view(value, low, high):
            return {"estimacion": value, "ic95": [low, high]}

        previous = {"value": 1.0, "range": [0.8, 1.5], "kind": "H"}
        good = {k: view(1.2, 0.8, 1.6) for k in (
            "completa_con_constante", "completa_sin_constante", "sin_excepcionales_con_constante",
            "sin_excepcionales_sin_constante")}
        self.assertTrue(estima.decide(good, previous)["adoptada"])
        unstable = {**good, "sin_excepcionales_con_constante": view(0.7, 0.4, 1.0)}
        wrong_sign = {**good, "completa_sin_constante": view(-0.1, -0.5, 0.3)}
        for case in (unstable, wrong_sign):
            result = estima.decide(case, previous)
            self.assertEqual((result["adoptada"], result["valor_central"], result["etiqueta"]), (False, 1.0, "H"))
        self.assertEqual(estima.decide(unstable, previous)["rango"], [0.8, 1.6])

    def test_sensitivity_sets_run_in_the_forward_engine(self) -> None:
        results = {}
        for variant in ("completa_con_constante", "completa_sin_constante", "sin_excepcionales_con_constante"):
            results[variant] = run(P.with_values(**coefficient_set(PRINCIPAL, variant))).final.state.gdp
        self.assertEqual(len(set(results.values())), 3)


class KnownLimitationOfEstimatedElasticities(unittest.TestCase):
    """Fallo de la configuracion anterior v2 (una sola elasticidad), conservada para comparar.

    Las elasticidades salen de variaciones anuales y v2 las aplica a niveles: con
    eps_md distinto de 1 no hay senda de crecimiento equilibrado.
    """

    @staticmethod
    def long_run(parameters, years: int):
        series = {name: ExogenousSeries(
            name, SeriesType.FICTITIOUS, "prueba de estres",
            "hold_initial" if amount is None else "constant", amount=amount)
            for name, amount in (
                ("labour_force_ths", None), ("hours_per_worker", None), ("foreign_demand_growth_pct", 0.6),
                ("foreign_inflation_pct", 2.0), ("external_rate_change_pp", 0.0), ("sfa_pct_gdp", 0.0),
                ("extraordinary_spending_pct_gdp", 0.0))}
        exogenous = ExogenousInputs("estres", Mode.TEST, "solo tests", series)
        return simulate(INITIAL, parameters.with_values(sigma_d=0.0), exogenous, PolicyInputs(),
                        years=years, bridge_years=0)

    def test_v2_import_share_keeps_rising_and_unit_elasticities_stop_it(self) -> None:
        def climbs(parameters) -> list[float]:
            path = self.long_run(parameters, 240).series("imports_gdp_pct")
            return [path[i + 59] - path[i] for i in range(0, 240, 60)]

        drifting = climbs(SINGLE)
        self.assertTrue(all(step > 0 for step in drifting[1:]), drifting)
        self.assertGreater(abs(drifting[-1]), abs(drifting[-2]))
        settled = [abs(v) for v in climbs(SINGLE.with_values(eps_xd=1.0, eps_md=1.0))]
        self.assertTrue(all(b < a for a, b in zip(settled, settled[1:])), settled)


class Documentation(unittest.TestCase):
    def test_corrected_definitions(self) -> None:
        text = (ROOT / "docs" / "DATOS_SECTOR_EXTERIOR.md").read_text(encoding="utf-8")
        self.assertNotIn("Cuota de España sobre ese mercado", text)
        self.assertNotIn("El PDF no precisa si ese año es el 2021", text)


if __name__ == "__main__":
    unittest.main()
