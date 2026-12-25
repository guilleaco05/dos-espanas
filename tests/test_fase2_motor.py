"""Fase 2: pruebas sobre el codigo real de `motor` (actualizadas en la Fase 2.1).

Las politicas y shocks usados aqui son impulsos de depuracion para comprobar
signos, retardos y propiedades. No son escenarios de ningun gobierno ni
resultados validados. Una prueba superada demuestra coherencia del codigo, no
validez economica del modelo.

Uso:  python -m unittest discover -s tests -v
"""

from __future__ import annotations

import ast
import dataclasses
import math
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from motor import demand, labour, prices, public_sector, supply  # noqa: E402
from motor.checks import identity_results, require_identities, run_warnings  # noqa: E402
from motor.engine import simulate  # noqa: E402
from motor.inputs import (  # noqa: E402
    INSTRUMENTS,
    REQUIRED_SERIES,
    ExogenousInputs,
    ExogenousSeries,
    Mode,
    PolicyChange,
    PolicyInputs,
    SeriesType,
    Shock,
    effective_path,
    load_exogenous,
    load_parameters,
    series_from_dict,
)
from motor.outputs import UNITS, manifest, results_csv, write_trajectory  # noqa: E402
from motor.sensitivity import one_at_a_time, run_all  # noqa: E402
from motor.state import initial_dynamic_state, load_initial_state  # noqa: E402
from nucleo_contable import schema  # noqa: E402

INITIAL = load_initial_state()
P = load_parameters()
SCENARIO = ROOT / "escenarios" / "tecnico_constante_v1.json"
EXO = load_exogenous(SCENARIO)
NEUTRAL = PolicyInputs()
BASE = simulate(INITIAL, P, EXO, NEUTRAL)


def run(policy: PolicyInputs = NEUTRAL, parameters=P, exogenous=EXO, **kwargs):
    return simulate(INITIAL, parameters, exogenous, policy, **kwargs)


def policy(instrument: str, value: float, period="2027", duration=None) -> PolicyInputs:
    return NEUTRAL.with_change(PolicyChange(instrument, period, value, duration))


def difference(other, name: str, period) -> float:
    return other.record(period).values[name] - BASE.record(period).values[name]


def fictitious(**amounts: float) -> ExogenousInputs:
    values = {"labour_force_ths": None, "hours_per_worker": None, "foreign_demand_growth_pct": 0.6,
              "foreign_inflation_pct": 2.0, "external_rate_change_pp": 0.0, "sfa_pct_gdp": 0.0,
              "extraordinary_spending_pct_gdp": 0.0, **amounts}
    series = {
        name: ExogenousSeries(name, SeriesType.FICTITIOUS, "serie ficticia de test",
                              "hold_initial" if value is None else "constant", amount=value)
        for name, value in values.items()}
    return ExogenousInputs("ficticio", Mode.TEST, "solo tests", series)


class InitialStateAndCalibration(unittest.TestCase):
    def test_state_comes_from_core_v2(self) -> None:
        self.assertEqual(INITIAL.year, 2025)
        self.assertAlmostEqual(INITIAL.gdp, 1690012, delta=0.5)
        self.assertAlmostEqual(INITIAL.unemployment_pct, 10.5115, places=3)
        self.assertAlmostEqual(INITIAL.deflator_inflation_pct, 3.048, places=3)
        self.assertAlmostEqual(INITIAL.wage_growth_pct, 4.396, places=3)

    def test_initial_state_closes_for_any_gap(self) -> None:
        for gap in (-0.01, 0.0, 0.02):
            state, cal = initial_dynamic_state(INITIAL, P.with_values(x_initial=gap))
            self.assertAlmostEqual(state.potential * (1 + gap), INITIAL.gdp, delta=0.01)
            self.assertAlmostEqual(cal.spending.government_consumption * state.potential,
                                   INITIAL.accounts.expenditure.government_consumption, delta=0.01)
            self.assertAlmostEqual(cal.private_investment_ratio * state.potential,
                                   INITIAL.accounts.demand.private_investment, delta=0.01)
            hours = supply.potential_hours(state.labour_force_ths, P["u_n"], state.hours_per_worker)
            self.assertAlmostEqual(math.exp(state.log_efficiency) * hours, state.potential, delta=0.01)

    def test_tax_functions_replicate_2025(self) -> None:
        _, cal = initial_dynamic_state(INITIAL, P)
        zero = {name: 0.0 for name in INSTRUMENTS}
        result = public_sector.revenue(INITIAL.accounts.revenue, cal.reference_bases, cal.reference_bases, P,
                                       policy=zero, gdp_ex_vat_wedge=INITIAL.gdp, trend_index=1.0)
        self.assertEqual(result, INITIAL.accounts.revenue)

    def test_first_year_saving_correction_is_zero(self) -> None:
        state, cal = initial_dynamic_state(INITIAL, P)
        self.assertEqual(state.saving_indicator_pct, cal.saving_reference_pct)


