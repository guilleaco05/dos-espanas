"""Fase 2.1: sector exterior, incidencia de impuestos, deuda, supuestos y backtest.

Las politicas y shocks son impulsos de depuracion, no escenarios de gobierno.
Superar estas pruebas demuestra coherencia del codigo, no validez economica.
"""

from __future__ import annotations

import dataclasses
import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from motor import demand, engine, incidence, public_sector  # noqa: E402
from motor.backtest import (  # noqa: E402
    VARIABLES,
    WINDOWS,
    History,
    conditioning_inputs,
    metrics,
    prior_calibration,
    run_backtest,
)
from motor.engine import Conditioning, NoSolutionError, YearExogenous, simulate, step  # noqa: E402
from motor.inputs import (  # noqa: E402
    NO_SHOCK,
    ZERO_POLICY,
    ExogenousSeries,
    PolicyChange,
    PolicyInputs,
    SeriesType,
    Shock,
    load_exogenous,
    load_parameters,
)
from motor.sensitivity import (  # noqa: E402
    classify_error,
    corner_combinations,
    corner_sweep,
    debt_decomposition,
    summarise_corners,
    with_constants,
)
from motor.state import initial_dynamic_state, load_initial_state  # noqa: E402
from nucleo_contable import schema  # noqa: E402
from nucleo_contable.init_state import load_panel  # noqa: E402

INITIAL = load_initial_state()
P = load_parameters()
SCENARIOS = ROOT / "escenarios"
EXO = load_exogenous(SCENARIOS / "tecnico_constante_v1.json")
NEUTRAL = PolicyInputs()
BASE = simulate(INITIAL, P, EXO, NEUTRAL)


def run(policy=NEUTRAL, parameters=P, exogenous=EXO):
    return simulate(INITIAL, parameters, exogenous, policy)


def policy(instrument: str, value: float = 1.0) -> PolicyInputs:
    return NEUTRAL.with_change(PolicyChange(instrument, "2027", value))


def delta(other, name: str, period="2027", base=BASE) -> float:
    return other.record(period).values[name] - base.record(period).values[name]


def first_step(parameters=P, calibration_change=None, **exogenous_change):
    """Un solo anio desde 2025 con la funcion publica `step`."""
    state, calibration = initial_dynamic_state(INITIAL, parameters)
    if calibration_change:
        calibration = dataclasses.replace(calibration, **calibration_change(calibration))
    values = dict(labour_force_ths=INITIAL.labour_force_ths, hours_per_worker=INITIAL.hours_per_worker,
                  foreign_demand_growth_pct=0.6, foreign_inflation_pct=2.0, external_rate_change_pp=0.0,
                  sfa_pct_gdp=0.0, extraordinary_spending_pct_gdp=0.0, population_ths=None, shock=NO_SHOCK)
    values.update(exogenous_change)
    return step(state, calibration, INITIAL.accounts.revenue, parameters, YearExogenous(**values),
                ZERO_POLICY, "2026"), calibration


