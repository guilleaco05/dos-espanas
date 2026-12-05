"""Deficit, saldo primario, intereses y deuda (spec-0.2, secciones 3.7 y 3.10).

Signo: saldo > 0 es superavit (B9); saldo < 0 es deficit. Intereses sobre la deuda
del anio anterior. El ajuste deficit-deuda (SFA) entra en millones de euros.
"""

from __future__ import annotations

from dataclasses import dataclass

from .fiscal import ExpenditureLines, RevenueLines
from .schema import require_non_negative, require_number, require_positive


def balance(total_revenue: float, total_expenditure: float) -> float:
    return require_number(total_revenue, "total_revenue") - require_number(total_expenditure, "total_expenditure")


def primary_balance(overall_balance: float, interest: float) -> float:
    return require_number(overall_balance, "overall_balance") + require_non_negative(interest, "interest")


def interest_payment(rate_pct: float, previous_debt: float) -> float:
    """Int = i/100 * D[t-1], con i en %."""
    return require_number(rate_pct, "rate_pct") / 100.0 * require_non_negative(previous_debt, "previous_debt")


def implicit_rate_pct(interest: float, previous_debt: float) -> float:
    return 100.0 * require_non_negative(interest, "interest") / require_positive(previous_debt, "previous_debt")


def sfa_from_pct(sfa_pct: float, nominal_gdp: float) -> float:
    """SFA en millones de euros a partir de un porcentaje del PIB nominal."""
    return require_number(sfa_pct, "sfa_pct") / 100.0 * require_positive(nominal_gdp, "nominal_gdp")


def debt_at_end(previous_debt: float, overall_balance: float, sfa_meur: float) -> float:
    """D[t] = D[t-1] - saldo + SFA."""
    return (
        require_non_negative(previous_debt, "previous_debt")
        - require_number(overall_balance, "overall_balance")
        + require_number(sfa_meur, "sfa_meur")
    )


def observed_sfa(debt: float, previous_debt: float, overall_balance: float) -> float:
    """Ajuste que reconcilia dos stocks publicados con el saldo. Es un residuo."""
    return (
        require_non_negative(debt, "debt")
        - require_non_negative(previous_debt, "previous_debt")
        + require_number(overall_balance, "overall_balance")
    )


def ratio_to_gdp_pct(amount: float, nominal_gdp: float) -> float:
    return 100.0 * require_number(amount, "amount") / require_positive(nominal_gdp, "nominal_gdp")


@dataclass(frozen=True)
class PublicAccountsClose:
    total_revenue: float
    total_expenditure: float
    interest: float
    balance: float
    primary_balance: float
    previous_debt: float
    sfa: float
    debt: float
    nominal_gdp: float

    def pct_of_gdp(self, field_name: str) -> float:
        return ratio_to_gdp_pct(getattr(self, field_name), self.nominal_gdp)


def close_public_accounts(
    revenue: RevenueLines,
    expenditure: ExpenditureLines,
    *,
    previous_debt: float,
    sfa_meur: float,
    nominal_gdp: float,
) -> PublicAccountsClose:
    overall = balance(revenue.total, expenditure.total)
    return PublicAccountsClose(
        total_revenue=revenue.total,
        total_expenditure=expenditure.total,
        interest=expenditure.interest,
        balance=overall,
        primary_balance=primary_balance(overall, expenditure.interest),
        previous_debt=previous_debt,
        sfa=sfa_meur,
        debt=debt_at_end(previous_debt, overall, sfa_meur),
        nominal_gdp=require_positive(nominal_gdp, "nominal_gdp"),
    )
