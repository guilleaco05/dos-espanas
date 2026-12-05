"""Salarios y precios (spec 1.5 y 3.6, con las correcciones del motor 0.6.0).

Dos anclas distintas que no se deben confundir:
  - `pi_obj` (parametro): inflacion OBJETIVO INTERIOR. Ancla expectativas de salarios y
    precios interiores.
  - `foreign_inflation_pct` (serie exogena): inflacion EXTERIOR de los competidores.
Pueden diferir. Entonces cambia la competitividad Pd/Pf, y `long_run_anchors` declara
hacia donde empuja esa diferencia y por que el modelo no tiene entonces estado estable.

Unidades: las tasas se expresan en %. `g_A` es una tasa LOGARITMICA (ln A crece g_A
al anio), asi que se compone con las tasas porcentuales; no se suma a ellas.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from nucleo_contable.accounts import Prices
from nucleo_contable.schema import ValidationError

from .inputs import ModelParameters


def wage_growth_pct(
    p: ModelParameters, *, previous_cpi_inflation_pct: float, previous_unemployment_pct: float,
) -> float:
    """1 + w = (1 + n) * exp(g_A), con n = iota*pi_cpi[t-1] + (1-iota)*pi_obj - gamma_u*(u[t-1]-u_n)."""
    nominal = (p["iota"] * previous_cpi_inflation_pct + (1.0 - p["iota"]) * p["pi_obj"]
               - p["gamma_u"] * (previous_unemployment_pct - p["u_n"]))
    return 100.0 * ((1.0 + nominal / 100.0) * math.exp(p["g_A"]) - 1.0)


def unit_labour_cost_growth_pct(wage_growth: float, g_a: float) -> float:
    """Salario descontada la eficiencia tendencial, en %: (1 + w) * exp(-g_A) - 1."""
    return 100.0 * ((1.0 + wage_growth / 100.0) * math.exp(-g_a) - 1.0)


def real_wage_gap_pp(wage_growth: float, price_growth: float, g_a: float) -> float:
    """Crecimiento logaritmico de W/Pd menos g_A, en puntos logaritmicos (x100)."""
    return 100.0 * (math.log1p(wage_growth / 100.0) - math.log1p(price_growth / 100.0) - g_a)


def domestic_inflation_pct(
    p: ModelParameters, *, previous_inflation_pct: float, gap: float,
    previous_wage_growth_pct: float, shock_pp: float = 0.0,
) -> float:
    """pic = omega*pic[t-1] + (1-omega)*pi_obj + phi*100*x + psi*(coste laboral unitario[t-1] - pi_obj) + shock."""
    excess = unit_labour_cost_growth_pct(previous_wage_growth_pct, p["g_A"]) - p["pi_obj"]
    return (p["omega"] * previous_inflation_pct + (1.0 - p["omega"]) * p["pi_obj"] + p["phi"] * 100.0 * gap
            + p["psi"] * excess + shock_pp)


@dataclass(frozen=True)
class LongRunAnchors:
    """Hacia donde empujan las dos anclas en el bloque precios-salarios-paro. No es una prevision.

    Solo con anclas coherentes es un estado estacionario de la economia. Los campos
    numericos son None si el modelo no los determina.
    """

    domestic_target_pct: float
    foreign_inflation_pct: float
    difference_pp: float  # exterior menos objetivo interior
    coherent: bool
    inflation_pct: float | None
    output_gap_pct: float | None
    unemployment_gap_pp: float | None  # u - u_n
    #: Crecimiento de W/Pd menos g_A, en puntos logaritmicos al anio. Distinto de cero:
    #: la distribucion de la renta cambia sin limite y no hay estado estacionario.
    real_wage_drift_pp: float | None
    steady_state: bool
    note: str


#: Margen puramente numerico para considerar iguales las dos anclas.
ANCHOR_TOLERANCE_PP = 1e-9

_CONDITIONS = ("Valido solo con cunas de IVA y energia constantes, sin shocks, y con la demanda exterior "
               "creciendo de forma compatible con el potencial; si no, Pd/Pf tiene que seguir cambiando.")


def long_run_anchors(p: ModelParameters, foreign_inflation_pct: float) -> LongRunAnchors:
    """Pd/Pf solo se estabiliza si la inflacion interior iguala la exterior.

    Imponiendo pi = pi_ext, con du = u - u_n, precios, salarios y paro cumplen
      kappa*du = eps_uw * 100*ln((1 + (pi_obj + iota*D - gamma_u*du)/100) / (1 + pi_ext/100))
      100*phi*x = (1 - omega - psi*iota)*D + psi*gamma_u*du,      con D = pi_ext - pi_obj.
    Con D distinto de cero quedan una brecha y un paro desviados: la curva de Phillips del
    modelo no es vertical a largo plazo. Ademas du != 0 implica un salario real que se separa
    de la productividad a ritmo kappa*du/eps_uw, asi que la renta no se estabiliza y los
    valores de arriba son solo una aproximacion de ese bloque, que la simulacion completa
    abandona poco a poco. Es una limitacion del diseno, no un resultado empirico.
    """
    target = p["pi_obj"]
    difference = foreign_inflation_pct - target
    coherent = abs(difference) <= ANCHOR_TOLERANCE_PP

    def result(inflation, gap, unemployment, drift, note) -> LongRunAnchors:
        return LongRunAnchors(target, foreign_inflation_pct, difference, coherent,
                              inflation, gap, unemployment, drift,
                              coherent and inflation is not None, note)

    if p["eta_x_lr"] + p["eta_m_lr"] <= 0:
        return result(None, None, None, None,
                      "El comercio no responde a precios: la inflacion exterior no ancla la interior.")
    if p["phi"] <= 0 or p["kappa"] + p["eps_uw"] * p["gamma_u"] <= 0:
        return result(None, None, None, None, "Estado de largo plazo no determinado con estos parametros.")
    nominal = target + p["iota"] * difference
    unemployment = 0.0
    for _ in range(100):  # Newton sobre una funcion creciente en du
        inside = 1.0 + (nominal - p["gamma_u"] * unemployment) / 100.0
        if inside <= 0:
            raise ValidationError("anclas fuera del dominio del modelo")
        value = p["kappa"] * unemployment - p["eps_uw"] * 100.0 * (
            math.log(inside) - math.log1p(foreign_inflation_pct / 100.0))
        slope = p["kappa"] + p["eps_uw"] * p["gamma_u"] / inside
        step = value / slope
        unemployment -= step
        if abs(step) < 1e-12:
            break
    else:
        raise ValidationError("no se encuentra el estado de largo plazo de las anclas")
    gap = ((1.0 - p["omega"] - p["psi"] * p["iota"]) * difference
           + p["psi"] * p["gamma_u"] * unemployment) / p["phi"]
    drift = real_wage_gap_pp(wage_growth_pct(
        p, previous_cpi_inflation_pct=foreign_inflation_pct, previous_unemployment_pct=p["u_n"] + unemployment),
        foreign_inflation_pct, p["g_A"])
    note = ("Anclas coherentes: a largo plazo, inflacion en el objetivo y brecha y u - u_n nulas. " if coherent else
            "Anclas distintas: Pd/Pf cambia y empuja la inflacion interior hacia la exterior, con brecha y paro "
            "desviados. NO HAY ESTADO ESTABLE: el salario real se separa de la productividad sin limite. "
            "El resultado solo es exploratorio dentro del horizonte. ")
    return result(foreign_inflation_pct, gap, unemployment, drift, note + _CONDITIONS)


def price_block(
    *, previous_pd: float, previous_energy_wedge: float, domestic_inflation: float,
    energy_price_pp: float, vat_wedge: float,
) -> Prices:
    """Pd acumula pic; N acumula energia; V llega de la incidencia del IVA."""
    return Prices(
        pd=previous_pd * (1.0 + domestic_inflation / 100.0),
        vat_wedge=vat_wedge,
        energy_wedge=previous_energy_wedge * (1.0 + energy_price_pp / 100.0),
    )


def inflation_pct(level: float, previous_level: float) -> float:
    return 100.0 * (level / previous_level - 1.0)