class ForeignTrade(unittest.TestCase):
    SHOCK = None

    @classmethod
    def setUpClass(cls) -> None:
        cls.SHOCK = run(exogenous=EXO.with_shocks({"2027": Shock(foreign_demand_log=0.05)}))

    def test_positive_foreign_demand_raises_activity(self) -> None:
        self.assertGreater(delta(self.SHOCK, "exports_real_meur_2025"), 0)
        self.assertGreater(delta(self.SHOCK, "gdp_real_meur_2025"), 0)
        self.assertGreater(delta(self.SHOCK, "private_investment_real_meur_2025"), 0)
        self.assertGreater(delta(self.SHOCK, "consumption_real_meur_2025"), 0)
        self.assertLess(delta(self.SHOCK, "unemployment_pct"), 0)
        self.assertLess(delta(self.SHOCK, "debt_gdp_pct"), 0)

    def test_imports_do_not_absorb_the_export_increase(self) -> None:
        """Antes, M absorbia todo: dY = 0. Ahora las importaciones suben menos que X."""
        exports = delta(self.SHOCK, "exports_real_meur_2025")
        imports = delta(self.SHOCK, "imports_real_meur_2025")
        self.assertGreater(imports, 0)
        self.assertLess(imports, exports)

    def test_permanent_foreign_demand_changes_gdp_unemployment_and_debt(self) -> None:
        high = run(exogenous=load_exogenous(SCENARIOS / "demanda_exterior_alta_v1.json"))
        self.assertGreater(delta(high, "gdp_real_meur_2025", "2035"), 0)
        self.assertLess(delta(high, "unemployment_pct", "2035"), 0)
        self.assertLess(delta(high, "debt_gdp_pct", "2046"), 0)

    def test_higher_import_propensity_lowers_domestic_demand_contribution(self) -> None:
        """Con los mismos componentes, mas contenido importado reduce la aportacion interna."""
        parts = {"household_consumption": 900.0, "government_consumption": 300.0, "private_investment": 300.0,
                 "government_investment": 50.0, "inventories": 10.0, "exports": 600.0}
        weights = demand.import_weights(P)
        reference = demand.weighted_demand(parts, weights)

        def domestic(scale: float) -> tuple[float, float]:
            imported = demand.imports(reference, reference_imports=500.0 * scale, reference_weighted=reference,
                                      relative_price=1.0, eps_md=1.0, eta_m=0.5)
            contributions = demand.net_contributions(parts, weights, imported)
            gdp = sum(parts.values()) - imported
            self.assertAlmostEqual(sum(contributions.values()), gdp)
            return gdp - contributions["exports"], gdp

        self.assertLess(domestic(1.2)[0], domestic(1.0)[0])
        self.assertLess(domestic(1.2)[1], domestic(1.0)[1])

    def test_higher_propensity_lowers_solved_gdp_in_the_engine(self) -> None:
        base, _ = first_step()
        leaky, _ = first_step(calibration_change=lambda c: {"reference_imports": c.reference_imports * 1.02})
        self.assertGreater(leaky.volumes.imports, base.volumes.imports)
        self.assertLess(leaky.state.gdp, base.state.gdp)
        self.assertLess(leaky.state.gdp - leaky.contributions_to_gdp["exports"],
                        base.state.gdp - base.contributions_to_gdp["exports"])

    def test_higher_marginal_propensity_weakens_fiscal_stimulus(self) -> None:
        def effect(elasticity: float) -> float:
            parameters = P.with_values(eps_md=elasticity)
            base = run(parameters=parameters)
            return delta(run(policy("g"), parameters=parameters), "gdp_real_meur_2025", base=base)

        self.assertGreater(effect(0.9), effect(1.0))
        self.assertGreater(effect(1.0), effect(1.3))

    def test_import_equation_signs(self) -> None:
        def m(weighted=100.0, price=1.0) -> float:
            return demand.imports(weighted, reference_imports=30.0, reference_weighted=100.0,
                                  relative_price=price, eps_md=1.0, eta_m=0.5)

        self.assertEqual(m(), 30.0)
        self.assertGreater(m(weighted=101.0), 30.0)
        self.assertGreater(m(price=1.05), 30.0)  # precios interiores altos: se importa mas

    def test_export_equation_signs(self) -> None:
        def x(index=1.0, price=1.0) -> float:
            return demand.exports(100.0, foreign_demand_index=index, relative_price=price,
                                  eps_xd=1.0, eta_x=0.8)

        self.assertEqual(x(), 100.0)
        self.assertAlmostEqual(x(index=1.1), 110.0)
        self.assertLess(x(price=1.05), 100.0)

    def test_competitiveness_acts_with_one_year_lag(self) -> None:
        other = run(exogenous=EXO.with_shocks({"2027": Shock(inflation_pp=3)}))
        self.assertEqual(delta(other, "exports_real_meur_2025", "2027"), 0.0)
        self.assertLess(delta(other, "exports_real_meur_2025", "2028"), 0.0)

    def test_competitor_inflation_improves_competitiveness(self) -> None:
        other = run(exogenous=with_constants(EXO, foreign_inflation_pct=3.0))
        self.assertGreater(delta(other, "exports_real_meur_2025", "2030"), 0.0)
        self.assertGreater(delta(other, "gdp_real_meur_2025", "2030"), 0.0)

    def test_solver_converges_and_fails_loudly(self) -> None:
        for record in BASE.records:
            self.assertLess(record.solver_iterations, 100)
            self.assertAlmostEqual(record.volumes.gdp, record.state.gdp, delta=1e-5)
        with mock.patch.object(engine, "SOLVER_MAX_ITERATIONS", 3), self.assertRaises(NoSolutionError):
            run()  # sin iteraciones suficientes no devuelve una aproximacion

    def test_explosive_combination_stops_instead_of_clipping(self) -> None:
        unstable = P.with_values(eps_md=0.0, iota_y=8.0, c_y=1.0)
        with self.assertRaises(schema.AccountingError):
            run(policy("g", 2.0), parameters=unstable)


