"""Controles anuales (spec 7): identidades (parada) y avisos (sin recortar nada).

Las identidades se recalculan desde los valores del registro y el estado anterior.
Muchas se cumplen por construccion: detectan errores de programacion, no validan
la economia. Por eso existen ademas los avisos de comportamiento.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from nucleo_contable.checks import CheckResult, check_equal, require_all
from nucleo_contable.schema import ENGINE_TOLERANCE_MEUR

from .cohorts import RETIREMENT_ENTRY_MAX_AGE, block
from .contributions import solidarity_quota_share


def identity_results(record, previous, calibration, p) -> tuple[CheckResult, ...]:
    s, v, n, close = record.state, record.volumes, record.nominal, record.public
    tol, fine = ENGINE_TOLERANCE_MEUR, 1e-8
    pc = s.pd * s.vat_wedge * s.energy_wedge
    consumption_nominal = pc * v.household_consumption
    imports_nominal = s.pd * v.imports + (pc - s.pd * s.vat_wedge) * v.household_consumption
    gdp_by_demand = (consumption_nominal + s.pd * (
        v.government_consumption + v.private_investment + v.government_investment + v.inventories + v.exports)
        - imports_nominal)
    r, e = record.revenue, record.expenditure
    revenue_sum = r.vat + r.household_income_tax + r.corporate_tax + r.social_contributions + r.other
    spending_sum = (e.government_consumption + e.government_investment + e.social_benefits + e.subsidies
                    + e.interest + e.other + e.extraordinary)
    employer_cost = (0.0 if record.contribution_measures is None
                     else record.contribution_measures.public_employer_meur)
    employer = record.employer_incidence
    # De las cotizaciones ingresadas, la parte que soportan las empresas no sale de los hogares.
    income = (s.compensation + e.social_benefits - r.household_income_tax - (r.social_contributions - employer.total)
              + record.household_other_income + e.extraordinary + employer_cost)
    vat, corporate = record.vat_incidence, record.corporate_tax_incidence
    vat_total = record.policy["iva"] / 100.0 * s.pd * s.gdp
    margins = vat_total - s.pd * (s.vat_wedge - 1.0) * v.household_consumption
    other_income = (calibration.household_surplus_share * record.business_surplus - corporate.household_owners
                    + calibration.household_other_fixed_ratio * s.pd * s.gdp)
    weighted = sum(weight * getattr(v, name) for name, weight in calibration.import_weights.items())
    observed_price = record.exogenous.conditioning.relative_price
    trade_price = ((previous.pd / previous.foreign_price if observed_price is None else observed_price)
                   / calibration.reference_lagged_relative_price)
    price_change = math.log(trade_price) - math.log(previous.trade_price_ratio)
    foreign_shock = record.exogenous.shock.foreign_demand_log
    foreign_log = math.log(s.foreign_demand_index) + foreign_shock
    exports_adjustment = (
        (1.0 - p["lambda_x"]) * previous.exports_adjustment
        + (p["eps_xd"] - p["eps_xd_lr"]) * (foreign_log - previous.foreign_demand_effective_log)
        - (p["eta_x"] - p["eta_x_lr"]) * price_change)
    imports_adjustment = (
        (1.0 - p["lambda_m"]) * previous.imports_adjustment
        + (p["eps_md"] - p["eps_md_lr"]) * math.log(weighted / previous.import_demand_weighted)
        + (p["eta_m"] - p["eta_m_lr"]) * price_change)
    imports_equation = (calibration.reference_imports
                        * (weighted / calibration.reference_weighted_demand) ** p["eps_md_lr"]
                        * trade_price ** p["eta_m_lr"] * math.exp(imports_adjustment))
    imposed_exports = record.exogenous.conditioning.exports
    exports_equation = imposed_exports if imposed_exports is not None else (
        calibration.reference_exports * s.foreign_demand_index ** p["eps_xd_lr"] * trade_price ** -p["eta_x_lr"]
        * math.exp(p["eps_xd_lr"] * foreign_shock + exports_adjustment))
    debt_decomposition = sum(record.values[k] for k in (
        "debt_change_interest_pp", "debt_change_nominal_growth_pp", "debt_change_primary_deficit_pp",
        "debt_change_sfa_pp"))

    def check(name, computed, expected, tolerance=tol):
        return check_equal(name, computed, expected, tolerance, independent=False)

    pension_checks = ()
    if record.pensions is not None:
        item, accounts = record.exogenous.pensions, record.pensions
        revaluation = item.assumptions.revaluation_pct(previous.cpi_inflation_pct)
        factor = 1.0 + p["theta_ben"] * (s.unemployment_pct - calibration.unemployment_reference_pct) / 100.0
        other = (calibration.spending.social_benefits * factor
                 - item.base_total_meur / calibration.potential) * s.pd * s.potential
        revaluation_index = previous.pension_revaluation_index * (1 + revaluation / 100)
        composition = item.composition_pct if accounts.cohort is None else accounts.composition_pct
        index = previous.pension_average_index * (1 + revaluation / 100) * (1 + composition / 100)
        pension_checks = (
            check("pensiones_indice_media", index, s.pension_average_index, fine),
            check("pensiones_indice_revalorizacion", revaluation_index, s.pension_revaluation_index, fine),
            check("pensiones_gasto_por_bloques",
                  (item.volume_meur["contributivas_ss"] * index if accounts.cohort is None
                   else accounts.cohort.payroll) + item.volume_meur["clases_pasivas"] * index
                  + item.volume_meur["no_contributivas"] * revaluation_index, accounts.total),
            check("prestaciones_sin_doble_conteo", accounts.total + other, e.social_benefits),
        )

    cohort_checks = ()
    if record.pensions is not None and record.pensions.cohort is not None:
        cohort_checks = _cohort_identities(record, previous, check)

    measure_checks = ()
    if record.contribution_measures is not None:
        item, m = record.exogenous.contributions, record.contribution_measures
        data, active = item.data, item.assumptions.measures
        scale, collected = item.assumptions.excess_mass_scale, item.assumptions.collection_ratio
        ratio = s.compensation / calibration.reference_bases.social_contributions
        mei_extra = (data.mei_rate(item.year) - data.mei_rate(2025)) / 100 if "mei" in active else 0.0
        mass = data.tail.total_eur / 1e6 * data.salary_mass_growth_2025
        quota = solidarity_quota_share(
            data, data.solidarity_rates(item.year if "solidaridad" in active else 2025), m.relative_cap, scale)
        frozen = solidarity_quota_share(data, data.solidarity_rates(2025), 1.0, scale)
        measure_checks = (
            check("ingresos_tope_indice", item.cap_index(previous.max_base_index, previous.cpi_inflation_pct),
                  s.max_base_index, fine),
            check("ingresos_tope_relativo", s.max_base_index / (s.wage_eur / calibration.reference_wage_eur)
                  if "base_maxima" in active else 1.0, m.relative_cap, fine),
            check("ingresos_mei", mei_extra * item.mei_base_2025_meur * ratio * collected, m.mei_meur),
            check("ingresos_solidaridad", (quota - frozen) * mass * ratio * collected, m.solidarity_meur),
            # Dos caminos distintos: renta de los hogares (reglas 2025) e ingresos publicos por bases.
            check("cotizaciones_sin_doble_conteo", r.social_contributions - m.total_meur
                  - (record.policy["cot_trab"] + record.policy["cot_emp"]) / 100.0 * s.pd * s.gdp,
                  m.frozen_rules_meur),
        )

    employer_checks = ()
    if record.contribution_measures is not None:
        m, item = record.contribution_measures, record.exogenous.contributions
        share = 0.0
        if item.assumptions.public_employer_cost:
            share = (item.data.public_wage_share if item.assumptions.public_wage_share is None
                     else item.assumptions.public_wage_share) * item.data.employer_share(item.year)
        employer_checks = (check("ingresos_coste_aapp_empleadoras", share * m.total_meur, m.public_employer_meur),)

    return cohort_checks + employer_checks + measure_checks + pension_checks + (
        check("pib_volumen_demanda", v.gdp, s.gdp),
        check("pib_nominal_demanda", gdp_by_demand, n.gdp),
        check("pib_nominal_cuna", s.pd * s.gdp + s.pd * (s.vat_wedge - 1.0) * v.household_consumption, n.gdp),
        check("pib_potencial_por_brecha", s.potential * (1.0 + s.gap), s.gdp),
        check("ingresos_suma_partidas", revenue_sum, close.total_revenue),
        check("gastos_suma_partidas", spending_sum, close.total_expenditure),
        check("saldo", revenue_sum - spending_sum, close.balance),
        check("saldo_primario", close.balance + e.interest, close.primary_balance),
        check("intereses", s.implicit_rate_pct / 100.0 * previous.debt, e.interest),
        check("deuda", previous.debt - close.balance + record.exogenous.sfa_pct_gdp / 100.0 * n.gdp, s.debt),
        check("deuda_ratio", 100.0 * s.debt / n.gdp, s.debt_ratio_pct, fine),
        check("renta_disponible", income, record.disposable_income),
        check("salario_por_ocupado", previous.wage_eur * (1.0 + s.wage_growth_pct / 100.0)
              * (s.hours_per_worker / previous.hours_per_worker), s.wage_eur, fine),
        check("pib_potencial_por_oferta", math.exp(
            s.log_efficiency + math.log(s.labour_force_ths * (1.0 - p["u_n"] / 100.0) * s.hours_per_worker)
            + p["alpha_g"] * math.log(previous.public_capital_lag / previous.public_capital_reference_lag)
            + p["alpha_p"] * math.log(previous.private_capital / previous.private_capital_reference)),
              s.potential),
        check("activos_ocupados_parados", s.employment_ths
              + s.labour_force_ths * s.unemployment_pct / 100.0, s.labour_force_ths, fine),
        check("ocupados", s.labour_force_ths * (1.0 - s.unemployment_pct / 100.0), s.employment_ths, fine),
        check("remuneracion", previous.compensation * (s.wage_eur / previous.wage_eur)
              * (s.employment_ths / previous.employment_ths), s.compensation),
        check("ecuacion_importaciones", imports_equation, v.imports),
        check("ecuacion_exportaciones", exports_equation, v.exports),
        check("ajuste_exportaciones", exports_adjustment, s.exports_adjustment, fine),
        check("ajuste_importaciones", imports_adjustment, s.imports_adjustment, fine),
        check("aportaciones_al_pib", sum(record.contributions_to_gdp.values()), s.gdp),
        check("iva_precio_recauda_chi", p["chi"] * vat_total,
              s.pd * (s.vat_wedge - 1.0) * v.household_consumption),
        check("iva_incidencia_completa", vat.consumers + vat.household_owners + vat.firms_retained
              + vat.government_corporate_tax_offset, vat_total),
        check("iva_recaudacion_total", vat.total, vat_total),
        check("iva_margenes", vat.firm_margins, margins),
        check("sociedades_incidencia_completa", corporate.household_owners + corporate.firms_retained,
              record.policy["is"] / 100.0 * s.pd * s.gdp),
        check("pib_por_rentas", s.compensation + employer.total + vat_total + record.business_surplus, n.gdp),
        check("cuota_empresarial_no_trasladada", (1.0 - p["rho_emp"]) * record.policy["cot_emp"] / 100.0
              * s.pd * s.gdp, employer.total),
        check("cuota_empresarial_incidencia", employer.household_owners + employer.firms_retained
              + employer.government_corporate_tax_offset, employer.total),
        check("cotizaciones_hogares_y_empresas", record.social_contributions + employer.total,
              r.social_contributions),
        check("renta_no_salarial_hogares", other_income, record.household_other_income),
        check("descomposicion_deuda", debt_decomposition, s.debt_ratio_pct - previous.debt_ratio_pct, 1e-6),
        check("indicador_ahorro", 100.0 * (1.0 - consumption_nominal / record.disposable_income),
              s.saving_indicator_pct, fine),
        check("capital_publico", (1.0 - p["delta_g"]) * previous.public_capital + v.government_investment
              - (1.0 - p["theta_ig"]) * record.policy["ig"] / 100.0 * s.potential, s.public_capital),
        check("capital_publico_referencia", (1.0 - p["delta_g"]) * previous.public_capital_reference
              + calibration.spending.government_investment * s.potential, s.public_capital_reference),
        check("capital_privado", (1.0 - p["delta_p"]) * previous.private_capital + v.private_investment,
              s.private_capital),
        check("capital_privado_referencia", (1.0 - p["delta_p"]) * previous.private_capital_reference
              + calibration.private_investment_ratio * s.potential, s.private_capital_reference),
        check("inflacion_consumo", 100.0 * (pc / (previous.pd * previous.vat_wedge * previous.energy_wedge) - 1.0),
              s.cpi_inflation_pct, fine),
    )


def _cohort_identities(record, previous, check):
    """Pensionistas, gasto y pension media por cohortes, recalculados desde el estado anterior."""
    item, accounts = record.exogenous.pensions, record.pensions
    detail, plan, state = accounts.cohort, item.cohort, record.state
    means_before = previous.cohort_means or plan.base_means
    counts_before = plan.base_counts if item.year == 2026 else plan.flows[item.year - 1].counts
    payroll_before = sum(n * m for n, m in zip(counts_before, means_before)) / 1e6
    counts = plan.flows[item.year].counts
    flow_gap = sum(abs(c.previous - c.deaths - c.other_exits - c.transfers_out + c.transfers_in + c.entries
                       - c.stock) for c in detail.classes.values())
    class_gap = sum(abs(detail.classes[k].stock - item.contributive_by_class[k]) for k in detail.classes)
    history = plan.data.history()
    history.update({2026 + k: v for k, v in enumerate(previous.cohort_history)})
    index, _ = plan.initial_index(item.year, history)
    entry_payroll = sum(
        n * plan.entry_pension(i // 202, (i // 101) % 2, item.year, index)
        for i, n in enumerate(plan.flows[item.year].entries)) / 1e6
    uprating = (1 + accounts.revaluation_pct / 100) * (1 + plan.residual_pct(item.year) / 100)
    staying = payroll_before - detail.total("exit_payroll")
    survivors_only = sum(
        n for i, n in enumerate(plan.flows[item.year].entries)
        if i // 202 == 0 and i % 101 > RETIREMENT_ENTRY_MAX_AGE)
    # Por categoria: stock que enlaza con el anio anterior y nomina que cierra con sus flujos.
    chain_gap = sum(abs(c.previous - sum(counts_before[i] for i in block(k)))
                    for k, c in enumerate(detail.classes.values()))
    class_payroll_gap = 0.0
    for c in detail.classes.values():
        kept = c.previous_payroll - c.exit_payroll - c.transfer_out_payroll + c.transfer_in_payroll
        class_payroll_gap += abs(kept * uprating + c.entry_payroll - c.payroll)
        class_payroll_gap += abs(kept * (uprating - 1) - c.uprating_payroll)
    widow_checks = ()
    if plan.widow_entries is not None:
        widow = detail.classes["viudedad"]
        widow_checks = (
            check("viudedad_altas_segun_fallecimientos", widow.entries,
                  sum(plan.widow_entries[item.year]), 1e-6),
            check("viudedad_sin_traslados", widow.transfers_in + widow.transfers_out, 0.0, 1e-9),
        )
    return widow_checks + (
        check("clase_stock_encadenado", chain_gap, 0.0, 1e-5),
        check("clase_nomina_por_flujos", class_payroll_gap, 0.0, 1e-5),
        check("cohortes_sin_altas_de_jubilacion_tardias", survivors_only, 0.0, 1e-9),
        check("cohortes_flujo_de_pensiones", flow_gap, 0.0, 1e-5),
        check("cohortes_numero_segun_demografia", class_gap, 0.0, 1e-5),
        check("cohortes_traslados_equilibrados", detail.total("transfers_in"), detail.total("transfers_out"), 1e-5),
        check("cohortes_pension_inicial", entry_payroll, detail.total("entry_payroll")),
        check("cohortes_gasto_por_flujos", staying * uprating + entry_payroll, detail.payroll),
        check("cohortes_gasto_por_pension_media",
              sum(n * m for n, m in zip(counts, state.cohort_means)) / 1e6, detail.payroll),
    )


def require_identities(record, previous, calibration, p) -> None:
    require_all(identity_results(record, previous, calibration, p))


@dataclass(frozen=True)
class Warning_:
    period: str
    code: str
    message: str


#: Umbrales de spec 7.2 (hipotesis).
UNEMPLOYMENT_BAND = (3.0, 30.0)
INFLATION_BAND = (-2.0, 8.0)
DEBT_BAND = (20.0, 180.0)
SAVING_BAND = (0.0, 25.0)
MAX_GROWTH = 6.0
MAX_PRODUCTIVITY_CHANGE = 4.0
IMPORT_MARGIN_PP = 5.0


def run_warnings(record, history: Sequence, initial, *, disturbed: bool) -> tuple[Warning_, ...]:
    values, found = record.values, []

    def warn(code: str, message: str) -> None:
        found.append(Warning_(record.period, code, message))

    def band(code: str, name: str, limits: tuple[float, float]) -> None:
        if not limits[0] <= values[name] <= limits[1]:
            warn(code, f"{name}={values[name]:.2f} fuera de [{limits[0]:.2f}, {limits[1]:.2f}]")

    band("paro", "unemployment_pct", UNEMPLOYMENT_BAND)
    band("deuda", "debt_gdp_pct", DEBT_BAND)
    band("ahorro", "operational_saving_indicator_pct", SAVING_BAND)
    low, high = initial.import_share_band_pct
    band("importaciones", "imports_gdp_pct", (low - IMPORT_MARGIN_PP, high + IMPORT_MARGIN_PP))
    if not disturbed:
        if abs(values["gdp_real_growth_pct"]) > MAX_GROWTH:
            warn("crecimiento", f"crecimiento real {values['gdp_real_growth_pct']:.2f} % sin shock")
        band("inflacion_consumo", "inflation_cpi_pct", INFLATION_BAND)
        band("inflacion_interior", "inflation_domestic_pct", INFLATION_BAND)
        if abs(values["productivity_growth_pct"]) > MAX_PRODUCTIVITY_CHANGE:
            warn("productividad", f"productividad observada {values['productivity_growth_pct']:.2f} %")
    # Solo en tramos sin perturbaciones: el salto de un shock y su retorno no son una oscilacion.
    recent = history[-4:]
    quiet = not disturbed and len(recent) == 4 and not any(r.exogenous.shock.active for r in recent)         and all(dict(r.policy) == dict(record.policy) for r in recent)
    if quiet:
        for name in ("output_gap_pct", "inflation_domestic_pct"):
            path = [r.values[name] for r in history[-3:]] + [values[name]]
            steps = [b - a for a, b in zip(path, path[1:])]
            alternating = all(x * y < 0 for x, y in zip(steps, steps[1:]))
            if alternating and abs(steps[-1]) > abs(steps[-2]) > abs(steps[-3]) > 0.05:
                warn("oscilacion", f"{name}: oscilacion creciente")
    return tuple(found)
