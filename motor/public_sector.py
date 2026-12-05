"""Sector publico y financiacion (spec 3.7, 3.9, 3.10).

Reutiliza las funciones de `nucleo_contable.fiscal` y `.debt`; aqui solo se
anaden los terminos de politica `z` y la ecuacion de tipos. Nada de esto usa
PIB_nom del anio salvo el ajuste deficit-deuda, que se calcula al final.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import fields, replace

from nucleo_contable.fiscal import (
    ExpenditureLines,
    RevenueBases,
    RevenueLines,
    SpendingRatios,
    expenditure_from_ratios,
    extraordinary_spending,
    revenue_from_bases,
    revenue_level,
)

from .inputs import ModelParameters

#: Instrumento fiscal -> partida de ingresos a la que se suma la recaudacion ex ante.
_REVENUE_POLICY = {"vat": "iva", "household_income_tax": "irpf", "corporate_tax": "is"}


def elasticities(p: ModelParameters) -> dict[str, float]:
    return {"vat": p["elas_iva"], "household_income_tax": p["elas_irpf"], "corporate_tax": p["elas_is"],
            "social_contributions": p["elas_cotiz"], "other": p["elas_resto"]}


def long_rate_pct(
    *, reference_rate_pct: float, external_change_pp: float, previous_debt_ratio_pct: float,
    reference_debt_ratio_pct: float, sigma_d: float, spread_shock_pp: float = 0.0,
) -> float:
    """r10 = r10_2025 + dr_ext + sigma_d*(d[t-1] - d_2025) + shock_spread."""
    return (reference_rate_pct + external_change_pp
            + sigma_d * (previous_debt_ratio_pct - reference_debt_ratio_pct) + spread_shock_pp)


def implicit_rate_pct(previous_pct: float, market_rate_pct: float, mu: float) -> float:
    """i = i[t-1] + mu*(r10 - i[t-1]): el coste medio se ajusta al renovarse la deuda."""
    return previous_pct + mu * (market_rate_pct - previous_pct)


def policy_ratios(ratios: SpendingRatios, policy: Mapping[str, float]) -> SpendingRatios:
    """z_g y z_ig se suman a las razones, en pp del potencial."""
    return replace(
        ratios,
        government_consumption=ratios.government_consumption + policy["g"] / 100.0,
        government_investment=ratios.government_investment + policy["ig"] / 100.0)


def spending(
    ratios: SpendingRatios, p: ModelParameters, *, policy: Mapping[str, float], pd: float, potential: float,
    unemployment_pct: float, reference_unemployment_pct: float, interest: float,
    extraordinary_pct: float, gdp_ex_vat_wedge: float,
) -> ExpenditureLines:
    return expenditure_from_ratios(
        policy_ratios(ratios, policy), pd=pd, potential=potential, unemployment_pct=unemployment_pct,
        reference_unemployment_pct=reference_unemployment_pct, theta_ben=p["theta_ben"], interest=interest,
        extraordinary=extraordinary_spending(extraordinary_pct, gdp_ex_vat_wedge))


def trend_reference(
    reference: RevenueLines, reference_bases: RevenueBases, trend_index: float, elas_lr: float,
) -> tuple[RevenueLines, RevenueBases]:
    """Recaudacion y bases de tendencia, con T = Pd*Y* / Y*_ref.

    Con elas_lr = 1 una base que crece como la tendencia nominal mantiene el ratio.
    La elasticidad de cada impuesto solo actua sobre la desviacion de la tendencia.
    """
    names = [item.name for item in fields(RevenueLines)]
    return (
        RevenueLines(**{n: getattr(reference, n) * trend_index ** elas_lr for n in names}),
        RevenueBases(**{n: getattr(reference_bases, n) * trend_index for n in names}))


def household_taxes(
    reference: RevenueLines, reference_bases: RevenueBases, p: ModelParameters, *,
    compensation: float, social_benefits: float, policy: Mapping[str, float], gdp_ex_vat_wedge: float,
    trend_index: float,
) -> tuple[float, float]:
    """(IRPF, cotizaciones). Sus bases no usan PIB_nom."""
    trend, trend_bases = trend_reference(reference, reference_bases, trend_index, p["elas_lr"])
    income_tax = revenue_level(
        trend.household_income_tax, compensation + social_benefits,
        trend_bases.household_income_tax, p["elas_irpf"]) + policy["irpf"] / 100.0 * gdp_ex_vat_wedge
    contributions = revenue_level(
        trend.social_contributions, compensation, trend_bases.social_contributions, p["elas_cotiz"])
    return income_tax, contributions


def corporate_tax_offset(
    reference: RevenueLines, reference_bases: RevenueBases, p: ModelParameters, *,
    gdp_ex_vat_wedge: float, vat_margin_burden: float, trend_index: float,
) -> float:
    """Sociedades que no se ingresa porque el IVA absorbido reduce el beneficio."""
    trend, trend_bases = trend_reference(reference, reference_bases, trend_index, p["elas_lr"])

    def level(base: float) -> float:
        return revenue_level(trend.corporate_tax, base, trend_bases.corporate_tax, p["elas_is"])

    return level(gdp_ex_vat_wedge) - level(gdp_ex_vat_wedge - vat_margin_burden)


def revenue(
    reference: RevenueLines, reference_bases: RevenueBases, bases: RevenueBases, p: ModelParameters, *,
    policy: Mapping[str, float], gdp_ex_vat_wedge: float, trend_index: float, vat_margin_burden: float = 0.0,
) -> RevenueLines:
    """Ingreso_k = R_ref * T^elas_lr * (B_k / (B_ref*T))^elas_k + z_k/100 * PIB_d.

    La base de Sociedades descuenta el IVA absorbido por margenes.
    """
    trend, trend_bases = trend_reference(reference, reference_bases, trend_index, p["elas_lr"])
    adjusted = replace(bases, corporate_tax=bases.corporate_tax - vat_margin_burden)
    base = revenue_from_bases(trend, trend_bases, adjusted, elasticities(p))
    return replace(base, **{
        line: getattr(base, line) + policy[name] / 100.0 * gdp_ex_vat_wedge
        for line, name in _REVENUE_POLICY.items()})