class VatIncidenceTests(unittest.TestCase):
    def test_split_adds_up_for_rises_and_cuts(self) -> None:
        for total in (1000.0, -1000.0):
            result = incidence.split_vat(total, consumer_price_content=0.7 * total, household_share=0.365,
                                         corporate_tax_offset=0.01 * total)
            self.assertAlmostEqual(result.residual, 0.0, places=9)
            self.assertAlmostEqual(result.firm_margins, 0.3 * total)

    def test_full_burden_is_assigned_every_year_for_any_pass_through(self) -> None:
        for chi in (0.0, 0.3, 0.7, 1.0):
            for size in (1.0, -1.0):
                other = run(policy("iva", size), parameters=P.with_values(chi=chi))
                for record in other.records[1:]:
                    v = record.vat_incidence
                    self.assertAlmostEqual(v.total, size / 100 * record.state.pd * record.state.gdp, delta=0.01)
                    self.assertAlmostEqual(v.residual, 0.0, delta=0.01)
                    self.assertAlmostEqual(v.consumers, chi * v.total, delta=0.01)
                    if chi < 1:
                        self.assertGreater(v.household_owners * size, 0)
                        self.assertGreater(v.firms_retained * size, 0)
                        self.assertGreater(v.government_corporate_tax_offset * size, 0)

    def test_income_side_of_gdp_closes(self) -> None:
        other = run(policy("iva"))
        for r in other.records:
            self.assertAlmostEqual(r.state.compensation + r.vat_incidence.total + r.business_surplus,
                                   r.nominal.gdp, delta=0.01)

    def test_household_owner_share_is_calibrated_and_modifiable(self) -> None:
        _, calibration = initial_dynamic_state(INITIAL, P)
        self.assertAlmostEqual(calibration.household_surplus_share, 0.3651, places=3)
        changed = P.with_values(margin_household_share_offset=0.2)
        v = run(policy("iva"), parameters=changed).record("2027").vat_incidence
        self.assertAlmostEqual(v.household_owners / v.firm_margins, calibration.household_surplus_share + 0.2,
                               places=6)
        # El desvio no altera la renta de los hogares de 2025.
        _, shifted = initial_dynamic_state(INITIAL, changed)
        non_wage = INITIAL.gdp - INITIAL.accounts.observed("compensation_employees_meur")
        self.assertAlmostEqual(
            shifted.household_surplus_share * non_wage + shifted.household_other_fixed_ratio * INITIAL.gdp,
            INITIAL.accounts.derived_value("household_other_income_meur"), delta=1e-6)

    def test_cpi_and_gdp_deflator_are_distinct(self) -> None:
        r, b = run(policy("iva")).record("2027"), BASE.record("2027")
        self.assertAlmostEqual(r.state.gdp_deflator / r.state.pd, 1 + P["chi"] * 0.01, places=10)
        self.assertAlmostEqual(r.state.vat_wedge, 1 + P["chi"] * 0.01 * r.state.gdp / r.volumes.household_consumption,
                               places=10)
        cpi = r.values["inflation_cpi_pct"] - b.values["inflation_cpi_pct"]
        deflator = r.values["inflation_gdp_deflator_pct"] - b.values["inflation_gdp_deflator_pct"]
        self.assertGreater(cpi, deflator)

    def test_less_pass_through_moves_burden_from_prices_to_firms(self) -> None:
        low = run(policy("iva"), parameters=P.with_values(chi=0.3)).record("2027")
        full = run(policy("iva"), parameters=P.with_values(chi=1.0)).record("2027")
        self.assertLess(low.values["inflation_cpi_pct"], full.values["inflation_cpi_pct"])
        self.assertLess(low.business_surplus, full.business_surplus)
        self.assertGreater(low.volumes.household_consumption, full.volumes.household_consumption)

    def test_full_burden_has_demand_effects_even_without_pass_through(self) -> None:
        other = run(policy("iva"), parameters=P.with_values(chi=0.0))
        self.assertEqual(other.record("2027").state.vat_wedge, 1.0)
        self.assertLess(delta(other, "consumption_real_meur_2025"), 0)
        self.assertLess(delta(other, "private_investment_real_meur_2025"), 0)

    def test_absorbed_vat_lowers_investment_through_retained_profits(self) -> None:
        with_channel = run(policy("iva"), parameters=P.with_values(chi=0.3)).record("2027")
        without = run(policy("iva"), parameters=P.with_values(chi=0.3, iota_cf=0.0)).record("2027")
        self.assertLess(with_channel.volumes.private_investment, without.volumes.private_investment)

    def test_government_share_is_really_lost_corporate_tax(self) -> None:
        """La parte atribuida a Hacienda coincide con la menor recaudacion de Sociedades."""
        parameters = P.with_values(chi=0.0)
        other = run(policy("iva"), parameters=parameters)
        calibration = other.calibration
        for record in other.records[1:]:
            gdp_ex = record.state.pd * record.state.gdp
            trend = record.state.pd * record.state.potential / calibration.potential
            full_base = public_sector.revenue(
                INITIAL.accounts.revenue, calibration.reference_bases,
                dataclasses.replace(calibration.reference_bases, corporate_tax=gdp_ex), parameters,
                policy=ZERO_POLICY, gdp_ex_vat_wedge=gdp_ex, trend_index=trend).corporate_tax
            self.assertAlmostEqual(full_base - record.revenue.corporate_tax,
                                   record.vat_incidence.government_corporate_tax_offset, delta=0.01)

    def test_corporate_tax_burden_is_assigned(self) -> None:
        record = run(policy("is")).record("2028")
        c = record.corporate_tax_incidence
        self.assertAlmostEqual(c.household_owners + c.firms_retained, c.total)
        self.assertAlmostEqual(c.total, 0.01 * record.state.pd * record.state.gdp, delta=0.01)

    def test_vat_and_income_tax_both_have_demand_effects(self) -> None:
        """Mismo importe ex ante: ninguno de los dos queda sin incidencia."""
        vat = delta(run(policy("iva")), "gdp_real_meur_2025")
        income = delta(run(policy("irpf")), "gdp_real_meur_2025")
        self.assertLess(vat, 0)
        self.assertLess(income, 0)


