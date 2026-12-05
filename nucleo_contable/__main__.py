"""Imprime el cierre contable de 2025. No escribe ficheros.

Uso (desde la raiz):  python -m nucleo_contable
"""

from __future__ import annotations

from . import SPEC_VERSION, __version__
from .accounts import BASE_PRICES_2025, nominal_accounts, operational_saving_indicator
from .checks import require_all, run_state_checks
from .debt import close_public_accounts
from .init_state import load_state_2025
from .schema import SOURCE_TOLERANCE_MEUR


def main() -> int:
    state = load_state_2025()
    gdp = state.observed("gdp_nominal_meur")
    nominal = nominal_accounts(gdp, state.demand, BASE_PRICES_2025, volume_tolerance=SOURCE_TOLERANCE_MEUR)
    close = close_public_accounts(
        state.revenue, state.expenditure, previous_debt=state.previous_debt.value,
        sfa_meur=state.derived_value("debt_stock_flow_adjustment_meur"), nominal_gdp=gdp)

    print(f"Nucleo contable {__version__} ({SPEC_VERSION}) - cierre observado {state.year}, millones EUR")
    provisional = sorted(k for k, o in state.observations.items() if o.data_status == "provisional")
    print(f"Observaciones marcadas provisionales: {len(provisional)} de {len(state.observations)}")

    def table(title: str, rows: list[tuple[str, float]]) -> None:
        print(f"\n{title}")
        for label, value in rows:
            print(f"  {label:<44}{value:>14,.0f}")

    table("PIB por demanda", [
        ("Consumo de hogares", nominal.household_consumption),
        ("Consumo publico", nominal.government_consumption),
        ("Inversion privada (derivada)", nominal.private_investment),
        ("Inversion publica", nominal.government_investment),
        ("Existencias y otros (derivada)", nominal.inventories),
        ("Exportaciones", nominal.exports),
        ("(-) Importaciones", -nominal.imports),
        ("PIB publicado", gdp)])
    r, e = state.revenue, state.expenditure
    table("Ingresos publicos", [
        ("IVA", r.vat), ("Renta de personas y hogares", r.household_income_tax), ("Sociedades", r.corporate_tax),
        ("Cotizaciones", r.social_contributions), ("Resto (residuo puente)", r.other), ("TOTAL", r.total)])
    table("Gastos publicos", [
        ("Consumo publico", e.government_consumption), ("Inversion publica", e.government_investment),
        ("Prestaciones D62, pensiones incluidas", e.social_benefits), ("Subvenciones", e.subsidies),
        ("Intereses", e.interest), ("Resto (residuo puente)", e.other), ("TOTAL", e.total)])
    table("Saldo y deuda", [
        ("Saldo (negativo = deficit)", close.balance), ("Saldo primario", close.primary_balance),
        ("Deuda 2024", close.previous_debt), ("Ajuste deficit-deuda (residuo)", close.sfa),
        ("Deuda 2025", close.debt)])
    print(f"\n  Saldo/PIB {close.pct_of_gdp('balance'):.2f} % | primario/PIB "
          f"{close.pct_of_gdp('primary_balance'):.2f} % | deuda/PIB {close.pct_of_gdp('debt'):.2f} %")
    print(f"  Tipo implicito {state.derived_value('implicit_interest_rate_pct'):.2f} %")

    saving = operational_saving_indicator(
        real_consumption=state.demand.household_consumption, consumption_price=BASE_PRICES_2025.consumption,
        nominal_disposable_income=state.observed("household_disposable_income_meur"))
    print(f"\n{saving.label}: {saving.operational_saving_indicator_pct:.2f} %")

    results = run_state_checks(state)
    print("\nIdentidades")
    for item in results:
        kind = "contraste de datos" if item.independent else "por construccion"
        print(f"  [{'OK' if item.passed else 'FALLA'}] {item.name:<40} residuo {item.residual:>8.4f}  ({kind})")
    require_all(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
