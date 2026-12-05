"""Oferta: poblacion activa, PIB potencial, productividad y capital (spec 3.2, 3.3).

Funciones puras. El potencial de t solo usa capital de t-1 (privado) y t-2
(publico), por lo que no depende de la inversion del propio anio.
"""

from __future__ import annotations

import math

from nucleo_contable.schema import require_non_negative, require_positive


def labour_force(exogenous_ths: float, *, previous_income_tax_policy_pp: float, eps_l: float,
                 shock_fraction: float = 0.0) -> float:
    """LF = LF_exo * (1 - eps_L * z_irpf_ef[t-1]/100) * (1 + shock_LF)."""
    return require_positive(exogenous_ths, "labour_force_exo") * (
        1.0 - eps_l * previous_income_tax_policy_pp / 100.0) * (1.0 + shock_fraction)


def potential_hours(labour_force_ths: float, structural_unemployment_pct: float, hours: float) -> float:
    """H* = LF * (1 - u_n/100) * h."""
    return require_positive(labour_force_ths, "labour_force") * (
        1.0 - structural_unemployment_pct / 100.0) * require_positive(hours, "hours_per_worker")


def log_efficiency(previous: float, *, g_a: float, shock_log: float = 0.0, scar_log: float = 0.0) -> float:
    """ln A[t] = ln A[t-1] + g_A + shock_A - cicatriz."""
    return previous + g_a + shock_log - scar_log


def scar(demand_shock_pp: float, permanent_fraction: float) -> float:
    """cicatriz = fraccion_permanente * max(0, -shock_D) / 100."""
    return permanent_fraction * max(0.0, -demand_shock_pp) / 100.0


def potential_output(
    log_a: float, hours_potential: float, *,
    public_capital_t2: float, public_reference_t2: float,
    private_capital_t1: float, private_reference_t1: float,
    alpha_g: float, alpha_p: float,
) -> float:
    """ln Y* = ln A + ln H* + a_g ln(KG/KGb)[t-2] + a_p ln(KP/KPb)[t-1]."""
    return math.exp(
        log_a + math.log(hours_potential)
        + alpha_g * math.log(require_positive(public_capital_t2, "KG") / require_positive(public_reference_t2, "KGb"))
        + alpha_p * math.log(require_positive(private_capital_t1, "KP") / require_positive(private_reference_t1, "KPb")))


def accumulate_capital(previous: float, investment: float, depreciation: float) -> float:
    """K[t] = (1 - delta) * K[t-1] + I[t] (inventario permanente)."""
    return (1.0 - depreciation) * require_positive(previous, "capital") + require_non_negative(investment, "inversion")
