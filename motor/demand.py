"""Demanda y sector exterior.

Desde la Fase 2.1 el PIB lo determina la identidad de demanda:
Y = C + G + IP + IG + EXIST + X - M, con M explicada por su propia ecuacion.
La brecha es un resultado (Y/Y* - 1); no hay multiplicadores fiscales impuestos.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from types import MappingProxyType

from nucleo_contable.schema import require_non_negative, require_positive

from .inputs import ModelParameters

COMPONENTS = ("household_consumption", "government_consumption", "private_investment",
              "government_investment", "inventories", "exports")


def import_weights(p: ModelParameters) -> Mapping[str, float]:
    """Intensidad importadora relativa de cada componente (consumo de hogares = 1)."""
    return MappingProxyType({
        "household_consumption": 1.0, "government_consumption": p["import_rel_g"],
        "private_investment": p["import_rel_i"], "government_investment": p["import_rel_i"],
        "inventories": 1.0, "exports": p["import_rel_x"]})


def weighted_demand(components: Mapping[str, float], weights: Mapping[str, float]) -> float:
    """Z = suma_k omega_k * F_k: demanda ponderada por su contenido importado."""
    return sum(weights[k] * components[k] for k in COMPONENTS)


def trade_adjustment(
    previous: float, *, speed: float, demand_elasticity_excess: float, demand_change_log: float,
    price_elasticity_excess: float, price_change_log: float,
) -> float:
    """Desviacion logaritmica d respecto a la senda de largo plazo (correccion de error).

    d[t] = (1-lambda) d[t-1] + (corto - largo)_demanda * dln D + (corto - largo)_precio * dln p
    Los excesos llevan el signo con el que cada variable entra en su ecuacion. En el
    primer anio la respuesta total es la de corto plazo; despues d se corrige a razon
    lambda y el volumen vuelve a la senda de largo plazo. Con demanda creciendo a tasa
    constante g, d tiende a (corto - largo) * g / lambda: una constante, no una deriva.
    """
    return (1.0 - speed) * previous + (demand_elasticity_excess * demand_change_log
                                       + price_elasticity_excess * price_change_log)


def imports(
    demand_weighted: float, *, reference_imports: float, reference_weighted: float,
    relative_price: float, eps_md: float, eta_m: float, adjustment_log: float = 0.0,
) -> float:
    """M = M_ref * (Z/Z_ref)^eps_md * q^eta_m, con q = q[t-1]/q[t0-1] y q = Pd/Pf.

    Si los precios interiores suben frente a los exteriores (q > 1) se importa mas.
    """
    return (require_non_negative(reference_imports, "reference_imports")
            * (require_positive(demand_weighted, "demanda ponderada")
               / require_positive(reference_weighted, "demanda ponderada de referencia")) ** eps_md
            * require_positive(relative_price, "precio relativo") ** eta_m
            * math.exp(adjustment_log))


def exports(
    reference: float, *, foreign_demand_index: float, relative_price: float, eps_xd: float, eta_x: float,
    shock_log: float = 0.0,
) -> float:
    """X = X_ref * F^eps_xd * q^(-eta_x) * exp(shock). En niveles: no acumula errores."""
    return (require_non_negative(reference, "exports")
            * require_positive(foreign_demand_index, "demanda exterior") ** eps_xd
            * require_positive(relative_price, "precio relativo") ** -eta_x
            * math.exp(shock_log))


def net_contributions(
    components: Mapping[str, float], weights: Mapping[str, float], total_imports: float,
) -> dict[str, float]:
    """Aportacion al PIB de cada componente, neta de sus importaciones. Suman el PIB.

    El reparto de M es proporcional a omega_k * F_k (hipotesis de contenido importado).
    """
    total = weighted_demand(components, weights)
    return {k: components[k] - total_imports * weights[k] * components[k] / total for k in COMPONENTS}


def consumption(
    previous: float, *, potential_growth_log: float, real_income: float, previous_real_income: float,
    previous_saving_pct: float, saving_reference_pct: float, c_y: float, c_s: float,
) -> float:
    """dln C = (1-c_y) dln Y* + c_y dln(YD/Pc) + c_s (s_op[t-1] - s_ref)/100."""
    growth = (
        (1.0 - c_y) * potential_growth_log
        + c_y * math.log(require_positive(real_income, "YD/Pc")
                         / require_positive(previous_real_income, "YD/Pc[t-1]"))
        + c_s * (previous_saving_pct - saving_reference_pct) / 100.0)
    return require_positive(previous, "consumption") * math.exp(growth)


def private_investment(
    previous: float, *, potential_growth_log: float, gdp_growth_log: float, real_rate_change_pp: float,
    corporate_tax_policy_change_pp: float, retained_margin_change_pp: float, shock_log: float,
    p: ModelParameters,
) -> float:
    """dln IP = dln Y* + i_y (dln Y - dln Y*) - i_r d(rr)/100 - i_cit d(z_is)/100
    - i_cf d(margen retenido perdido por IVA, % PIB_d)/100 + shock."""
    growth = (
        potential_growth_log
        + p["iota_y"] * (gdp_growth_log - potential_growth_log)
        - p["iota_r"] * real_rate_change_pp / 100.0
        - p["iota_cit"] * corporate_tax_policy_change_pp / 100.0
        - p["iota_cf"] * retained_margin_change_pp / 100.0
        + shock_log)
    return require_positive(previous, "private_investment") * math.exp(growth)