class AccountingIdentities(unittest.TestCase):
    def test_identities_every_year_with_policies_and_shocks(self) -> None:
        stressed = EXO.with_shocks({"2030": Shock(demand_pp=-4, energy_price_pp=3, productivity_log=-0.01),
                                    "2031": Shock(inflation_pp=1, spread_pp=1, investment_log=-0.05)})
        mixed = NEUTRAL.with_change(*(PolicyChange(n, "2028", 0.5) for n in INSTRUMENTS))
        for trajectory in (BASE, run(mixed, exogenous=stressed)):
            previous = trajectory.initial_state
            for record in trajectory.records:
                with self.subTest(period=record.period):
                    require_identities(record, previous, trajectory.calibration, P)
                previous = record.state

    def test_identity_check_detects_corruption(self) -> None:
        record = BASE.records[0]
        for broken in (
            dataclasses.replace(record, state=dataclasses.replace(record.state, debt=record.state.debt + 1)),
            dataclasses.replace(record, state=dataclasses.replace(
                record.state, private_capital=record.state.private_capital + 1)),
            dataclasses.replace(record, volumes=dataclasses.replace(
                record.volumes, imports=record.volumes.imports + 1)),
            dataclasses.replace(record, disposable_income=record.disposable_income + 1),
        ):
            with self.assertRaises(schema.IdentityError):
                require_identities(broken, BASE.initial_state, BASE.calibration, P)

    def test_number_of_identities(self) -> None:
        self.assertEqual(len(identity_results(BASE.records[0], BASE.initial_state, BASE.calibration, P)), 39)


class SupplyAndCapital(unittest.TestCase):
    def test_perpetual_inventory(self) -> None:
        self.assertAlmostEqual(supply.accumulate_capital(1000.0, 80.0, 0.06), 1020.0)

    def test_initial_capital_is_on_the_steady_state_path(self) -> None:
        """Con la inversion creciendo a g_A, el capital inicial debe crecer tambien a g_A."""
        state, _ = initial_dynamic_state(INITIAL, P)
        g = P["g_A"]
        for capital, investment, delta in (
            (state.private_capital, INITIAL.accounts.demand.private_investment, P["delta_p"]),
            (state.public_capital, INITIAL.accounts.demand.government_investment, P["delta_g"]),
        ):
            grown = supply.accumulate_capital(capital, investment * (1 + g), delta)
            self.assertAlmostEqual(grown / capital, 1 + g, places=12)

    def test_capital_follows_its_reference_when_investment_ratio_is_unchanged(self) -> None:
        for record in BASE.records:
            self.assertAlmostEqual(record.values["public_capital_vs_reference"], 1.0, places=10)

    def test_potential_decomposition_without_capital(self) -> None:
        trajectory = run(parameters=P.with_values(alpha_g=0.0, alpha_p=0.0))
        for value in trajectory.series("potential_growth_pct"):
            self.assertAlmostEqual(value, 100 * math.expm1(P["g_A"]), places=8)

    def test_labour_force_growth_raises_potential_one_for_one(self) -> None:
        growing = EXO.with_series(ExogenousSeries(
            "labour_force_ths", SeriesType.ASSUMPTION, "test", "growth_from_initial", amount=1.0))
        trajectory = run(parameters=P.with_values(alpha_g=0.0, alpha_p=0.0), exogenous=growing)
        self.assertAlmostEqual(trajectory.series("potential_growth_pct")[3],
                               100 * (math.exp(P["g_A"]) * 1.01 - 1), places=8)

    def test_public_investment_reaches_potential_after_two_years(self) -> None:
        other = run(policy("ig", 1.0), parameters=P.with_values(alpha_p=0.0))
        base = run(parameters=P.with_values(alpha_p=0.0))
        delta = [a - b for a, b in zip(other.series("potential_gdp_meur_2025"),
                                       base.series("potential_gdp_meur_2025"))]
        self.assertEqual(delta[:3], [0.0, 0.0, 0.0])  # 2026, 2027, 2028
        self.assertGreater(delta[3], 0.0)  # 2029

    def test_productivity_shock_is_permanent(self) -> None:
        other = run(parameters=P.with_values(alpha_g=0.0, alpha_p=0.0),
                    exogenous=EXO.with_shocks({"2030": Shock(productivity_log=-0.02)}))
        base = run(parameters=P.with_values(alpha_g=0.0, alpha_p=0.0))
        ratio = other.final.values["potential_gdp_meur_2025"] / base.final.values["potential_gdp_meur_2025"]
        self.assertAlmostEqual(ratio, math.exp(-0.02), places=10)

    def test_scar_only_from_negative_demand_shocks(self) -> None:
        self.assertAlmostEqual(supply.scar(-4.0, 0.5), 0.02)
        self.assertEqual(supply.scar(4.0, 0.5), 0.0)


