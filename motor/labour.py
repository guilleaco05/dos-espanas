"""Mercado laboral (spec 3.5): ley de Okun con retorno al paro estructural."""

from __future__ import annotations

from nucleo_contable.schema import ValidationError, require_positive


def unemployment_rate(
    previous_pct: float, *, gdp_growth_log: float, potential_growth_log: float,
    structural_pct: float, beta_u: float, kappa: float, previous_real_wage_gap_pp: float = 0.0,
    eps_uw: float = 0.0, shock_pp: float = 0.0,
) -> float:
    """u = u[t-1] - beta_u*100*(dln Y - dln Y*) - kappa*(u[t-1] - u_n)
           + eps_uw * (crecimiento de W/Pd - g_A)[t-1] + shock_u."""
    value = (previous_pct - beta_u * 100.0 * (gdp_growth_log - potential_growth_log)
             - kappa * (previous_pct - structural_pct) + eps_uw * previous_real_wage_gap_pp + shock_pp)
    if not 0.0 <= value < 100.0:
        raise ValidationError(f"paro imposible: {value:.2f} % (no se recorta)")
    return value


def employment(labour_force_ths: float, unemployment_pct: float) -> float:
    return require_positive(labour_force_ths, "labour_force") * (1.0 - unemployment_pct / 100.0)


def productivity_per_hour_eur(gdp_meur: float, employment_ths: float, hours: float) -> float:
    """Y/(E*h) en euros de 2025 por hora. Mezcla EPA y horas de C. Nacional: indice interno."""
    return gdp_meur * 1e6 / (require_positive(employment_ths, "employment") * 1e3 * require_positive(hours, "hours"))
