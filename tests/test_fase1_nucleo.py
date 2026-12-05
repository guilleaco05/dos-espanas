"""Fase 1: pruebas sobre las funciones reales de `nucleo_contable`.

Los valores de parametros (elasticidades, theta_ben) que aparecen aqui son
entradas arbitrarias de prueba, no valores calibrados ni aprobados.

Uso:  python -m unittest discover -s tests -v
"""

from __future__ import annotations

import ast
import dataclasses
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nucleo_contable import accounts, checks, debt, fiscal, init_state, schema  # noqa: E402

PANEL = init_state.load_panel()
STATE = init_state.load_state_2025()
HISTORY = {y: init_state.build_accounting_state(PANEL, y) for y in range(1996, 2026)}
GDP = STATE.observed("gdp_nominal_meur")


def nominal(prices: accounts.Prices, volumes: accounts.DemandVolumes = STATE.demand) -> accounts.NominalAccounts:
    return accounts.nominal_accounts(GDP, volumes, prices, volume_tolerance=schema.SOURCE_TOLERANCE_MEUR)


class State2025(unittest.TestCase):
    def test_closing_figures(self) -> None:
        self.assertEqual(STATE.year, 2025)
        self.assertAlmostEqual(STATE.demand.gdp, 1690012, delta=0.11)
        self.assertAlmostEqual(STATE.revenue.total, 725655, delta=0.01)
        self.assertAlmostEqual(STATE.expenditure.total, 766296, delta=0.01)
        self.assertAlmostEqual(STATE.observed("gov_debt_meur"), 1698355, delta=0.5)
        self.assertAlmostEqual(STATE.derived_value("inventories_meur"), 13118, delta=0.5)
        self.assertAlmostEqual(STATE.derived_value("private_investment_meur"), 303705, delta=0.5)
        self.assertAlmostEqual(STATE.derived_value("revenue_other_meur"), 172974, delta=0.5)
        self.assertAlmostEqual(STATE.derived_value("expenditure_other_meur"), 44883, delta=0.5)
        self.assertAlmostEqual(STATE.derived_value("debt_stock_flow_adjustment_meur"), 37136, delta=0.5)
        self.assertAlmostEqual(STATE.derived_value("implicit_interest_rate_pct"), 2.494912, places=5)

    def test_every_observation_is_traceable(self) -> None:
        for item in [*STATE.observations.values(), STATE.previous_debt]:
            p = item.provenance
            self.assertTrue(all([p.organisation, p.url.startswith("https://"), p.raw_file, p.sha256,
                                 p.downloaded_utc, item.unit, item.method_code, item.definition]), item.variable_id)
            self.assertIsNone(p.publication_date)  # no capturada: declarada como ausente
            self.assertIn(item.data_status, {"provisional", "sin_marca"})
        self.assertEqual(STATE.observations["gdp_nominal_meur"].data_status, "provisional")

    def test_no_dynamic_capital_pension_or_cofog_variables(self) -> None:
        names = [*STATE.observations, *STATE.derived]
        for fragment in ("cofog", "pension", "old_age", "house_price", "housing", "capital_stock", "population", "hicp", "rate_10y"):
            self.assertFalse([n for n in names if fragment in n], fragment)

    def test_state_is_immutable(self) -> None:
        with self.assertRaises(TypeError):
            STATE.observations["gdp_nominal_meur"] = None  # type: ignore[index]
        with self.assertRaises(dataclasses.FrozenInstanceError):
            STATE.revenue.vat = 0.0  # type: ignore[misc]

    def test_loading_is_reproducible(self) -> None:
        again = init_state.load_state_2025()
        self.assertEqual((again.demand, again.revenue, again.expenditure),
                         (STATE.demand, STATE.revenue, STATE.expenditure))