class DemandAndGdp(unittest.TestCase):
    def test_demand_shock_units(self) -> None:
        """shock_D = -1 es gasto privado autonomo igual al -1 % del potencial."""
        other = run(exogenous=EXO.with_shocks({"2030": Shock(demand_pp=-1)}))
        record = other.record("2030")
        autonomous = (record.volumes.household_consumption - record.state.consumption_core
                      + record.volumes.private_investment - record.state.private_investment_core)
        self.assertAlmostEqual(autonomous / record.state.potential, -0.01, delta=0.0003)

    def test_neutral_scenario_has_no_policy_burden(self) -> None:
        for record in BASE.records:
            self.assertEqual(set(record.policy.values()), {0.0})
            self.assertEqual(record.vat_incidence.total, 0.0)
            self.assertEqual(record.corporate_tax_incidence.total, 0.0)
            self.assertEqual(record.state.vat_wedge, 1.0)

    def test_real_gdp_is_potential_times_gap(self) -> None:
        for r in BASE.records:
            self.assertAlmostEqual(r.state.gdp, r.state.potential * (1 + r.state.gap), delta=1e-6)

    # El tamanio, la disipacion y la convergencia se prueban en test_comportamiento.py.

    def test_gdp_is_demand_identity_with_modelled_imports(self) -> None:
        for r in BASE.records:
            self.assertAlmostEqual(r.volumes.gdp, r.state.gdp, delta=0.01)
        booming = run(exogenous=EXO.with_series(ExogenousSeries(
            "foreign_demand_growth_pct", SeriesType.ASSUMPTION, "test", "constant", amount=3.0)))
        self.assertGreater(booming.final.values["imports_gdp_pct"], BASE.final.values["imports_gdp_pct"] + 5)
        self.assertGreater(booming.final.values["gdp_real_meur_2025"], BASE.final.values["gdp_real_meur_2025"])


class ConsumptionAndInvestment(unittest.TestCase):
    def consume(self, **change: float) -> float:
        inputs = dict(potential_growth_log=0.0, real_income=100.0, previous_real_income=100.0,
                      previous_saving_pct=10.0, saving_reference_pct=10.0, c_y=0.6, c_s=0.2)
        return demand.consumption(1000.0, **{**inputs, **change})

    def test_consumption_channels(self) -> None:
        self.assertEqual(self.consume(), 1000.0)
        self.assertAlmostEqual(math.log(self.consume(real_income=101.0) / 1000), 0.6 * math.log(1.01))
        self.assertAlmostEqual(math.log(self.consume(previous_saving_pct=12.0) / 1000), 0.004)

    def test_investment_channels(self) -> None:
        def invest(**change: float) -> float:
            inputs = dict(potential_growth_log=0.0, gdp_growth_log=0.0, real_rate_change_pp=0.0,
                          corporate_tax_policy_change_pp=0.0, retained_margin_change_pp=0.0,
                          shock_log=0.0, p=P)
            return math.log(demand.private_investment(100.0, **{**inputs, **change}) / 100.0)

        self.assertAlmostEqual(invest(gdp_growth_log=0.01), 0.02)
        self.assertAlmostEqual(invest(real_rate_change_pp=1.0), -0.01)
        self.assertAlmostEqual(invest(corporate_tax_policy_change_pp=1.0), -0.015)