class LabourCost(unittest.TestCase):
    def test_real_wage_cost_raises_unemployment_in_the_engine(self) -> None:
        state, _ = initial_dynamic_state(INITIAL, P)
        self.assertGreater(state.real_wage_gap_pp, 0)  # 2025: W/Pd crece por encima de g_A
        with_channel, _ = first_step(parameters=P.with_values(eps_uw=0.5))
        without, _ = first_step(parameters=P.with_values(eps_uw=0.0))
        self.assertGreater(with_channel.state.unemployment_pct, without.state.unemployment_pct)


class FiscalAndDebt(unittest.TestCase):
    def test_trend_decomposition_keeps_ratios_when_bases_follow_trend(self) -> None:
        """Sea cual sea la elasticidad ciclica, el crecimiento tendencial no cambia el ratio."""
        _, calibration = initial_dynamic_state(INITIAL, P)
        bases = type(calibration.reference_bases)(**{
            f.name: getattr(calibration.reference_bases, f.name) * 1.75
            for f in dataclasses.fields(calibration.reference_bases)})
        for elasticity in (0.8, 0.9, 1.3):
            parameters = P.with_values(elas_cotiz=elasticity)
            result = public_sector.revenue(
                INITIAL.accounts.revenue, calibration.reference_bases, bases, parameters,
                policy=ZERO_POLICY, gdp_ex_vat_wedge=INITIAL.gdp, trend_index=1.75)
            self.assertAlmostEqual(result.social_contributions,
                                   1.75 * INITIAL.accounts.revenue.social_contributions, places=4)

    def test_cyclical_elasticity_still_acts_on_deviations(self) -> None:
        _, calibration = initial_dynamic_state(INITIAL, P)
        _, contributions = public_sector.household_taxes(
            INITIAL.accounts.revenue, calibration.reference_bases, P,
            compensation=1.1 * calibration.reference_bases.social_contributions,
            social_benefits=INITIAL.accounts.expenditure.social_benefits, policy=ZERO_POLICY,
            gdp_ex_vat_wedge=INITIAL.gdp, trend_index=1.0)
        self.assertAlmostEqual(contributions / INITIAL.accounts.revenue.social_contributions,
                               1.1 ** P["elas_cotiz"])

    def test_cyclical_elasticity_no_longer_drives_long_run_debt(self) -> None:
        low = run(parameters=P.with_values(elas_cotiz=0.9)).final.values["debt_gdp_pct"]
        unit = run(parameters=P.with_values(elas_cotiz=1.0)).final.values["debt_gdp_pct"]
        lever = run(parameters=P.with_values(elas_lr=0.95)).final.values["debt_gdp_pct"]
        self.assertLess(abs(low - unit), abs(lever - unit))

    def test_long_run_elasticity_is_the_explicit_lever(self) -> None:
        low = run(parameters=P.with_values(elas_lr=0.95))
        self.assertGreater(delta(low, "debt_gdp_pct", "2046"), 0)
        self.assertLess(delta(low, "social_contributions_gdp_pct", "2046"), 0)

    def test_debt_decomposition_adds_up(self) -> None:
        for trajectory in (BASE, run(exogenous=with_constants(EXO, sfa_pct_gdp=0.5))):
            parts = debt_decomposition(trajectory)
            self.assertAlmostEqual(
                parts["intereses"] + parts["crecimiento_nominal"] + parts["deficit_primario"]
                + parts["ajuste_stock_flujo"], parts["total"], places=6)

    def test_sfa_and_deficit_are_separate(self) -> None:
        with_sfa = run(exogenous=with_constants(EXO, sfa_pct_gdp=1.0))
        spending = run(exogenous=with_constants(EXO, extraordinary_spending_pct_gdp=1.0))
        first = with_sfa.records[0]
        self.assertEqual(first.public.balance, BASE.records[0].public.balance)  # SFA no es deficit
        self.assertEqual(first.state.gdp, BASE.records[0].state.gdp)  # ni mueve la demanda
        self.assertGreater(first.public.debt, BASE.records[0].public.debt)
        self.assertLess(spending.records[0].public.balance, BASE.records[0].public.balance)

    def test_extraordinary_spending_has_a_recipient(self) -> None:
        spending, _ = first_step(extraordinary_spending_pct_gdp=1.0)
        reference, _ = first_step()
        self.assertGreater(spending.disposable_income - reference.disposable_income,
                           0.8 * spending.expenditure.extraordinary)
        self.assertGreater(spending.state.gdp, reference.state.gdp)

    def test_stabilising_primary_balance(self) -> None:
        for r in BASE.records:
            v = r.values
            gap = v["debt_stabilising_primary_balance_gdp_pct"] - v["primary_balance_gdp_pct"]
            self.assertAlmostEqual(gap, v["debt_change_pp"], places=8)

    def test_productivity_effect_on_debt_depends_on_foreign_demand(self) -> None:
        def debt(g_a: float, foreign: float) -> float:
            return run(parameters=P.with_values(g_A=g_a),
                       exogenous=with_constants(EXO, foreign_demand_growth_pct=foreign)
                       ).final.values["debt_gdp_pct"]

        isolated = debt(0.002, 0.6) - debt(0.010, 0.6)
        coherent = debt(0.002, 0.2) - debt(0.010, 1.0)
        self.assertGreater(coherent, isolated)

    def test_inviable_cases_are_labelled(self) -> None:
        self.assertIn("deuda no positiva", classify_error(schema.ValidationError("2044: deuda no positiva")))
        self.assertIn("sin solucion", classify_error(NoSolutionError("x")))
        self.assertTrue(classify_error(schema.ValidationError(
            "omega + psi*iota >= 1: la inflacion no es estable")).startswith("rechazada"))

    def test_corner_sweep_is_deterministic_and_reports_everything(self) -> None:
        self.assertEqual(list(corner_combinations(P, 5)), list(corner_combinations(P, 5)))
        rows = corner_sweep(INITIAL, P, EXO, NEUTRAL, 40)
        self.assertEqual(rows, corner_sweep(INITIAL, P, EXO, NEUTRAL, 40))
        summary = summarise_corners(rows)
        self.assertEqual(sum(summary["clasificacion"].values()), 40)


