"""Ingresos y gastos publicos: composicion y funciones estaticas.

Especificacion spec-0.2, secciones 3.9 y 3.10, SIN instrumentos de politica.
Bases, precios, potencial y paro son entradas. No hay parametros por defecto.

Pensiones: modulo aplazado. Todo D62PAY (pensiones incluidas) es un unico
agregado `social_benefits`. COFOG no interviene.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, fields

from .schema import (
    MissingValueError,
    ValidationError,
    require_non_negative,
    require_number,
    require_positive,
)


@dataclass(frozen=True)
class RevenueLines:
    """Ingresos de las AAPP por partidas, millones de euros corrientes."""

    vat: float  # D211
    household_income_tax: float  # D51A_C1
    corporate_tax: float  # D51B_C2
    social_contributions: float  # D61
    other: float  # residuo puente

    def __post_init__(self) -> None:
        for item in fields(self):
            check = require_number if item.name == "other" else require_non_negative
            check(getattr(self, item.name), f"ingresos.{item.name}")

    @property
    def total(self) -> float:
        return sum(getattr(self, item.name) for item in fields(self))


@dataclass(frozen=True)
class ExpenditureLines:
    """Gastos de las AAPP por partidas, millones de euros corrientes."""

    government_consumption: float  # P3_S13
    government_investment: float  # P51G
    social_benefits: float  # D62PAY, pensiones incluidas
    subsidies: float  # D3PAY
    interest: float  # D41PAY
    other: float  # residuo puente
    extraordinary: float  # GEXT: 0 explicito si no hay gasto extraordinario declarado

    def __post_init__(self) -> None:
        for item in fields(self):
            check = require_number if item.name in ("other", "extraordinary") else require_non_negative
            check(getattr(self, item.name), f"gastos.{item.name}")

    @property
    def total(self) -> float:
        return sum(getattr(self, item.name) for item in fields(self))

    @property
    def primary(self) -> float:
        return self.total - self.interest


def residual_line(published_total: float, *known_lines: float) -> float:
    """Resto = total publicado - partidas conocidas."""
    total = require_number(published_total, "published_total")
    return total - sum(require_number(v, "partida") for v in known_lines)


# --- ingresos -------------------------------------------------------------------
@dataclass(frozen=True)
class RevenueBases:
    """Base macroeconomica de cada partida, millones de euros corrientes."""

    vat: float  # Pd*N*C: consumo sin la cuna de IVA
    household_income_tax: float  # remuneracion + prestaciones
    corporate_tax: float  # PIB_d
    social_contributions: float  # remuneracion
    other: float  # PIB_d

    def __post_init__(self) -> None:
        for item in fields(self):
            require_positive(getattr(self, item.name), f"base.{item.name}")


def revenue_bases(
    *,
    pd: float,
    energy_wedge: float,
    real_consumption: float,
    compensation: float,
    social_benefits: float,
    gdp_ex_vat_wedge: float,
) -> RevenueBases:
    return RevenueBases(
        vat=require_positive(pd, "pd")
        * require_positive(energy_wedge, "energy_wedge")
        * require_positive(real_consumption, "real_consumption"),
        household_income_tax=require_non_negative(compensation, "compensation")
        + require_non_negative(social_benefits, "social_benefits"),
        corporate_tax=gdp_ex_vat_wedge,
        social_contributions=compensation,
        other=gdp_ex_vat_wedge,
    )


def revenue_level(reference_revenue: float, base: float, reference_base: float, elasticity: float) -> float:
    """R0 = R_ref * (B / B_ref) ** elasticidad. En niveles: no depende de la senda."""
    ratio = require_positive(base, "base") / require_positive(reference_base, "reference_base")
    return require_non_negative(reference_revenue, "reference_revenue") * ratio ** require_number(
        elasticity, "elasticity"
    )


def revenue_from_bases(
    reference: RevenueLines,
    reference_bases: RevenueBases,
    bases: RevenueBases,
    elasticities: Mapping[str, float],
) -> RevenueLines:
    """Aplica `revenue_level` a las cinco partidas. Exige las cinco elasticidades."""
    names = [item.name for item in fields(RevenueLines)]
    missing = [n for n in names if elasticities.get(n) is None]
    if missing:
        raise MissingValueError(f"faltan elasticidades: {missing}")
    unknown = sorted(set(elasticities) - set(names))
    if unknown:
        raise ValidationError(f"elasticidades desconocidas: {unknown}")
    return RevenueLines(**{
        n: revenue_level(getattr(reference, n), getattr(bases, n), getattr(reference_bases, n), elasticities[n])
        for n in names
    })


# --- gastos ---------------------------------------------------------------------
@dataclass(frozen=True)
class SpendingRatios:
    """Ratios calibrados sobre el potencial del anio de referencia (fracciones)."""

    government_consumption: float  # s_G: volumen / Y*
    government_investment: float  # s_IG: volumen / Y*
    social_benefits: float  # s_ben: nivel / (Pd*Y*)
    subsidies: float  # s_sub
    other: float  # s_resto

    def __post_init__(self) -> None:
        for item in fields(self):
            check = require_number if item.name == "other" else require_non_negative
            check(getattr(self, item.name), f"ratio.{item.name}")


def potential_from_gap(real_gdp: float, output_gap_fraction: float) -> float:
    """Y* = Y / (1 + x), con x en FRACCION. La brecha es un supuesto de entrada."""
    gap = require_number(output_gap_fraction, "output_gap_fraction")
    if not -0.5 < gap < 0.5:
        raise ValidationError(f"output_gap_fraction={gap}: se espera una fraccion, no un porcentaje")
    return require_positive(real_gdp, "real_gdp") / (1.0 + gap)


def calibrate_spending_ratios(
    reference: ExpenditureLines, *, reference_pd: float, reference_potential: float
) -> SpendingRatios:
    """Cada ratio se calibra sobre la misma variable que usa su funcion."""
    real_potential = require_positive(reference_potential, "reference_potential")
    pd = require_positive(reference_pd, "reference_pd")
    nominal_potential = pd * real_potential
    return SpendingRatios(
        government_consumption=reference.government_consumption / pd / real_potential,
        government_investment=reference.government_investment / pd / real_potential,
        social_benefits=reference.social_benefits / nominal_potential,
        subsidies=reference.subsidies / nominal_potential,
        other=reference.other / nominal_potential,
    )


def cyclical_benefit_factor(
    *, unemployment_pct: float, reference_unemployment_pct: float, theta_ben: float
) -> float:
    """1 + theta_ben*(u - u_ref)/100, con theta_ben en % del gasto por pp de paro."""
    difference_pp = require_non_negative(unemployment_pct, "unemployment_pct") - require_non_negative(
        reference_unemployment_pct, "reference_unemployment_pct"
    )
    factor = 1.0 + require_number(theta_ben, "theta_ben") * difference_pp / 100.0
    if factor <= 0:
        raise ValidationError(f"factor ciclico no positivo ({factor})")
    return factor


def extraordinary_spending(gext_pct: float, gdp_ex_vat_wedge: float) -> float:
    """GEXT = gext_pct/100 * PIB_d (gext_pct en % del PIB)."""
    return require_number(gext_pct, "gext_pct") / 100.0 * require_positive(gdp_ex_vat_wedge, "gdp_ex_vat_wedge")


def expenditure_from_ratios(
    ratios: SpendingRatios,
    *,
    pd: float,
    potential: float,
    unemployment_pct: float,
    reference_unemployment_pct: float,
    theta_ben: float,
    interest: float,
    extraordinary: float,
) -> ExpenditureLines:
    """Lineas de gasto nominales ligadas al potencial; intereses como entrada."""
    nominal_potential = require_positive(pd, "pd") * require_positive(potential, "potential")
    factor = cyclical_benefit_factor(
        unemployment_pct=unemployment_pct,
        reference_unemployment_pct=reference_unemployment_pct,
        theta_ben=theta_ben,
    )
    return ExpenditureLines(
        government_consumption=ratios.government_consumption * nominal_potential,
        government_investment=ratios.government_investment * nominal_potential,
        social_benefits=ratios.social_benefits * nominal_potential * factor,
        subsidies=ratios.subsidies * nominal_potential,
        interest=interest,
        other=ratios.other * nominal_potential,
        extraordinary=extraordinary,
    )