class LabourMarket(unittest.TestCase):
    def test_okun_sign_and_magnitude(self) -> None:
        u = labour.unemployment_rate(10.0, gdp_growth_log=0.02, potential_growth_log=0.01,
                                     structural_pct=10.0, beta_u=0.5, kappa=0.1)
        self.assertAlmostEqual(u, 9.5)

    def test_converges_to_structural_rate(self) -> None:
        """Sin brecha, la distancia a u_n decae a razon (1 - kappa). El motor: test_comportamiento.py."""
        u = 12.0
        for _ in range(10):
            u = labour.unemployment_rate(u, gdp_growth_log=0.0, potential_growth_log=0.0,
                                         structural_pct=8.0, beta_u=0.5, kappa=0.1)
        self.assertAlmostEqual(u, 8.0 + 4.0 * 0.9 ** 10, places=10)

    def test_employment_identity(self) -> None:
        for r in BASE.records:
            self.assertAlmostEqual(r.state.employment_ths,
                                   r.state.labour_force_ths * (1 - r.state.unemployment_pct / 100), places=6)

    def test_impossible_unemployment_stops(self) -> None:
        with self.assertRaises(schema.ValidationError):
            labour.unemployment_rate(1.0, gdp_growth_log=0.2, potential_growth_log=0.0,
                                     structural_pct=10.0, beta_u=0.5, kappa=0.1)

    def test_income_tax_lowers_labour_force_with_one_year_lag(self) -> None:
        other = run(policy("irpf", 1.0))
        self.assertEqual(difference(other, "labour_force_ths", "2027"), 0.0)
        self.assertLess(difference(other, "labour_force_ths", "2028"), 0.0)


class PricesAndNominal(unittest.TestCase):
    def test_wage_price_fixed_point_is_the_anchor(self) -> None:
        w = prices.wage_growth_pct(P, previous_cpi_inflation_pct=2.0, previous_unemployment_pct=P["u_n"])
        self.assertAlmostEqual(w, 100 * (1.02 * math.exp(P["g_A"]) - 1))
        self.assertAlmostEqual(prices.domestic_inflation_pct(
            P, previous_inflation_pct=2.0, gap=0.0, previous_wage_growth_pct=w), 2.0)

    def test_vat_wedge_is_reversible(self) -> None:
        other = run(policy("iva", 1.0, duration=3))
        self.assertGreater(other.record("2027").state.vat_wedge, 1.0)
        self.assertEqual(other.record("2030").state.vat_wedge, 1.0)
        self.assertGreater(difference(other, "inflation_cpi_pct", "2027"), 0.0)
        self.assertLess(difference(other, "inflation_cpi_pct", "2030"), 0.0)

    def test_vat_block_does_not_change_domestic_price(self) -> None:
        common = dict(previous_pd=1.1, previous_energy_wedge=1.0, domestic_inflation=2.0, energy_price_pp=0.0)
        self.assertEqual(prices.price_block(vat_wedge=1.0, **common).pd,
                         prices.price_block(vat_wedge=1.013, **common).pd)

    def test_second_round_arrives_after_two_years_and_can_be_disabled(self) -> None:
        """phi=0 apaga el canal de demanda sobre precios y aisla el de salarios."""
        def pd_gap(psi: float) -> list[float]:
            parameters = P.with_values(psi=psi, phi=0.0)
            other, base = run(policy("iva", 1.0), parameters=parameters), run(parameters=parameters)
            return [a.state.pd - b.state.pd for a, b in zip(other.records, base.records)]

        on = pd_gap(0.2)
        self.assertEqual(on[:3], [0.0, 0.0, 0.0])  # 2026-2028
        self.assertGreater(on[3], 0.0)  # 2029 = t+2
        self.assertEqual(set(pd_gap(0.0)), {0.0})

    def test_known_limitation_vat_keeps_higher_product_wage_with_only_transitory_job_cost(self) -> None:
        """Limitacion abierta: la indexacion deja W/Pd mas alto y el paro vuelve a u_n.

        Desde la Fase 2.1 ese coste esta contabilizado (menor excedente) y encarece
        el empleo de forma transitoria, pero no hay efecto permanente.
        """
        other = run(policy("iva", 1.0))
        a, b = other.final.state, BASE.final.state
        self.assertGreater((a.wage_eur / a.pd) / (b.wage_eur / b.pd), 1.0)
        self.assertLess(other.final.business_surplus, BASE.final.business_surplus)
        cost = [a - b for a, b in zip(other.series("unemployment_pct"), BASE.series("unemployment_pct"))]
        self.assertGreater(difference(other, "unemployment_pct", "2029"), 0.0)
        self.assertLess(abs(cost[-1]), max(abs(v) for v in cost))

    def test_energy_raises_consumption_prices_not_deflator_wedge(self) -> None:
        other = run(exogenous=EXO.with_shocks({"2030": Shock(energy_price_pp=5)}))
        self.assertGreater(difference(other, "inflation_cpi_pct", "2030"), 4.5)
        for record in other.records:  # sin IVA de politica el deflactor del PIB es Pd
            self.assertAlmostEqual(record.state.gdp_deflator, record.state.pd, places=12)

    def test_real_and_nominal_are_coherent(self) -> None:
        for r in BASE.records:
            v = r.values
            self.assertAlmostEqual(v["gdp_nominal_meur"], v["gdp_real_meur_2025"] * v["gdp_deflator"], delta=0.01)
            self.assertAlmostEqual(v["wage_real_eur_2025"] * v["price_level_consumption"],
                                   v["wage_nominal_eur"], delta=1e-6)
            self.assertAlmostEqual(v["disposable_income_real_meur_2025"] * v["price_level_consumption"],
                                   v["disposable_income_meur"], delta=0.01)

    def test_real_income_uses_consumption_price_when_wedges_are_active(self) -> None:
        """Con cunas de IVA y energia, Pc y Pd difieren: la renta real debe usar Pc."""
        other = run(policy("iva", 1.0), exogenous=EXO.with_shocks({"2030": Shock(energy_price_pp=5)}))
        for r in other.records[1:]:
            pc = r.state.pd * r.state.vat_wedge * r.state.energy_wedge
            self.assertNotAlmostEqual(pc, r.state.pd, places=4)
            self.assertAlmostEqual(r.state.real_disposable_income * pc, r.disposable_income, delta=0.01)
            self.assertAlmostEqual(r.values["wage_real_eur_2025"] * pc, r.state.wage_eur, delta=1e-6)