class ExogenousScenarios(unittest.TestCase):
    FILES = sorted(SCENARIOS.glob("*.json"))

    def test_every_scenario_loads_runs_and_declares_assumptions(self) -> None:
        self.assertGreaterEqual(len(self.FILES), 8)
        for path in self.FILES:
            with self.subTest(scenario=path.name):
                exogenous = load_exogenous(path)
                self.assertEqual(exogenous.scenario_id, path.stem)
                self.assertIn("SUPUESTO", exogenous.label)
                self.assertEqual({s.series_type for s in exogenous.series.values()}, {SeriesType.ASSUMPTION})
                self.assertEqual(run(exogenous=exogenous).status, "experimental_no_validado")

    def test_technical_base_is_labelled_as_not_a_forecast(self) -> None:
        self.assertIn("NO es una prevision", EXO.label)

    def test_variant_only_changes_declared_series(self) -> None:
        variant = load_exogenous(SCENARIOS / "tipos_externos_altos_v1.json")
        changed = [n for n in EXO.series if EXO.series[n] != variant.series[n]]
        self.assertEqual(changed, ["external_rate_change_pp"])

    def test_circular_or_incomplete_inheritance_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            a, b = Path(folder, "a.json"), Path(folder, "b.json")
            a.write_text('{"extends":"b.json","id":"a","label":"x","description":"x"}', encoding="utf-8")
            b.write_text('{"extends":"a.json","id":"b","label":"x","description":"x"}', encoding="utf-8")
            with self.assertRaises(schema.ValidationError):
                load_exogenous(a)
            b.write_text('{"extends":"a.json","id":"b"}', encoding="utf-8")
            with self.assertRaises(schema.AccountingError):
                load_exogenous(b)

    def test_capital_channel_can_be_switched_off(self) -> None:
        off = run(parameters=P.with_values(alpha_g=0.0, alpha_p=0.0))
        self.assertNotEqual(off.final.state.potential, BASE.final.state.potential)
        for r in off.records:
            self.assertAlmostEqual(r.values["potential_growth_pct"], 100 * math.expm1(P["g_A"]), places=8)


