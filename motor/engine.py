"""Transicion anual y simulacion.

`step` es pura y no recibe etiquetas de pais ni de partido. Cada anio:
  1. se calcula lo predeterminado (oferta, tipos, salarios, exportaciones y gasto
     real ligado al potencial), que solo usa el pasado y los exogenos;
  2. se resuelven A LA VEZ PIB y consumo (empleo, precios, renta, impuestos,
     inversion e importaciones dependen de ellos) por punto fijo explicito;
  3. se cierran ingresos, deuda y capital.
Si el punto fijo no converge, la simulacion se detiene: no se recorta ni se
devuelve una aproximacion.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, replace
from types import MappingProxyType

from nucleo_contable.accounts import (
    DemandVolumes,
    NominalAccounts,
    Prices,
    disposable_income,
    nominal_accounts,
    operational_saving_indicator,
)
from nucleo_contable.debt import PublicAccountsClose, close_public_accounts, interest_payment, sfa_from_pct
from nucleo_contable.fiscal import ExpenditureLines, RevenueLines, revenue_bases
from nucleo_contable.init_state import BASE_YEAR
from nucleo_contable.schema import (
    AccountingError,
    OutOfScopeError,
    ValidationError,
    require_number,
    require_positive,
)

from . import demand, incidence, labour, prices, public_sector, supply
from .checks import Warning_, require_identities, run_warnings
from .contributions import ContributionAccounts, ContributionYear, contribution_accounts
from .inputs import (
    NO_SHOCK,
    ExogenousInputs,
    Mode,
    ModelParameters,
    PolicyInputs,
    Shock,
    effective_path,
)
from .pensions import PensionAccounts, PensionYear, pension_accounts
from .state import Calibration, DynamicState, InitialState, initial_dynamic_state

STATUS = {Mode.TEST: "prueba_no_publicable", Mode.EXPERIMENTAL: "experimental_no_validado"}
LAST_YEAR = 2046
SOLVER_TOLERANCE_MEUR = 1e-7
SOLVER_MAX_ITERATIONS = 500


class NoSolutionError(AccountingError):
    """El sistema anual de demanda, renta y precios no tiene solucion estable."""


@dataclass(frozen=True)
class Conditioning:
    """Valores impuestos desde fuera (solo backtest). None = ecuacion del modelo."""

    exports: float | None = None
    #: Competitividad observada que actua este anio: q[t-1], con q = 1 en el anio inicial.
    relative_price: float | None = None
    government_consumption: float | None = None
    government_investment: float | None = None


FREE = Conditioning()


@dataclass(frozen=True)
class YearExogenous:
    labour_force_ths: float
    hours_per_worker: float
    foreign_demand_growth_pct: float
    foreign_inflation_pct: float
    external_rate_change_pp: float
    sfa_pct_gdp: float
    extraordinary_spending_pct_gdp: float
    population_ths: float | None
    shock: Shock
    conditioning: Conditioning = FREE
    #: Volumenes de pensiones del anio. None = sin modulo de pensiones.
    pensions: PensionYear | None = None
    #: Ingresos legislados sobre las reglas de 2025. None = reglas de 2025 congeladas.
    contributions: ContributionYear | None = None


@dataclass(frozen=True)
class YearRecord:
    period: str
    state: DynamicState
    exogenous: YearExogenous
    policy: Mapping[str, float]
    volumes: DemandVolumes
    nominal: NominalAccounts
    revenue: RevenueLines
    expenditure: ExpenditureLines
    public: PublicAccountsClose
    disposable_income: float
    household_income_tax: float
    social_contributions: float
    household_other_income: float
    business_surplus: float
    vat_incidence: incidence.VatIncidence
    corporate_tax_incidence: incidence.CorporateTaxIncidence
    contributions_to_gdp: Mapping[str, float]
    solver_iterations: int
    values: Mapping[str, float | None]
    warnings: tuple[Warning_, ...] = ()
    pensions: PensionAccounts | None = None
    contribution_measures: ContributionAccounts | None = None
    #: Cuota empresarial decidida que soportan las empresas (mismo reparto que el IVA absorbido).
    employer_incidence: incidence.VatIncidence | None = None


@dataclass(frozen=True)
class Trajectory:
    status: str
    scenario_id: str
    policy_label: str
    initial_period: str
    initial_state: DynamicState
    calibration: Calibration
    parameters: ModelParameters
    records: tuple[YearRecord, ...]
    #: Partidas observadas del anio inicial.
    reference_revenue: RevenueLines
    reference_expenditure: ExpenditureLines

    @property
    def periods(self) -> tuple[str, ...]:
        return tuple(r.period for r in self.records)

    def series(self, name: str) -> tuple[float | None, ...]:
        return tuple(r.values[name] for r in self.records)

    def record(self, period: str | int) -> YearRecord:
        return self.records[self.periods.index(str(period))]

    @property
    def final(self) -> YearRecord:
        return self.records[-1]

    @property
    def warnings(self) -> tuple[Warning_, ...]:
        return tuple(w for r in self.records for w in r.warnings)


@dataclass(frozen=True)
class _Predetermined:
    """Lo que no depende del PIB del propio anio."""

    lf: float
    hours: float
    log_a: float
    potential: float
    potential_growth: float
    long_rate: float
    implicit_rate: float
    interest: float
    wage_growth: float
    wage: float
    foreign_demand_index: float
    foreign_price: float
    #: q[t-1] / q[t0-1]: lo que entra en exportaciones e importaciones.
    trade_price_ratio: float
    exports: float
    exports_long_run: float
    exports_adjustment: float
    foreign_demand_effective_log: float
    trade_price_change_log: float
    government_consumption: float
    government_investment: float
    demand_shock_log: float
    pensions: PensionAccounts | None
    #: Tope maximo[t] / tope 2025 (ley sobre la inflacion de t-1).
    max_base_index: float | None


def _predetermined(previous: DynamicState, calibration: Calibration, p: ModelParameters,
                   exo: YearExogenous, policy: Mapping[str, float], period: str) -> _Predetermined:
    shock = exo.shock
    # La cuota que soporta el trabajador es, para el, un impuesto sobre el sueldo: actua como el IRPF.
    decided = previous.effective_policy
    lf = supply.labour_force(
        exo.labour_force_ths,
        previous_income_tax_policy_pp=decided["irpf"] + decided["cot_trab"] + p["rho_emp"] * decided["cot_emp"],
        eps_l=p["eps_l"], shock_fraction=shock.labour_force_fraction)
    hours = exo.hours_per_worker * (1.0 + shock.hours_fraction)
    log_a = supply.log_efficiency(
        previous.log_efficiency, g_a=p["g_A"], shock_log=shock.productivity_log,
        scar_log=supply.scar(shock.demand_pp, shock.permanent_fraction))
    potential = supply.potential_output(
        log_a, supply.potential_hours(lf, p["u_n"], hours),
        public_capital_t2=previous.public_capital_lag,
        public_reference_t2=previous.public_capital_reference_lag,
        private_capital_t1=previous.private_capital, private_reference_t1=previous.private_capital_reference,
        alpha_g=p["alpha_g"], alpha_p=p["alpha_p"])

    long_rate = public_sector.long_rate_pct(
        reference_rate_pct=calibration.long_rate_reference_pct,
        external_change_pp=exo.external_rate_change_pp,
        previous_debt_ratio_pct=previous.debt_ratio_pct,
        reference_debt_ratio_pct=calibration.debt_ratio_reference_pct,
        sigma_d=p["sigma_d"], spread_shock_pp=shock.spread_pp)
    implicit = public_sector.implicit_rate_pct(previous.implicit_rate_pct, long_rate, p["mu"])
    if implicit < 0:
        raise ValidationError(f"{period}: tipo implicito negativo ({implicit:.2f} %); fuera del dominio del modelo")
    wage_growth = prices.wage_growth_pct(
        p, previous_cpi_inflation_pct=previous.cpi_inflation_pct,
        previous_unemployment_pct=previous.unemployment_pct)

    # Sector exterior: la competitividad actua con un anio de retardo.
    foreign_demand_index = previous.foreign_demand_index * (1.0 + exo.foreign_demand_growth_pct / 100.0)
    foreign_price = previous.foreign_price * (1.0 + exo.foreign_inflation_pct / 100.0)
    # q[t-1] es endogeno (Pd/Pf) salvo que un backtest imponga el observado. Se divide por el
    # q que acompanaba a la referencia, un anio antes del inicial.
    fixed = exo.conditioning
    lagged_price = (fixed.relative_price if fixed.relative_price is not None
                    else previous.pd / previous.foreign_price)
    trade_price_ratio = lagged_price / calibration.reference_lagged_relative_price
    effective_demand_log = math.log(foreign_demand_index) + shock.foreign_demand_log
    price_change_log = math.log(trade_price_ratio / previous.trade_price_ratio)
    exports_adjustment = demand.trade_adjustment(
        previous.exports_adjustment, speed=p["lambda_x"],
        demand_elasticity_excess=p["eps_xd"] - p["eps_xd_lr"],
        demand_change_log=effective_demand_log - previous.foreign_demand_effective_log,
        price_elasticity_excess=-(p["eta_x"] - p["eta_x_lr"]), price_change_log=price_change_log)

    def export_volume(adjustment: float) -> float:
        return demand.exports(
            calibration.reference_exports, foreign_demand_index=foreign_demand_index,
            relative_price=trade_price_ratio, eps_xd=p["eps_xd_lr"], eta_x=p["eta_x_lr"],
            shock_log=p["eps_xd_lr"] * shock.foreign_demand_log + adjustment)

    exports_long_run = export_volume(0.0)
    exported = fixed.exports if fixed.exports is not None else export_volume(exports_adjustment)

    ratios = public_sector.policy_ratios(calibration.spending, policy)
    government_consumption = (fixed.government_consumption if fixed.government_consumption is not None
                              else ratios.government_consumption * potential)
    government_investment = (fixed.government_investment if fixed.government_investment is not None
                             else ratios.government_investment * potential)
    # shock_D: gasto privado autonomo, en % del potencial, solo este anio.
    demand_shock_log = math.log1p(shock.demand_pp / 100.0 * potential
                                  / (previous.consumption_core + previous.private_investment_core))
    return _Predetermined(
        lf=lf, hours=hours, log_a=log_a, potential=potential,
        potential_growth=math.log(potential / previous.potential), long_rate=long_rate,
        implicit_rate=implicit, interest=interest_payment(implicit, previous.debt), wage_growth=wage_growth,
        # La ecuacion salarial es POR HORA: el salario por ocupado sigue ademas a sus horas.
        wage=previous.wage_eur * (1.0 + wage_growth / 100.0) * (hours / previous.hours_per_worker),
        foreign_demand_index=foreign_demand_index,
        foreign_price=foreign_price, trade_price_ratio=trade_price_ratio, exports=exported,
        exports_long_run=exports_long_run, exports_adjustment=exports_adjustment,
        foreign_demand_effective_log=effective_demand_log, trade_price_change_log=price_change_log,
        government_consumption=government_consumption, government_investment=government_investment,
        demand_shock_log=demand_shock_log,
        pensions=None if exo.pensions is None else pension_accounts(
            exo.pensions, previous_revaluation_index=previous.pension_revaluation_index,
            previous_average_index=previous.pension_average_index, previous_cpi_pct=previous.cpi_inflation_pct,
            previous_means=previous.cohort_means, history=previous.cohort_history),
        max_base_index=None if exo.contributions is None else exo.contributions.cap_index(
            previous.max_base_index, previous.cpi_inflation_pct))


@dataclass(frozen=True)
class _Equilibrium:
    """Todo lo que depende del PIB y del consumo del propio anio."""

    gdp_implied: float
    consumption_implied: float
    gap: float
    unemployment: float
    employment: float
    domestic_inflation: float
    level: Prices
    cpi_inflation: float
    spending: ExpenditureLines
    compensation: float
    income_tax: float
    contributions: float
    other_income: float
    surplus: float
    income: float
    real_income: float
    consumption_core: float
    saving: float
    real_rate: float
    investment_core: float
    investment: float
    imports: float
    imports_long_run: float
    imports_adjustment: float
    import_demand_weighted: float
    components: Mapping[str, float]
    vat: incidence.VatIncidence
    corporate: incidence.CorporateTaxIncidence
    vat_retained_pct: float
    measures: ContributionAccounts | None
    employer: incidence.VatIncidence


def _evaluate(gdp: float, consumed: float, pre: _Predetermined, previous: DynamicState,
              calibration: Calibration, reference_revenue: RevenueLines, p: ModelParameters,
              exo: YearExogenous, policy: Mapping[str, float]) -> _Equilibrium:
    """Dados un PIB y un consumo supuestos, calcula los que implica el modelo."""
    shock = exo.shock
    gap = gdp / pre.potential - 1.0
    gdp_growth = math.log(gdp / previous.gdp)

    unemployment = labour.unemployment_rate(
        previous.unemployment_pct, gdp_growth_log=gdp_growth, potential_growth_log=pre.potential_growth,
        structural_pct=p["u_n"], beta_u=p["beta_u"], kappa=p["kappa"],
        previous_real_wage_gap_pp=previous.real_wage_gap_pp, eps_uw=p["eps_uw"], shock_pp=shock.unemployment_pp)
    employed = labour.employment(pre.lf, unemployment)

    pic = prices.domestic_inflation_pct(
        p, previous_inflation_pct=previous.domestic_inflation_pct, gap=gap,
        previous_wage_growth_pct=previous.wage_growth_pct, shock_pp=shock.inflation_pp)
    level = prices.price_block(
        previous_pd=previous.pd, previous_energy_wedge=previous.energy_wedge, domestic_inflation=pic,
        energy_price_pp=shock.energy_price_pp,
        vat_wedge=incidence.vat_price_wedge(
            policy["iva"], gdp_volume=gdp, consumption_volume=consumed, chi=p["chi"]))
    cpi = prices.inflation_pct(level.consumption, previous.pd * previous.vat_wedge * previous.energy_wedge)
    gdp_ex_wedge = level.pd * gdp  # PIB_d
    trend_index = level.pd * pre.potential / calibration.potential

    spending = public_sector.spending(
        calibration.spending, p, policy=policy, pd=level.pd, potential=pre.potential,
        unemployment_pct=unemployment, reference_unemployment_pct=calibration.unemployment_reference_pct,
        interest=pre.interest, extraordinary_pct=exo.extraordinary_spending_pct_gdp,
        gdp_ex_vat_wedge=gdp_ex_wedge)
    spending = replace(spending, government_consumption=level.pd * pre.government_consumption,
                       government_investment=level.pd * pre.government_investment)
    if pre.pensions is not None:
        # Las pensiones YA estan en las prestaciones: se retira su peso de 2025, ligado al
        # potencial, y se pone en su lugar el gasto del modulo. No se suma dos veces.
        embedded = exo.pensions.base_total_meur / calibration.potential * level.pd * pre.potential
        spending = replace(spending, social_benefits=spending.social_benefits - embedded + pre.pensions.total)

    # Rentas e incidencia de los impuestos de politica
    compensation = previous.compensation * (pre.wage / previous.wage_eur) * (employed / previous.employment_ths)
    vat_total = policy["iva"] / 100.0 * gdp_ex_wedge
    consumer_content = level.pd * (level.vat_wedge - 1.0) * consumed
    margin_burden = vat_total - consumer_content
    # Cuota empresarial que no se traslada al trabajador: carga el excedente como el IVA absorbido.
    firm_contributions = (1.0 - p["rho_emp"]) * policy["cot_emp"] / 100.0 * gdp_ex_wedge
    burden = margin_burden + firm_contributions

    def corporate_offset(amount: float) -> float:
        return public_sector.corporate_tax_offset(
            reference_revenue, calibration.reference_bases, p, gdp_ex_vat_wedge=gdp_ex_wedge,
            vat_margin_burden=amount, trend_index=trend_index)

    offset = corporate_offset(margin_burden)
    share = calibration.household_surplus_share
    vat = incidence.split_vat(vat_total, consumer_price_content=consumer_content, household_share=share,
                              corporate_tax_offset=offset)
    employer = incidence.split_vat(firm_contributions, consumer_price_content=0.0, household_share=share,
                                   corporate_tax_offset=corporate_offset(burden) - offset)
    corporate = incidence.split_corporate_tax(policy["is"] / 100.0 * gdp_ex_wedge, share)
    surplus = incidence.business_surplus(
        gdp_ex_vat_wedge=gdp_ex_wedge, compensation=compensation, vat_margin_burden=burden)
    other_income = (share * surplus - corporate.household_owners
                    + calibration.household_other_fixed_ratio * gdp_ex_wedge)
    income_tax, contributions = public_sector.household_taxes(
        reference_revenue, calibration.reference_bases, p, compensation=compensation,
        social_benefits=spending.social_benefits, policy=policy, gdp_ex_vat_wedge=gdp_ex_wedge,
        trend_index=trend_index)
    measures = None
    if exo.contributions is not None:
        # Solo el incremento legal sobre las reglas de 2025, que ya estan en `contributions`.
        measures = contribution_accounts(
            exo.contributions, cap_index=pre.max_base_index,
            wage_ratio=pre.wage / calibration.reference_wage_eur,
            compensation_ratio=compensation / calibration.reference_bases.social_contributions)
        measures = replace(measures, frozen_rules_meur=contributions)
        contributions += measures.total_meur
        # Las AAPP tambien pagan como empleadoras: mas gasto, y ese dinero no sale de los hogares.
        spending = replace(spending, other=spending.other + measures.public_employer_meur)
    contributions += (policy["cot_trab"] + p["rho_emp"] * policy["cot_emp"]) / 100.0 * gdp_ex_wedge
    public_employer = 0.0 if measures is None else measures.public_employer_meur
    # El gasto extraordinario es una transferencia a los hogares: tiene receptor y efecto de demanda.
    income = disposable_income(
        compensation=compensation, social_benefits=spending.social_benefits,
        household_income_tax=income_tax, social_contributions=contributions,
        other_income=other_income + spending.extraordinary + public_employer)

    # Consumo e inversion privada
    real_income = income / level.consumption
    consumption_core = demand.consumption(
        previous.consumption_core, potential_growth_log=pre.potential_growth, real_income=real_income,
        previous_real_income=previous.real_disposable_income,
        previous_saving_pct=previous.saving_indicator_pct,
        saving_reference_pct=calibration.saving_reference_pct, c_y=p["c_y"], c_s=p["c_s"])
    saving = operational_saving_indicator(
        real_consumption=consumed, consumption_price=level.consumption,
        nominal_disposable_income=income).operational_saving_indicator_pct
    real_rate = pre.long_rate - pic
    retained_pct = 100.0 * (vat.firms_retained + employer.firms_retained) / gdp_ex_wedge
    investment_core = demand.private_investment(
        previous.private_investment_core, potential_growth_log=pre.potential_growth,
        gdp_growth_log=gdp_growth, real_rate_change_pp=real_rate - previous.real_rate_pct,
        corporate_tax_policy_change_pp=policy["is"] - previous.effective_policy["is"],
        retained_margin_change_pp=retained_pct - previous.vat_retained_pct,
        shock_log=shock.investment_log, p=p)
    investment = investment_core * math.exp(pre.demand_shock_log)

    # Importaciones e identidad de demanda: el PIB sale de aqui
    components = {
        "household_consumption": consumed, "government_consumption": pre.government_consumption,
        "private_investment": investment, "government_investment": pre.government_investment,
        "inventories": calibration.inventories_ratio * gdp, "exports": pre.exports}
    weighted = require_positive(
        demand.weighted_demand(components, calibration.import_weights), "demanda ponderada")
    imports_adjustment = demand.trade_adjustment(
        previous.imports_adjustment, speed=p["lambda_m"],
        demand_elasticity_excess=p["eps_md"] - p["eps_md_lr"],
        demand_change_log=math.log(weighted / previous.import_demand_weighted),
        price_elasticity_excess=p["eta_m"] - p["eta_m_lr"], price_change_log=pre.trade_price_change_log)

    def import_volume(adjustment: float) -> float:
        return demand.imports(
            weighted, reference_imports=calibration.reference_imports,
            reference_weighted=calibration.reference_weighted_demand,
            relative_price=pre.trade_price_ratio, eps_md=p["eps_md_lr"], eta_m=p["eta_m_lr"],
            adjustment_log=adjustment)

    imported = import_volume(imports_adjustment)
    return _Equilibrium(
        gdp_implied=sum(components.values()) - imported,
        consumption_implied=consumption_core * math.exp(pre.demand_shock_log), gap=gap,
        unemployment=unemployment, employment=employed, domestic_inflation=pic, level=level,
        cpi_inflation=cpi, spending=spending, compensation=compensation, income_tax=income_tax,
        contributions=contributions, other_income=other_income, surplus=surplus, income=income,
        real_income=real_income, consumption_core=consumption_core, saving=saving, real_rate=real_rate,
        investment_core=investment_core, investment=investment, imports=imported,
        imports_long_run=import_volume(0.0), imports_adjustment=imports_adjustment,
        import_demand_weighted=weighted,
        components=MappingProxyType(components), vat=vat, corporate=corporate, vat_retained_pct=retained_pct,
        measures=measures, employer=employer)


def _solve(previous, calibration, reference_revenue, p, exo, policy, pre, period
           ) -> tuple[float, float, _Equilibrium, int]:
    gdp = pre.potential * (1.0 + previous.gap)
    consumed = previous.consumption * pre.potential / previous.potential
    for iteration in range(1, SOLVER_MAX_ITERATIONS + 1):
        result = _evaluate(gdp, consumed, pre, previous, calibration, reference_revenue, p, exo, policy)
        error = max(abs(result.gdp_implied - gdp), abs(result.consumption_implied - consumed))
        if error < SOLVER_TOLERANCE_MEUR:
            return gdp, consumed, result, iteration
        gdp, consumed = result.gdp_implied, result.consumption_implied
        if not (math.isfinite(gdp) and math.isfinite(consumed) and gdp > 0 and consumed > 0):
            break
    raise NoSolutionError(f"{period}: la demanda anual no converge; combinacion sin solucion estable")


def step(
    previous: DynamicState, calibration: Calibration, reference_revenue: RevenueLines,
    p: ModelParameters, exo: YearExogenous, policy: Mapping[str, float], period: str,
) -> YearRecord:
    """estado[t-1] + politica[t] + exogenos[t] -> estado[t] y flujos[t]."""
    pre = _predetermined(previous, calibration, p, exo, policy, period)
    gdp, consumed, eq, iterations = _solve(
        previous, calibration, reference_revenue, p, exo, policy, pre, period)
    level = eq.level
    volumes = DemandVolumes(imports=eq.imports, **eq.components)
    trend_index = level.pd * pre.potential / calibration.potential

    nominal = nominal_accounts(gdp, volumes, level)
    bases = revenue_bases(
        pd=level.pd, energy_wedge=level.energy_wedge, real_consumption=consumed,
        compensation=eq.compensation, social_benefits=eq.spending.social_benefits,
        gdp_ex_vat_wedge=level.pd * gdp)
    if pre.government_investment < 0:
        raise ValidationError(f"{period}: inversion publica negativa; fuera del dominio del modelo")
    # D7: de la inversion DECIDIDA solo la fraccion theta_ig suma capital. La demanda y la deuda usan toda.
    productive_investment = (pre.government_investment
                             - (1.0 - p["theta_ig"]) * policy["ig"] / 100.0 * pre.potential)
    revenues = public_sector.revenue(
        reference_revenue, calibration.reference_bases, bases, p, policy=policy,
        gdp_ex_vat_wedge=level.pd * gdp, trend_index=trend_index,
        vat_margin_burden=eq.vat.firm_margins + eq.employer.total)
    if eq.measures is not None:
        revenues = replace(revenues, social_contributions=revenues.social_contributions + eq.measures.total_meur)
    decided_contributions = (policy["cot_trab"] + policy["cot_emp"]) / 100.0 * level.pd * gdp
    revenues = replace(revenues, social_contributions=revenues.social_contributions + decided_contributions)
    close = close_public_accounts(
        revenues, eq.spending, previous_debt=previous.debt,
        sfa_meur=sfa_from_pct(exo.sfa_pct_gdp, nominal.gdp), nominal_gdp=nominal.gdp)
    if close.debt <= 0:
        raise ValidationError(f"{period}: deuda no positiva; el modelo no representa activos publicos netos")

    state = DynamicState(
        gdp=gdp, potential=pre.potential, gap=eq.gap, log_efficiency=pre.log_a, labour_force_ths=pre.lf,
        unemployment_pct=eq.unemployment, employment_ths=eq.employment, wage_growth_pct=pre.wage_growth,
        wage_eur=pre.wage, domestic_inflation_pct=eq.domestic_inflation, cpi_inflation_pct=eq.cpi_inflation,
        pd=level.pd, vat_wedge=level.vat_wedge, energy_wedge=level.energy_wedge, long_rate_pct=pre.long_rate,
        implicit_rate_pct=pre.implicit_rate, real_rate_pct=eq.real_rate, debt=close.debt,
        debt_ratio_pct=close.pct_of_gdp("debt"), compensation=eq.compensation, consumption=consumed,
        saving_indicator_pct=eq.saving, real_disposable_income=eq.real_income,
        private_investment=eq.investment, consumption_core=eq.consumption_core,
        private_investment_core=eq.investment_core, exports=pre.exports, imports=eq.imports,
        foreign_demand_index=pre.foreign_demand_index, foreign_price=pre.foreign_price,
        exports_adjustment=pre.exports_adjustment, imports_adjustment=eq.imports_adjustment,
        foreign_demand_effective_log=pre.foreign_demand_effective_log,
        trade_price_ratio=pre.trade_price_ratio, import_demand_weighted=eq.import_demand_weighted,
        real_wage_gap_pp=prices.real_wage_gap_pp(pre.wage_growth, eq.domestic_inflation, p["g_A"]),
        vat_retained_pct=eq.vat_retained_pct,
        public_capital=supply.accumulate_capital(previous.public_capital, productive_investment, p["delta_g"]),
        public_capital_reference=supply.accumulate_capital(
            previous.public_capital_reference, calibration.spending.government_investment * pre.potential,
            p["delta_g"]),
        public_capital_lag=previous.public_capital,
        public_capital_reference_lag=previous.public_capital_reference,
        private_capital=supply.accumulate_capital(previous.private_capital, eq.investment, p["delta_p"]),
        private_capital_reference=supply.accumulate_capital(
            previous.private_capital_reference, calibration.private_investment_ratio * pre.potential,
            p["delta_p"]),
        nominal_gdp=nominal.gdp, gdp_deflator=nominal.gdp_deflator, hours_per_worker=pre.hours,
        effective_policy=MappingProxyType(dict(policy)),
        pension_revaluation_index=(previous.pension_revaluation_index if pre.pensions is None
                                   else pre.pensions.revaluation_index),
        pension_average_index=(previous.pension_average_index if pre.pensions is None
                               else pre.pensions.average_index),
        max_base_index=previous.max_base_index if pre.max_base_index is None else pre.max_base_index,
        cohort_means=(previous.cohort_means if pre.pensions is None or pre.pensions.cohort is None
                      else pre.pensions.cohort.means),
        # Lo que alimentara la base reguladora de los anios siguientes.
        cohort_history=(previous.cohort_history if pre.pensions is None or pre.pensions.cohort is None
                        else (*previous.cohort_history, (
                            pre.wage / calibration.reference_wage_eur, level.consumption,
                            0.0 if eq.measures is None
                            else eq.measures.cap_extra_base_meur / eq.measures.mei_base_meur))),
    )

    contributions = MappingProxyType(
        demand.net_contributions(eq.components, calibration.import_weights, eq.imports))
    # Con exportaciones impuestas la senda de largo plazo saldria de supuestos que no
    # generaron ese dato: no se publica ninguna comparacion entre ambas.
    exports_long_run = None if exo.conditioning.exports is not None else pre.exports_long_run
    values = _indicators(previous, state, exo, volumes, nominal, revenues, eq, close, contributions,
                         long_run_trade=(exports_long_run, eq.imports_long_run))
    return YearRecord(
        period=period, state=state, exogenous=exo, policy=state.effective_policy, volumes=volumes,
        nominal=nominal, revenue=revenues, expenditure=eq.spending, public=close,
        disposable_income=eq.income, household_income_tax=eq.income_tax,
        social_contributions=eq.contributions, household_other_income=eq.other_income,
        business_surplus=eq.surplus, vat_incidence=eq.vat, corporate_tax_incidence=eq.corporate,
        contributions_to_gdp=contributions, solver_iterations=iterations, values=values,
        pensions=pre.pensions, contribution_measures=eq.measures, employer_incidence=eq.employer)


def _indicators(previous, s, exo, v, n, r, eq, close, contributions, *, long_run_trade
                ) -> Mapping[str, float | None]:
    """Indicadores desglosados. No hay indice agregado."""
    e = eq.spending

    def growth(now: float, before: float) -> float:
        return 100.0 * (now / before - 1.0)

    def share(amount: float) -> float:
        return 100.0 * amount / n.gdp

    productivity = labour.productivity_per_hour_eur(s.gdp, s.employment_ths, s.hours_per_worker)
    previous_productivity = labour.productivity_per_hour_eur(
        previous.gdp, previous.employment_ths, previous.hours_per_worker)
    per_capita = None if exo.population_ths is None else s.gdp * 1000.0 / exo.population_ths

    # d[t]-d[t-1] = intereses + efecto crecimiento nominal - saldo primario + SFA
    nominal_growth = n.gdp / previous.nominal_gdp - 1.0
    interest_pp = share(e.interest)
    growth_pp = -previous.debt_ratio_pct * nominal_growth / (1.0 + nominal_growth)
    primary_pp = -close.pct_of_gdp("primary_balance")
    sfa_pp = share(close.sfa)

    values = {
        "gdp_real_meur_2025": s.gdp,
        "gdp_real_growth_pct": growth(s.gdp, previous.gdp),
        "potential_gdp_meur_2025": s.potential,
        "potential_growth_pct": growth(s.potential, previous.potential),
        "output_gap_pct": 100.0 * s.gap,
        "gdp_nominal_meur": n.gdp,
        "gdp_nominal_growth_pct": 100.0 * nominal_growth,
        "gdp_per_capita_eur_2025": per_capita,
        "consumption_real_meur_2025": v.household_consumption,
        "government_consumption_real_meur_2025": v.government_consumption,
        "private_investment_real_meur_2025": v.private_investment,
        "government_investment_real_meur_2025": v.government_investment,
        "inventories_real_meur_2025": v.inventories,
        "exports_real_meur_2025": v.exports,
        "imports_real_meur_2025": v.imports,
        "exports_long_run_real_meur_2025": long_run_trade[0],
        "imports_long_run_real_meur_2025": long_run_trade[1],
        "exports_deviation_from_long_run_pct": (
            None if long_run_trade[0] is None else 100.0 * (v.exports / long_run_trade[0] - 1.0)),
        "imports_deviation_from_long_run_pct": 100.0 * (v.imports / long_run_trade[1] - 1.0),
        "imports_gdp_pct": share(n.imports),
        "exports_gdp_pct": share(n.exports),
        "net_exports_gdp_pct": share(n.exports - n.imports),
        "relative_price_domestic_foreign": s.pd / s.foreign_price,
        "domestic_demand_net_of_imports_meur_2025": s.gdp - contributions["exports"],
        "exports_net_of_import_content_meur_2025": contributions["exports"],
        "private_capital_meur_2025": s.private_capital,
        "public_capital_meur_2025": s.public_capital,
        "private_capital_vs_reference": s.private_capital / s.private_capital_reference,
        "public_capital_vs_reference": s.public_capital / s.public_capital_reference,
        "labour_force_ths": s.labour_force_ths,
        "employment_ths": s.employment_ths,
        "unemployment_pct": s.unemployment_pct,
        "productivity_per_hour_eur_2025": productivity,
        "productivity_growth_pct": growth(productivity, previous_productivity),
        "wage_nominal_eur": s.wage_eur,
        "wage_growth_pct": s.wage_growth_pct,
        "wage_real_eur_2025": s.wage_eur / (s.pd * s.vat_wedge * s.energy_wedge),
        "compensation_meur": s.compensation,
        "business_surplus_meur": eq.surplus,
        "disposable_income_meur": eq.income,
        "disposable_income_real_meur_2025": s.real_disposable_income,
        "operational_saving_indicator_pct": s.saving_indicator_pct,
        "inflation_cpi_pct": s.cpi_inflation_pct,
        "inflation_domestic_pct": s.domestic_inflation_pct,
        "inflation_gdp_deflator_pct": growth(s.gdp_deflator, previous.gdp_deflator),
        "price_level_consumption": s.pd * s.vat_wedge * s.energy_wedge,
        "gdp_deflator": s.gdp_deflator,
        "long_rate_pct": s.long_rate_pct,
        "implicit_rate_pct": s.implicit_rate_pct,
        "vat_policy_burden_gdp_pct": share(eq.vat.total),
        "vat_on_consumers_gdp_pct": share(eq.vat.consumers),
        "vat_on_household_owners_gdp_pct": share(eq.vat.household_owners),
        "vat_on_firms_retained_gdp_pct": share(eq.vat.firms_retained),
        "vat_on_corporate_tax_offset_gdp_pct": share(eq.vat.government_corporate_tax_offset),
        "revenue_meur": r.total,
        "expenditure_meur": e.total,
        "interest_meur": e.interest,
        "balance_meur": close.balance,
        "primary_balance_meur": close.primary_balance,
        "sfa_meur": close.sfa,
        "debt_meur": close.debt,
        "revenue_gdp_pct": share(r.total),
        "social_contributions_gdp_pct": share(r.social_contributions),
        "expenditure_gdp_pct": share(e.total),
        "interest_gdp_pct": interest_pp,
        "balance_gdp_pct": close.pct_of_gdp("balance"),
        "primary_balance_gdp_pct": close.pct_of_gdp("primary_balance"),
        "debt_gdp_pct": s.debt_ratio_pct,
        "debt_change_pp": s.debt_ratio_pct - previous.debt_ratio_pct,
        "debt_change_interest_pp": interest_pp,
        "debt_change_nominal_growth_pp": growth_pp,
        "debt_change_primary_deficit_pp": primary_pp,
        "debt_change_sfa_pp": sfa_pp,
        "debt_stabilising_primary_balance_gdp_pct": interest_pp + growth_pp + sfa_pp,
    }
    for name, value in values.items():
        if value is not None:
            require_number(value, name)  # NaN o infinito detienen la simulacion
    return MappingProxyType(values)


def period_labels(mode: Mode, base_year: int, steps: int) -> tuple[str, ...]:
    if mode is Mode.TEST:
        return tuple(f"t{k}" for k in range(1, steps + 1))
    return tuple(str(base_year + k) for k in range(1, steps + 1))


def _resolve_exogenous(
    inputs: ExogenousInputs, initial: InitialState, labels: tuple[str, ...]
) -> tuple[YearExogenous, ...]:
    steps = len(labels)
    anchors = {"labour_force_ths": initial.labour_force_ths, "hours_per_worker": initial.hours_per_worker}
    resolved = {name: item.resolve(steps, anchors.get(name)) for name, item in inputs.series.items()}
    unknown = sorted(set(inputs.shocks) - set(labels))
    if unknown:
        raise ValidationError(f"shocks en periodos fuera del horizonte: {unknown}")
    population = resolved.pop("population_ths", None)
    plan = inputs.pensions
    if plan is not None and (inputs.mode is not Mode.EXPERIMENTAL or initial.year != BASE_YEAR):
        raise OutOfScopeError("el modulo de pensiones solo se inicializa en 2025 y en modo experimental")
    measures = inputs.contributions
    if measures is not None and (inputs.mode is not Mode.EXPERIMENTAL or initial.year != BASE_YEAR):
        raise OutOfScopeError("los ingresos legislados solo se inicializan en 2025 y en modo experimental")
    return tuple(
        YearExogenous(
            **{name: values[k] for name, values in resolved.items()},
            population_ths=None if population is None else population[k],
            shock=inputs.shocks.get(label, NO_SHOCK),
            pensions=None if plan is None else plan.year(label),
            contributions=None if measures is None else measures.year(label))
        for k, label in enumerate(labels))


def simulate(
    initial_state: InitialState,
    parameters: ModelParameters,
    exogenous_inputs: ExogenousInputs,
    policy_inputs: PolicyInputs,
    years: int = 20,
    *,
    bridge_years: int = 1,
    conditioning: tuple[Conditioning, ...] | None = None,
) -> Trajectory:
    """Trayectoria anual de `bridge_years + years` periodos tras el estado inicial.

    Por defecto: 2026 (puente, sin cambios de politica) y 2027-2046 (20 anios).
    Determinista: no usa aleatoriedad ni lee el reloj. `conditioning` impone
    volumenes periodo a periodo y existe solo para el backtest.
    """
    if years < 1 or bridge_years < 0:
        raise ValidationError("years debe ser >= 1 y bridge_years >= 0")
    steps = bridge_years + years
    mode = exogenous_inputs.mode
    if mode is Mode.EXPERIMENTAL and initial_state.year + steps > LAST_YEAR:
        raise OutOfScopeError(f"el horizonte autorizado termina en {LAST_YEAR}")
    labels = period_labels(mode, initial_state.year, steps)
    exogenous = _resolve_exogenous(exogenous_inputs, initial_state, labels)
    if conditioning is not None:
        if len(conditioning) != steps:
            raise ValidationError("conditioning debe tener un elemento por periodo")
        exogenous = tuple(replace(e, conditioning=c) for e, c in zip(exogenous, conditioning))
        for label, item in zip(labels, conditioning):
            if item.relative_price is None:
                continue
            if mode is not Mode.EXPERIMENTAL or int(label) > BASE_YEAR:
                raise OutOfScopeError(
                    f"{label}: la competitividad observada solo se admite en el backtest (hasta {BASE_YEAR}); "
                    "hacia delante es endogena")
            require_positive(item.relative_price, f"{label}.precio_relativo_observado")
    policy = effective_path(policy_inputs.decided_path(labels, bridge_years))

    start, calibration = initial_dynamic_state(initial_state, parameters)
    reference_revenue = initial_state.accounts.revenue
    state, records = start, []
    shocked_before = False
    for k, label in enumerate(labels):
        record = step(state, calibration, reference_revenue, parameters, exogenous[k], policy[k], label)
        require_identities(record, state, calibration, parameters)
        disturbed = (exogenous[k].shock.active or shocked_before
                     or dict(record.policy) != dict(state.effective_policy))
        record = replace(record, warnings=run_warnings(record, records, initial_state, disturbed=disturbed))
        records.append(record)
        shocked_before = exogenous[k].shock.active
        state = record.state

    return Trajectory(
        status=STATUS[mode], scenario_id=exogenous_inputs.scenario_id, policy_label=policy_inputs.label,
        initial_period="t0" if mode is Mode.TEST else str(initial_state.year), initial_state=start,
        calibration=calibration, parameters=parameters, records=tuple(records),
        reference_revenue=reference_revenue, reference_expenditure=initial_state.accounts.expenditure)