class PublicFinance(unittest.TestCase):
    def test_debt_accumulates_deficits_and_adjustments(self) -> None:
        with_sfa = run(exogenous=EXO.with_series(
            ExogenousSeries("sfa_pct_gdp", SeriesType.ASSUMPTION, "test", "constant", amount=0.5)))
        for trajectory in (BASE, with_sfa):
            total = INITIAL.debt
            for r in trajectory.records:
                total += -r.public.balance + r.public.sfa
            self.assertAlmostEqual(total, trajectory.final.state.debt, delta=0.01)
        self.assertGreater(with_sfa.final.state.debt, BASE.final.state.debt)

    def test_interest_uses_previous_debt(self) -> None:
        previous = INITIAL.debt
        for r in BASE.records:
            self.assertAlmostEqual(r.expenditure.interest, r.state.implicit_rate_pct / 100 * previous, delta=0.01)
            previous = r.state.debt

    def test_risk_premium_is_linear_and_symmetric(self) -> None:
        def rate(debt_ratio: float) -> float:
            return public_sector.long_rate_pct(reference_rate_pct=3.0, external_change_pp=0.0,
                                               previous_debt_ratio_pct=debt_ratio,
                                               reference_debt_ratio_pct=100.0, sigma_d=0.02)

        self.assertAlmostEqual(rate(110) - rate(100), rate(100) - rate(90))

    def test_implicit_rate_adjusts_gradually(self) -> None:
        value = 2.0
        for _ in range(100):
            value = public_sector.implicit_rate_pct(value, 4.0, 0.15)
        self.assertAlmostEqual(value, 4.0, places=5)
        self.assertAlmostEqual(public_sector.implicit_rate_pct(2.0, 4.0, 0.15), 2.3)

    def test_revenue_policy_signs(self) -> None:
        for name, line in (("iva", "vat"), ("irpf", "household_income_tax"), ("is", "corporate_tax")):
            other = run(policy(name, 1.0))
            with self.subTest(instrument=name):
                self.assertGreater(getattr(other.record("2027").revenue, line),
                                   getattr(BASE.record("2027").revenue, line))
                self.assertLess(difference(other, "debt_gdp_pct", "2046"), 0.0)

    def test_spending_policy_signs(self) -> None:
        for name in ("g", "ig"):
            other = run(policy(name, 1.0))
            with self.subTest(instrument=name):
                self.assertGreater(difference(other, "gdp_real_meur_2025", "2027"), 0.0)
                self.assertGreater(difference(other, "debt_gdp_pct", "2046"), 0.0)


    def test_each_instrument_reaches_its_account_line(self) -> None:
        """Las identidades no ven una medida que no llegue a las cuentas: se mira la magnitud."""
        lines = {"iva": ("revenue", "vat"), "irpf": ("revenue", "household_income_tax"),
                 "is": ("revenue", "corporate_tax"), "cot_trab": ("revenue", "social_contributions"),
                 "cot_emp": ("revenue", "social_contributions"), "g": ("expenditure", "government_consumption"),
                 "ig": ("expenditure", "government_investment")}
        for name, (side, line) in lines.items():
            record = run(policy(name, 0.5)).record("2027")
            base = record.state.potential if side == "expenditure" else record.state.gdp
            expected = 0.5 * INSTRUMENTS[name].lags[0] / 100.0 * record.state.pd * base
            change = getattr(getattr(record, side), line) - getattr(getattr(BASE.record("2027"), side), line)
            with self.subTest(instrument=name):
                self.assertAlmostEqual(change / expected, 1.0, delta=0.25)