class Backtest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.history = History(load_panel())
        cls.runs = run_backtest(P)

    def test_all_windows_run_and_exclude_pandemic(self) -> None:
        self.assertEqual([r.error for r in self.runs], [""] * 6)
        years = {x.year for r in self.runs for x in r.points}
        self.assertFalse(years & {2020, 2021, 2026})

    def test_observed_values_come_from_core_v2(self) -> None:
        point = next(x for x in self.runs[0].points if x.variable == "paro" and x.year == 2013)
        self.assertAlmostEqual(point.observed, 26.1, delta=0.05)

    def test_naive_reference_uses_only_prior_data(self) -> None:
        growth = [self.history.value("crecimiento_pib_real", y) for y in range(1997, 2014)]
        self.assertAlmostEqual(self.history.naive("crecimiento_pib_real", 2013), sum(growth) / len(growth))
        self.assertEqual(self.history.naive("paro", 2013), self.history.value("paro", 2013))

    def test_prior_calibration_ignores_the_window(self) -> None:
        class Truncated(History):
            def obs(self, name, year):
                if year > 2013:
                    raise AssertionError(f"usa datos posteriores: {name} {year}")
                return super().obs(name, year)

        history = Truncated(load_panel())
        self.assertEqual(prior_calibration(history, 2013), prior_calibration(self.history, 2013))
        for variable in VARIABLES:
            history.naive(variable, 2013)

    def test_only_declared_parameters_are_replaced(self) -> None:
        for r in self.runs:
            allowed = {"sigma_d", "eta_x", "eta_m", "eta_x_lr", "eta_m_lr"} | ({"g_A", "u_n"} if r.variant == "recalibrada_previa" else set())
            self.assertEqual(set(r.parameters), allowed)

    def test_conditioning_is_declared_and_matches_observed_exports(self) -> None:
        exogenous, conditioning = conditioning_inputs(self.history, 2013, 2019)
        self.assertEqual(exogenous.series["labour_force_ths"].series_type, SeriesType.OBSERVED)
        self.assertIn("desconocida", exogenous.series["labour_force_ths"].source["fecha_publicacion"])
        ratio = conditioning[-1].exports / self.history.obs("exports_nominal_meur", 2013)
        self.assertAlmostEqual(ratio, self.history.obs("exports_real_meur_clv20", 2019)
                               / self.history.obs("exports_real_meur_clv20", 2013))
        self.assertIsInstance(conditioning[0], Conditioning)

    def test_metrics_arithmetic(self) -> None:
        table = metrics(self.runs)
        self.assertEqual(len(table), 6 * len(VARIABLES))
        for m in table:
            self.assertGreaterEqual(m.rmse + 1e-12, m.mae)
            self.assertLessEqual(abs(m.bias), m.mae + 1e-12)
        self.assertEqual({m.n for m in table if m.window == "2014-2019"}, {6})
        self.assertEqual(len(WINDOWS), 3)

    def test_initial_state_bounds(self) -> None:
        self.assertEqual(load_initial_state(year=2013).year, 2013)
        for year in (2008, 2026):
            with self.assertRaises(schema.OutOfScopeError):
                load_initial_state(year=year)


if __name__ == "__main__":
    unittest.main()