class Identities(unittest.TestCase):
    def test_all_identities_1996_2025(self) -> None:
        for year, state in HISTORY.items():
            with self.subTest(year=year):
                checks.require_all(checks.run_state_checks(state))

    def test_three_checks_are_declared_independent(self) -> None:
        independent = [r.name for r in checks.run_state_checks(STATE) if r.independent]
        self.assertEqual(independent, ["pib_demanda_vs_publicado", "consumo_final_vs_hogares_mas_aapp",
                                       "saldo_ingresos_menos_gastos_vs_b9"])

    def test_independent_checks_detect_corrupted_data(self) -> None:
        broken = dict(STATE.observations)
        for name in ("gdp_nominal_meur", "final_consumption_nominal_meur", "gov_net_lending_meur"):
            broken[name] = dataclasses.replace(broken[name], value=broken[name].value + 5)
        state = dataclasses.replace(STATE, observations=broken)
        # PIB publicado alterado: tambien fallan las cuentas nominales que lo usan.
        with self.assertRaises(schema.IdentityError):
            checks.run_state_checks(state)

    def test_require_all_names_the_failed_identity(self) -> None:
        bad = checks.check_equal("prueba", 10.0, 9.0, 0.01, independent=True)
        with self.assertRaisesRegex(schema.IdentityError, "prueba"):
            checks.require_all([bad])

    def test_debt_without_observed_adjustment_does_not_match(self) -> None:
        rebuilt = debt.debt_at_end(STATE.previous_debt.value, STATE.observed("gov_net_lending_meur"), 0.0)
        self.assertAlmostEqual(STATE.observed("gov_debt_meur") - rebuilt, 37136, delta=0.5)


class GdpAndPrices(unittest.TestCase):
    def test_base_prices_reproduce_every_component(self) -> None:
        result = nominal(accounts.BASE_PRICES_2025)
        self.assertEqual(result.gdp, GDP)
        self.assertEqual(result.gdp_deflator, 1.0)
        for item in dataclasses.fields(accounts.DemandVolumes):
            self.assertEqual(getattr(result, item.name), getattr(STATE.demand, item.name), item.name)

    def test_two_nominal_gdp_expressions_agree(self) -> None:
        for pd, v, n in [(1.1, 1.018, 1.03), (0.97, 0.99, 0.95), (1.0, 1.0, 1.2)]:
            result = nominal(accounts.Prices(pd, v, n))
            self.assertAlmostEqual(result.gdp_by_demand, result.gdp, delta=0.11 * pd)

    def test_vat_wedge_only_revalues_household_consumption(self) -> None:
        base, wedge = nominal(accounts.BASE_PRICES_2025), nominal(accounts.Prices(1.0, 1.0127, 1.0))
        for name in ("government_consumption", "private_investment", "government_investment",
                     "inventories", "exports", "imports", "gdp_ex_vat_wedge"):
            self.assertEqual(getattr(base, name), getattr(wedge, name), name)
        self.assertAlmostEqual(wedge.gdp - base.gdp, 0.0127 * STATE.demand.household_consumption, places=6)

    def test_energy_wedge_cancels_in_gdp(self) -> None:
        result = nominal(accounts.Prices(1.0, 1.0, 1.05))
        self.assertEqual(result.gdp, GDP)
        self.assertAlmostEqual(result.imports - STATE.demand.imports,
                               result.household_consumption - STATE.demand.household_consumption, places=6)

    def test_volume_identity_violation_raises(self) -> None:
        broken = dataclasses.replace(STATE.demand, exports=STATE.demand.exports + 1)
        with self.assertRaises(schema.IdentityError):
            nominal(accounts.BASE_PRICES_2025, broken)

    def test_invalid_prices_and_volumes_rejected(self) -> None:
        for bad in (0.0, -1.0, float("nan"), None):
            with self.assertRaises(schema.ValidationError):
                accounts.Prices(bad, 1.0, 1.0)
        with self.assertRaises(schema.ValidationError):
            dataclasses.replace(STATE.demand, imports=-1.0)
        self.assertEqual(dataclasses.replace(STATE.demand, inventories=-5.0).inventories, -5.0)


class Households(unittest.TestCase):
    def indicator(self, consumption: float, price: float, income: float) -> accounts.OperationalSavingIndicator:
        return accounts.operational_saving_indicator(
            real_consumption=consumption, consumption_price=price, nominal_disposable_income=income)

    def test_2025_indicator_is_provisional_and_not_comparable(self) -> None:
        result = self.indicator(STATE.demand.household_consumption, 1.0,
                                STATE.observed("household_disposable_income_meur"))
        self.assertAlmostEqual(result.operational_saving_indicator_pct, 10.0535, places=4)
        self.assertTrue(result.provisional)
        self.assertFalse(result.comparable_with_official_statistics)
        self.assertIn("no es la tasa de ahorro", result.label)

    def test_flags_cannot_be_switched_off(self) -> None:
        with self.assertRaises(ValueError):
            accounts.OperationalSavingIndicator(10.0, provisional=False)
        with self.assertRaises(ValueError):
            accounts.OperationalSavingIndicator(10.0, comparable_with_official_statistics=True)

    def test_consumption_price_is_applied(self) -> None:
        self.assertAlmostEqual(self.indicator(80.0, 1.25, 125.0).operational_saving_indicator_pct, 20.0)

    def test_zero_income_rejected(self) -> None:
        with self.assertRaises(schema.ValidationError):
            self.indicator(1.0, 1.0, 0.0)