class PolicyArchitecture(unittest.TestCase):
    def test_lags(self) -> None:
        decided = policy("ig", 1.0).decided_path([str(y) for y in range(2026, 2032)], 1)
        path = [round(z["ig"], 10) for z in effective_path(decided)]
        self.assertEqual(path, [0.0, 0.4, 0.8, 1.0, 1.0, 1.0])

    def test_reverted_decision_returns_to_zero(self) -> None:
        decided = policy("is", 1.0, duration=1).decided_path(["2026", "2027", "2028", "2029"], 1)
        self.assertEqual([z["is"] for z in effective_path(decided)], [0.0, 0.5, 0.5, 0.0])

    def test_latest_year_wins_regardless_of_declaration_order(self) -> None:
        labels = [str(y) for y in range(2026, 2033)]
        a, b = PolicyChange("g", "2027", 1.0), PolicyChange("g", "2030", -1.0)
        self.assertEqual(PolicyInputs(changes=(a, b)).decided_path(labels, 1),
                         PolicyInputs(changes=(b, a)).decided_path(labels, 1))

    def test_branch_does_not_alter_original_and_has_no_retroactivity(self) -> None:
        parent = PolicyInputs(label="padre")
        child = parent.with_change(PolicyChange("g", "2035", 1.0), label="hijo")
        self.assertEqual(parent.changes, ())
        original = run(parent)
        branch = run(child)
        self.assertEqual(run(parent).series("debt_meur"), original.series("debt_meur"))
        cut = branch.periods.index("2035")
        for a, b in zip(original.records[:cut], branch.records[:cut]):
            self.assertEqual(a.state, b.state)
        self.assertNotEqual(original.record("2035").state, branch.record("2035").state)

    def test_label_has_no_effect(self) -> None:
        change = PolicyChange("irpf", "2028", -1.0)
        first = run(PolicyInputs("A", (change,)))
        second = run(PolicyInputs("B", (change,)))
        self.assertEqual([r.state for r in first.records], [r.state for r in second.records])

    def test_null_policy_gives_zero_difference(self) -> None:
        other = run(policy("g", 0.0))
        self.assertEqual([r.state for r in other.records], [r.state for r in BASE.records])

    def test_invalid_policies_rejected(self) -> None:
        with self.assertRaises(schema.ValidationError):
            PolicyChange("pensiones", "2027", 1.0)
        with self.assertRaises(schema.ValidationError):
            PolicyChange("iva", "2027", 2.5)
        with self.assertRaises(schema.MissingValueError):
            PolicyChange("iva", "2027", None)  # type: ignore[arg-type]
        for period in ("2026", "2050"):
            with self.assertRaises(schema.ValidationError):
                run(policy("iva", 1.0, period=period))

    def test_engine_code_never_names_parties(self) -> None:
        for path in (ROOT / "motor").glob("*.py"):
            text = path.read_text(encoding="utf-8")
            for token in ("PSOE", "psoe", "PP_", "partido_popular"):
                self.assertNotIn(token, text, path.name)


