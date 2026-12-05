"""Identidades contables sobre un estado observado.

`independent=True`: contrasta cifras publicadas por separado y podria fallar por
los datos. `independent=False`: se cumple por construccion (hay un residuo en la
identidad); solo detecta errores de programacion y no valida los datos.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .accounts import BASE_PRICES_2025, disposable_income, nominal_accounts
from .debt import close_public_accounts
from .init_state import AccountingState
from .schema import ENGINE_TOLERANCE_MEUR, SOURCE_TOLERANCE_MEUR, IdentityError, require_number


@dataclass(frozen=True)
class CheckResult:
    name: str
    computed: float
    expected: float
    tolerance: float
    independent: bool

    @property
    def residual(self) -> float:
        return self.computed - self.expected

    @property
    def passed(self) -> bool:
        return abs(self.residual) <= self.tolerance


def check_equal(name: str, computed: float, expected: float, tolerance: float, *, independent: bool) -> CheckResult:
    return CheckResult(
        name, require_number(computed, f"{name}.computed"), require_number(expected, f"{name}.expected"),
        tolerance, independent)


def require_all(results: Iterable[CheckResult]) -> None:
    failed = [r for r in results if not r.passed]
    if failed:
        detail = "; ".join(f"{r.name}: residuo {r.residual:.4f} (tolerancia {r.tolerance})" for r in failed)
        raise IdentityError(detail)


def run_state_checks(state: AccountingState) -> tuple[CheckResult, ...]:
    o = state.observed
    close = close_public_accounts(
        state.revenue, state.expenditure, previous_debt=state.previous_debt.value,
        sfa_meur=state.derived_value("debt_stock_flow_adjustment_meur"), nominal_gdp=o("gdp_nominal_meur"))
    nominal = nominal_accounts(
        o("gdp_nominal_meur"), state.demand, BASE_PRICES_2025, volume_tolerance=SOURCE_TOLERANCE_MEUR)
    income = disposable_income(
        compensation=o("compensation_employees_meur"), social_benefits=o("gov_social_benefits_meur"),
        household_income_tax=o("gov_pit_meur"), social_contributions=o("gov_social_contributions_meur"),
        other_income=state.derived_value("household_other_income_meur"))
    source, engine = SOURCE_TOLERANCE_MEUR, ENGINE_TOLERANCE_MEUR
    return (
        check_equal("pib_demanda_vs_publicado", state.demand.gdp, o("gdp_nominal_meur"), source, independent=True),
        check_equal("consumo_final_vs_hogares_mas_aapp", o("household_consumption_nominal_meur")
                    + o("gov_consumption_nominal_meur"), o("final_consumption_nominal_meur"), source, independent=True),
        check_equal("saldo_ingresos_menos_gastos_vs_b9", close.balance, o("gov_net_lending_meur"), source,
                    independent=True),
        check_equal("ingresos_partidas_vs_total", state.revenue.total, o("gov_revenue_meur"), engine,
                    independent=False),
        check_equal("gastos_partidas_vs_total", state.expenditure.total, o("gov_expenditure_meur"), engine,
                    independent=False),
        check_equal("saldo_primario_vs_saldo_mas_intereses", close.primary_balance,
                    close.balance + o("gov_interest_meur"), engine, independent=False),
        check_equal("deuda_reconstruida_vs_publicada", close.debt, o("gov_debt_meur"), source, independent=False),
        check_equal("renta_hogares_partidas_vs_total", income, o("household_disposable_income_meur"), engine,
                    independent=False),
        check_equal("pib_nominal_a_precios_base", nominal.gdp, o("gdp_nominal_meur"), engine, independent=False),
    )