class StaticFiscalFunctions(unittest.TestCase):
    ELASTICITIES = {"vat": 1.4, "household_income_tax": 0.8, "corporate_tax": 2.0,
                    "social_contributions": 0.9, "other": 1.2}

    def bases(self, **change: float) -> fiscal.RevenueBases:
        inputs = {"pd": 1.0, "energy_wedge": 1.0, "real_consumption": STATE.demand.household_consumption,
                  "compensation": STATE.observed("compensation_employees_meur"),
                  "social_benefits": STATE.observed("gov_social_benefits_meur"), "gdp_ex_vat_wedge": GDP}
        return fiscal.revenue_bases(**{**inputs, **change})

    def spending(self, gap: float, unemployment_change: float = 0.0) -> fiscal.ExpenditureLines:
        anchor = init_state.unemployment_anchor(PANEL).value
        potential = fiscal.potential_from_gap(GDP, gap)
        ratios = fiscal.calibrate_spending_ratios(STATE.expenditure, reference_pd=1.0, reference_potential=potential)
        return fiscal.expenditure_from_ratios(
            ratios, pd=1.0, potential=potential, unemployment_pct=anchor + unemployment_change,
            reference_unemployment_pct=anchor, theta_ben=0.8, interest=STATE.expenditure.interest,
            extraordinary=0.0)

    def test_revenue_static_replication(self) -> None:
        result = fiscal.revenue_from_bases(STATE.revenue, self.bases(), self.bases(), self.ELASTICITIES)
        self.assertEqual(result, STATE.revenue)

    def test_spending_static_replication_for_any_gap(self) -> None:
        for gap in (-0.01, 0.0, 0.02):
            result = self.spending(gap)
            for item in dataclasses.fields(fiscal.ExpenditureLines):
                self.assertAlmostEqual(getattr(result, item.name), getattr(STATE.expenditure, item.name),
                                       delta=0.01, msg=f"{item.name} x={gap}")

    def test_unemployment_only_moves_benefits(self) -> None:
        base, higher = self.spending(0.0), self.spending(0.0, 1.0)
        self.assertAlmostEqual(higher.social_benefits, base.social_benefits * 1.008, places=6)
        self.assertEqual(dataclasses.replace(higher, social_benefits=base.social_benefits), base)

    def test_unit_conventions(self) -> None:
        self.assertAlmostEqual(fiscal.potential_from_gap(101.0, 0.01), 100.0)
        with self.assertRaises(schema.ValidationError):
            fiscal.potential_from_gap(101.0, 1.0)  # 1 % escrito como porcentaje
        self.assertAlmostEqual(fiscal.extraordinary_spending(1.0, 2000.0), 20.0)
        self.assertAlmostEqual(debt.sfa_from_pct(-1.0, 2000.0), -20.0)
        self.assertAlmostEqual(debt.interest_payment(2.5, 1000.0), 25.0)

    def test_vat_base_excludes_policy_wedge_and_includes_energy(self) -> None:
        self.assertAlmostEqual(self.bases(energy_wedge=1.1).vat, 1.1 * self.bases().vat)
        self.assertNotIn("vat_wedge", fiscal.revenue_bases.__kwdefaults__ or {})

    def test_revenue_level_is_path_independent(self) -> None:
        up = fiscal.revenue_level(100.0, 110.0, 100.0, 2.0)
        self.assertAlmostEqual(up, 121.0)
        self.assertEqual(fiscal.revenue_level(100.0, 100.0, 100.0, 2.0), 100.0)

    def test_elasticities_are_mandatory_and_closed(self) -> None:
        for bad in ({}, {**self.ELASTICITIES, "vat": None}):
            with self.assertRaises(schema.MissingValueError):
                fiscal.revenue_from_bases(STATE.revenue, self.bases(), self.bases(), bad)
        with self.assertRaises(schema.ValidationError):
            fiscal.revenue_from_bases(STATE.revenue, self.bases(), self.bases(), {**self.ELASTICITIES, "x": 1.0})