class ExogenousInterface(unittest.TestCase):
    def test_every_required_series_is_mandatory(self) -> None:
        for name in REQUIRED_SERIES:
            remaining = {k: v for k, v in EXO.series.items() if k != name}
            with self.subTest(series=name), self.assertRaisesRegex(schema.MissingValueError, name):
                ExogenousInputs("x", Mode.EXPERIMENTAL, "x", remaining)

    def test_null_and_short_series_are_rejected(self) -> None:
        with self.assertRaisesRegex(schema.MissingValueError, "foreign_demand_growth_pct"):
            series_from_dict("foreign_demand_growth_pct", {"rule": None})
        for item in (ExogenousSeries("sfa_pct_gdp", SeriesType.ASSUMPTION, "t", "values", values=(0.0,) * 5),
                     ExogenousSeries("sfa_pct_gdp", SeriesType.ASSUMPTION, "t", "values",
                                     values=(None,) + (0.0,) * 20),
                     ExogenousSeries("sfa_pct_gdp", SeriesType.ASSUMPTION, "t", "constant")):
            with self.assertRaisesRegex(schema.MissingValueError, "sfa_pct_gdp"):
                run(exogenous=EXO.with_series(item))

    def test_official_data_requires_provenance(self) -> None:
        with self.assertRaises(schema.MissingValueError):
            ExogenousSeries("labour_force_ths", SeriesType.OFFICIAL_PROJECTION, "t", "values", values=(1.0,))

    def test_modes_do_not_mix(self) -> None:
        with self.assertRaises(schema.ValidationError):
            ExogenousInputs("x", Mode.EXPERIMENTAL, "x", fictitious().series)
        with self.assertRaises(schema.ValidationError):
            ExogenousInputs("x", Mode.TEST, "x", EXO.series)

    def test_test_mode_uses_abstract_periods(self) -> None:
        trajectory = simulate(INITIAL, P, fictitious(), NEUTRAL, years=5, bridge_years=0)
        self.assertEqual(trajectory.periods, ("t1", "t2", "t3", "t4", "t5"))
        self.assertEqual((trajectory.initial_period, trajectory.status), ("t0", "prueba_no_publicable"))

    def test_horizon(self) -> None:
        self.assertEqual((BASE.periods[0], BASE.periods[-1], len(BASE.periods)), ("2026", "2046", 21))
        self.assertEqual(BASE.status, "experimental_no_validado")
        with self.assertRaises(schema.OutOfScopeError):
            run(years=21)

    def test_per_capita_is_null_without_population(self) -> None:
        self.assertEqual(set(BASE.series("gdp_per_capita_eur_2025")), {None})
        with_population = EXO.with_series(ExogenousSeries(
            "population_ths", SeriesType.ASSUMPTION, "test", "constant", amount=50000.0))
        record = run(exogenous=with_population).final
        self.assertAlmostEqual(record.values["gdp_per_capita_eur_2025"],
                               record.state.gdp * 1000 / 50000, places=6)


class Parameters(unittest.TestCase):
    def test_all_declared_with_kind_and_inside_range(self) -> None:
        self.assertEqual(P.outside_range(), [])
        for name, spec in P.specs.items():
            self.assertIn(spec.parameter.kind, (schema.ParameterKind.DIAGNOSTIC, schema.ParameterKind.HYPOTHESIS,
                                                schema.ParameterKind.ESTIMATED))
            self.assertTrue(spec.parameter.basis, name)

    def test_modification_returns_a_copy(self) -> None:
        changed = P.with_values(g_A=0.01)
        self.assertEqual((P["g_A"], changed["g_A"]), (0.006, 0.01))

    def test_unstable_or_unknown_values_rejected(self) -> None:
        for bad in ({"omega": 0.9, "psi": 0.3}, {"eta_x": -0.1}, {"no_existe": 1.0}, {"eps_md": -1.0}):
            with self.subTest(bad=bad), self.assertRaises(schema.ValidationError):
                P.with_values(**bad)


