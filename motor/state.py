"""Estado inicial observado, calibracion (C) y estado dinamico.

`InitialState` contiene solo datos observados 2025 y derivados directos de
`core_v2`: no depende de ningun parametro. La calibracion y las variables no
observables (brecha, potencial, capital) se construyen despues, con parametros.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from nucleo_contable.accounts import operational_saving_indicator
from nucleo_contable.fiscal import (
    RevenueBases,
    SpendingRatios,
    calibrate_spending_ratios,
    potential_from_gap,
    revenue_bases,
)
from nucleo_contable.init_state import (
    BASE_YEAR,
    ROOT,
    AccountingState,
    Panel,
    build_accounting_state,
    load_panel,
    verify_raw_sources,
)
from nucleo_contable.schema import OutOfScopeError, ValidationError

from .demand import import_weights, weighted_demand
from .exterior import PRINCIPAL, load_external
from .inputs import ZERO_POLICY, ModelParameters
from .prices import real_wage_gap_pp

#: El paro del panel empieza en 2009: no se puede inicializar antes.
FIRST_INITIAL_YEAR = 2009


@dataclass(frozen=True)
class InitialState:
    accounts: AccountingState
    gdp: float
    labour_force_ths: float
    employment_ths: float
    unemployment_pct: float
    hours_per_worker: float
    wage_eur: float
    wage_growth_pct: float
    cpi_inflation_pct: float
    deflator_inflation_pct: float
    long_rate_pct: float
    implicit_rate_pct: float
    debt: float
    import_share_band_pct: tuple[float, float]  # min y max nominal 1995-2025
    #: q[anio-1] con q[anio] = 1, observado. El comercio del anio inicial respondio a este precio.
    previous_relative_price: float
    competitiveness_measure: str

    @property
    def year(self) -> int:
        return self.accounts.year


def load_initial_state(root: Path = ROOT, year: int = BASE_YEAR,
                       competitiveness: str = PRINCIPAL) -> InitialState:
    """Estado observado de `year`. Distinto de 2025 solo para el backtest."""
    if not FIRST_INITIAL_YEAR <= year <= BASE_YEAR:
        raise OutOfScopeError(f"estado inicial solo entre {FIRST_INITIAL_YEAR} y {BASE_YEAR}")
    panel: Panel = load_panel(root)
    accounts = build_accounting_state(panel, year)
    names = ("employment_ths", "unemployment_ths", "hours_per_worker", "compensation_per_employee_eur",
             "hicp_headline_pct", "long_rate_10y_pct", "gdp_deflator_index_2020")
    now = {n: panel.observation(n, year) for n in names}
    before = {n: panel.observation(n, year - 1)
              for n in ("compensation_per_employee_eur", "gdp_deflator_index_2020")}
    verify_raw_sources(root, {**now, **{f"{k}_prev": v for k, v in before.items()}})

    def growth(name: str) -> float:
        return 100.0 * (now[name].value / before[name].value - 1.0)

    shares = [100.0 * panel.observation("imports_nominal_meur", y).value
              / panel.observation("gdp_nominal_meur", y).value for y in range(1995, year + 1)]
    return InitialState(
        accounts=accounts,
        gdp=accounts.observed("gdp_nominal_meur"),
        labour_force_ths=now["employment_ths"].value + now["unemployment_ths"].value,
        employment_ths=now["employment_ths"].value,
        unemployment_pct=100.0 * now["unemployment_ths"].value
        / (now["employment_ths"].value + now["unemployment_ths"].value),
        hours_per_worker=now["hours_per_worker"].value,
        wage_eur=now["compensation_per_employee_eur"].value,
        wage_growth_pct=growth("compensation_per_employee_eur"),
        cpi_inflation_pct=now["hicp_headline_pct"].value,
        deflator_inflation_pct=growth("gdp_deflator_index_2020"),
        long_rate_pct=now["long_rate_10y_pct"].value,
        implicit_rate_pct=accounts.derived_value("implicit_interest_rate_pct"),
        debt=accounts.observed("gov_debt_meur"),
        import_share_band_pct=(min(shares), max(shares)),
        previous_relative_price=load_external(root).relative_price(competitiveness, year - 1, base_year=year),
        competitiveness_measure=competitiveness,
    )


@dataclass(frozen=True)
class Calibration:
    """Razones y anclas calculadas desde los niveles de 2025 (tipo C)."""

    spending: SpendingRatios
    private_investment_ratio: float  # s_IP = IP / Y*
    inventories_ratio: float  # s_exist = EXIST / Y
    household_surplus_share: float  # resto de YD / (PIB_d - remuneracion)
    #: Compensa `margin_household_share_offset` para reproducir YD inicial (0 si el desvio es 0).
    household_other_fixed_ratio: float
    import_weights: Mapping[str, float]
    reference_imports: float
    reference_weighted_demand: float
    reference_exports: float
    #: Precio relativo que acompanaba a esas exportaciones e importaciones de referencia (q[t0-1]).
    reference_lagged_relative_price: float
    saving_reference_pct: float  # s_ref
    unemployment_reference_pct: float  # u_2025
    long_rate_reference_pct: float  # r10_2025
    debt_ratio_reference_pct: float  # d_2025
    reference_bases: RevenueBases
    reference_wage_eur: float  # remuneracion por ocupado 2025
    #: Efecto de las elasticidades se aplica sobre estas recaudaciones de 2025.
    potential: float  # Y*_2025
    competitiveness_measure: str


@dataclass(frozen=True)
class DynamicState:
    """Todo lo que se arrastra de un anio al siguiente."""

    gdp: float  # Y, M EUR de 2025
    potential: float  # Y*
    gap: float  # x, fraccion
    log_efficiency: float  # ln A
    labour_force_ths: float
    unemployment_pct: float
    employment_ths: float
    wage_growth_pct: float
    wage_eur: float
    domestic_inflation_pct: float  # pic
    cpi_inflation_pct: float
    pd: float
    vat_wedge: float
    energy_wedge: float
    long_rate_pct: float
    implicit_rate_pct: float
    real_rate_pct: float
    debt: float
    debt_ratio_pct: float
    compensation: float
    consumption: float
    saving_indicator_pct: float
    real_disposable_income: float
    private_investment: float
    #: Sendas de comportamiento sin el shock autonomo del anio.
    consumption_core: float
    private_investment_core: float
    exports: float
    imports: float
    foreign_demand_index: float  # 1 en el anio inicial
    foreign_price: float  # 1 en el anio inicial
    # Comercio: desviacion logaritmica sobre la senda de largo plazo y valores del anio
    # necesarios para las variaciones del siguiente.
    exports_adjustment: float
    imports_adjustment: float
    foreign_demand_effective_log: float  # ln F mas el shock transitorio del anio
    trade_price_ratio: float  # q[t-1]/q[t0-1] que actuo este anio
    import_demand_weighted: float  # Z
    real_wage_gap_pp: float  # crecimiento logaritmico de W/Pd menos g_A, x100
    vat_retained_pct: float  # beneficio retenido perdido por IVA, % PIB_d
    public_capital: float
    public_capital_reference: float
    public_capital_lag: float  # KG[t-1] visto desde el anio siguiente: KG[t-2]
    public_capital_reference_lag: float
    private_capital: float
    private_capital_reference: float
    nominal_gdp: float
    gdp_deflator: float
    hours_per_worker: float
    effective_policy: Mapping[str, float]
    #: Indices de pension media (1 en 2025). No cambian sin el modulo de pensiones.
    pension_revaluation_index: float = 1.0
    pension_average_index: float = 1.0
    #: Tope maximo de cotizacion respecto del de 2025 (solo con ingresos legislados).
    max_base_index: float = 1.0
    #: Pensiones por cohortes: media por celda y (salario, precios, base extra) desde 2026.
    cohort_means: tuple[float, ...] = ()
    cohort_history: tuple[tuple[float, float, float], ...] = ()


def initial_dynamic_state(initial: InitialState, p: ModelParameters) -> tuple[DynamicState, Calibration]:
    acc = initial.accounts
    demand = acc.demand
    y = initial.gdp
    potential = potential_from_gap(y, p["x_initial"])
    income = acc.observed("household_disposable_income_meur")
    saving = operational_saving_indicator(
        real_consumption=demand.household_consumption, consumption_price=1.0,
        nominal_disposable_income=income).operational_saving_indicator_pct
    weights = import_weights(p)
    non_wage = y - acc.observed("compensation_employees_meur")
    calibrated_share = acc.derived_value("household_other_income_meur") / non_wage
    household_share = calibrated_share + p["margin_household_share_offset"]
    components = {
        "household_consumption": demand.household_consumption,
        "government_consumption": demand.government_consumption,
        "private_investment": demand.private_investment,
        "government_investment": demand.government_investment,
        "inventories": demand.inventories, "exports": demand.exports}
    weighted = weighted_demand(components, weights)
    highest = demand.imports / weighted * max(weights.values())
    if highest >= 1.0:
        raise ValidationError(f"contenido importado de un componente >= 1 ({highest:.2f}): revisa import_rel_*")
    bases = revenue_bases(
        pd=1.0, energy_wedge=1.0, real_consumption=demand.household_consumption,
        compensation=acc.observed("compensation_employees_meur"),
        social_benefits=acc.observed("gov_social_benefits_meur"), gdp_ex_vat_wedge=y)
    debt_ratio = 100.0 * initial.debt / y
    calibration = Calibration(
        spending=calibrate_spending_ratios(acc.expenditure, reference_pd=1.0, reference_potential=potential),
        private_investment_ratio=demand.private_investment / potential,
        inventories_ratio=demand.inventories / y,
        household_surplus_share=household_share,
        household_other_fixed_ratio=-p["margin_household_share_offset"] * non_wage / y,
        import_weights=weights, reference_imports=demand.imports, reference_weighted_demand=weighted,
        reference_exports=demand.exports,
        reference_lagged_relative_price=initial.previous_relative_price,
        saving_reference_pct=saving + p["s_ref_offset_pp"],
        unemployment_reference_pct=initial.unemployment_pct,
        long_rate_reference_pct=initial.long_rate_pct,
        debt_ratio_reference_pct=debt_ratio,
        reference_bases=bases,
        reference_wage_eur=initial.wage_eur,
        potential=potential,
        competitiveness_measure=initial.competitiveness_measure,
    )

    # A_2025 es un indice interno: Y* / H*, con H* = LF*(1-u_n/100)*h.
    potential_hours = initial.labour_force_ths * (1.0 - p["u_n"] / 100.0) * initial.hours_per_worker
    # P1-C sin resolver: capital inicial (fin de anio) de estado estacionario,
    # K = I * (1 + g_A) / (delta + g_A). Es una hipotesis, no un stock observado.
    growth = p["g_A"]
    public_capital = p["capital_scale"] * demand.government_investment * (1.0 + growth) / (p["delta_g"] + growth)
    private_capital = p["capital_scale"] * demand.private_investment * (1.0 + growth) / (p["delta_p"] + growth)

    state = DynamicState(
        gdp=y, potential=potential, gap=p["x_initial"],
        log_efficiency=math.log(potential / potential_hours),
        labour_force_ths=initial.labour_force_ths, unemployment_pct=initial.unemployment_pct,
        employment_ths=initial.employment_ths,
        wage_growth_pct=initial.wage_growth_pct, wage_eur=initial.wage_eur,
        domestic_inflation_pct=initial.deflator_inflation_pct, cpi_inflation_pct=initial.cpi_inflation_pct,
        pd=1.0, vat_wedge=1.0, energy_wedge=1.0,
        long_rate_pct=initial.long_rate_pct, implicit_rate_pct=initial.implicit_rate_pct,
        real_rate_pct=initial.long_rate_pct - initial.deflator_inflation_pct,
        debt=initial.debt, debt_ratio_pct=debt_ratio,
        compensation=acc.observed("compensation_employees_meur"),
        consumption=demand.household_consumption, saving_indicator_pct=saving,
        real_disposable_income=income, private_investment=demand.private_investment,
        consumption_core=demand.household_consumption, private_investment_core=demand.private_investment,
        exports=demand.exports, imports=demand.imports, foreign_demand_index=1.0, foreign_price=1.0,
        # El anio inicial se supone sobre la senda de largo plazo (hipotesis).
        exports_adjustment=0.0, imports_adjustment=0.0, foreign_demand_effective_log=0.0,
        trade_price_ratio=1.0, import_demand_weighted=weighted,
        real_wage_gap_pp=real_wage_gap_pp(initial.wage_growth_pct, initial.deflator_inflation_pct, p["g_A"]),
        vat_retained_pct=0.0,
        public_capital=public_capital, public_capital_reference=public_capital,
        public_capital_lag=public_capital, public_capital_reference_lag=public_capital,
        private_capital=private_capital, private_capital_reference=private_capital,
        nominal_gdp=y, gdp_deflator=1.0, hours_per_worker=initial.hours_per_worker,
        effective_policy=ZERO_POLICY,
    )
    return state, calibration