class DeficitAndDebt(unittest.TestCase):
    def test_signs(self) -> None:
        deficit = debt.balance(100.0, 110.0)
        self.assertEqual(deficit, -10.0)
        self.assertEqual(debt.primary_balance(deficit, 4.0), -6.0)
        self.assertEqual(debt.debt_at_end(1000.0, deficit, 0.0), 1010.0)
        self.assertEqual(debt.debt_at_end(1000.0, 10.0, 5.0), 995.0)
        self.assertEqual(debt.observed_sfa(995.0, 1000.0, 10.0), 5.0)

    def test_close_2025(self) -> None:
        close = debt.close_public_accounts(
            STATE.revenue, STATE.expenditure, previous_debt=STATE.previous_debt.value,
            sfa_meur=STATE.derived_value("debt_stock_flow_adjustment_meur"), nominal_gdp=GDP)
        self.assertAlmostEqual(close.balance, -40641, delta=0.5)
        self.assertAlmostEqual(close.primary_balance, -209, delta=0.5)
        self.assertAlmostEqual(close.debt, 1698355, delta=0.5)
        self.assertAlmostEqual(close.pct_of_gdp("debt"), 100.4937, places=3)
        self.assertAlmostEqual(close.pct_of_gdp("balance"), -2.4048, places=3)
        self.assertAlmostEqual(STATE.expenditure.primary, STATE.expenditure.total - 40432, delta=0.01)


class MissingAndInvalidValues(unittest.TestCase):
    def test_require_number(self) -> None:
        for bad in (None, "", "  "):
            with self.assertRaises(schema.MissingValueError):
                schema.require_number(bad, "campo")
        for bad in (True, "3", float("inf"), float("nan")):
            with self.assertRaises(schema.ValidationError):
                schema.require_number(bad, "campo")
        self.assertEqual(schema.require_number(0, "campo"), 0.0)

    def test_none_is_rejected_in_real_functions(self) -> None:
        with self.assertRaises(schema.MissingValueError):
            debt.debt_at_end(1.0, 1.0, None)  # type: ignore[arg-type]
        with self.assertRaises(schema.MissingValueError):
            dataclasses.replace(STATE.revenue, vat=None)
        with self.assertRaises(schema.MissingValueError):
            dataclasses.replace(STATE.expenditure, extraordinary=None)

    def test_null_parameter(self) -> None:
        for kind, value in ((schema.ParameterKind.NULL, 3.0), (schema.ParameterKind.HYPOTHESIS, None)):
            with self.assertRaises(schema.MissingValueError):
                schema.Parameter("p", value, "u", kind, "prueba").require()

    def test_blank_panel_cell_is_not_zero(self) -> None:
        with self.assertRaisesRegex(schema.MissingValueError, "cofog_old_age_meur"):
            PANEL.observation("cofog_old_age_meur", 2025)


class ScopeAndReference(unittest.TestCase):
    def test_no_state_after_2025(self) -> None:
        for year in (2026, 2027, 2047):
            with self.assertRaises(schema.OutOfScopeError):
                init_state.build_accounting_state(PANEL, year)
        with self.assertRaises(schema.OutOfScopeError):
            PANEL.observation("population_jan", 2026)  # existe en el panel; fuera de alcance

    def test_altered_core_v2_is_rejected_and_crlf_is_not(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder)
            target = copy / init_state.PANEL_DIR
            shutil.copytree(ROOT / init_state.PANEL_DIR, target)
            wide = target / "core_annual_wide.csv"
            original = wide.read_bytes().replace(b"\r\n", b"\n")
            wide.write_bytes(original.replace(b"\n", b"\r\n"))
            init_state.verify_reference(copy)
            wide.write_bytes(original.replace(b"1690012", b"1690013"))
            with self.assertRaises(schema.ReferenceDataError):
                init_state.verify_reference(copy)

    def test_altered_raw_source_is_rejected(self) -> None:
        item = STATE.observations["gdp_nominal_meur"]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / item.provenance.raw_file
            path.parent.mkdir(parents=True)
            path.write_bytes((ROOT / item.provenance.raw_file).read_bytes() + b" ")
            with self.assertRaises(schema.ReferenceDataError):
                init_state.verify_raw_sources(Path(folder), {"x": item})

    def test_package_has_only_stdlib_imports(self) -> None:
        for path in (ROOT / "nucleo_contable").glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    modules = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    modules = [node.module or ""]
                else:
                    continue
                for module in modules:
                    self.assertIn(module.split(".")[0], sys.stdlib_module_names, f"{path.name}: {module}")

    def test_no_engine_modules(self) -> None:
        present = {p.stem for p in (ROOT / "nucleo_contable").glob("*.py")}
        self.assertEqual(present, {"__init__", "__main__", "accounts", "checks", "debt", "fiscal",
                                   "init_state", "schema"})


if __name__ == "__main__":
    unittest.main()