class StabilityAndReproducibility(unittest.TestCase):
    def test_twenty_years_are_finite_and_bounded(self) -> None:
        self.assertEqual(BASE.warnings, ())
        for r in BASE.records:
            for name, value in r.values.items():
                if value is not None:
                    self.assertTrue(math.isfinite(value), f"{r.period} {name}")

    def long_run(self, parameters):
        exogenous = fictitious().with_shocks({"t3": Shock(demand_pp=-5, inflation_pp=2)})
        return simulate(INITIAL, parameters, exogenous, NEUTRAL, years=60, bridge_years=0)

    def test_long_run_without_fiscal_reaction_warns_on_debt(self) -> None:
        """Sin regla fiscal la deuda sale de la banda: debe verse, no ocultarse."""
        trajectory = self.long_run(P)
        codes = {w.code for w in trajectory.warnings}
        self.assertNotIn("oscilacion", codes)
        self.assertIn("deuda", codes)
        self.assertGreater(trajectory.final.values["debt_gdp_pct"], 180.0)

    def test_extreme_shock_warns_without_clipping(self) -> None:
        other = run(exogenous=EXO.with_shocks({"2030": Shock(demand_pp=-45)}))
        self.assertLess(difference(other, "output_gap_pct", "2030"), -30.0)
        self.assertIn("paro", {w.code for w in other.warnings})
        self.assertGreater(other.record("2030").values["unemployment_pct"], 30.0)  # no se recorta

    def test_oscillation_detector_fires_on_explosive_quiet_path(self) -> None:
        def fake(period: int, gap: float):
            return SimpleNamespace(period=str(period), policy={}, exogenous=SimpleNamespace(shock=Shock()),
                                   values={**BASE.records[0].values, "output_gap_pct": gap})

        path = [fake(k, g) for k, g in enumerate((0.0, 0.1, -0.3, 0.6, -1.2))]
        codes = {w.code for w in run_warnings(path[-1], path[:-1], INITIAL, disturbed=False)}
        self.assertIn("oscilacion", codes)

    def test_identical_runs_and_outputs(self) -> None:
        again = run()
        self.assertEqual([r.state for r in again.records], [r.state for r in BASE.records])
        self.assertEqual(results_csv(again), results_csv(BASE))
        self.assertEqual(manifest(again, EXO, NEUTRAL), manifest(BASE, EXO, NEUTRAL))

    def test_every_indicator_has_a_unit(self) -> None:
        self.assertEqual(set(UNITS), set(BASE.records[0].values))

    def test_written_outputs_match(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            write_trajectory(Path(folder), BASE, EXO, NEUTRAL)
            self.assertEqual((Path(folder) / "results.csv").read_text(encoding="utf-8"), results_csv(BASE))

    def test_delivered_results_are_reproducible(self) -> None:
        stored = ROOT / "resultados" / "motor_0.6.0" / "tecnico_v1" / "results.csv"
        if not stored.is_file():
            self.skipTest("no hay resultados guardados")

        def rows(text: str) -> list[list[str]]:
            return [line.split(",") for line in text.splitlines()]

        self.assertEqual(rows(stored.read_text(encoding="utf-8")), rows(results_csv(BASE)))

    def test_motor_is_deterministic_and_stdlib_only(self) -> None:
        for path in (ROOT / "motor").glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    modules = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    modules = [node.module or ""]
                else:
                    continue
                for module in modules:
                    root = module.split(".")[0]
                    self.assertNotIn(root, {"random", "time", "datetime", "secrets"}, path.name)
                    self.assertIn(root, {*sys.stdlib_module_names, "nucleo_contable"}, path.name)


class Sensitivity(unittest.TestCase):
    def test_main_parameters_move_results_in_the_expected_direction(self) -> None:
        rows = {r.case: r.outcomes for r in one_at_a_time(
            INITIAL, P, EXO, NEUTRAL, ("g_A", "u_n", "pi_obj", "sigma_d", "elas_lr"))}
        self.assertGreater(rows["g_A:alto"]["gdp_real_meur_2025"], rows["g_A:bajo"]["gdp_real_meur_2025"])
        self.assertGreater(rows["u_n:alto"]["unemployment_pct"], rows["u_n:bajo"]["unemployment_pct"])
        self.assertGreater(rows["sigma_d:alto"]["debt_gdp_pct"], rows["sigma_d:bajo"]["debt_gdp_pct"])
        self.assertLess(rows["elas_lr:alto"]["debt_gdp_pct"], rows["elas_lr:bajo"]["debt_gdp_pct"])

    def test_full_sweep_runs_and_only_extremes_fail(self) -> None:
        rows = run_all(INITIAL, P, EXO, NEUTRAL)
        self.assertEqual([r.case for r in rows if r.outcomes is None and r.group != "extremo"], [])
        for row in rows:
            self.assertTrue(row.viability)
            if row.outcomes is None:
                self.assertTrue(row.error)
        self.assertGreater(len(rows), 2 * len(P.specs))


if __name__ == "__main__":
    unittest.main()
