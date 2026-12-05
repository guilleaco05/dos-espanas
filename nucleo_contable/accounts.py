"""PIB, componentes, precios (identidad), renta de hogares y ahorro operativo.

Especificacion spec-0.2, secciones 1.5, 3.8 y 7.1. Solo identidades: aqui no hay
ecuaciones de comportamiento. `Pd`, `V` y `N` son entradas.
"""

from __future__ import annotations

from dataclasses import dataclass, fields

from .schema import (
    ENGINE_TOLERANCE_MEUR,
    IdentityError,
    require_non_negative,
    require_number,
    require_positive,
)


@dataclass(frozen=True)
class DemandVolumes:
    """Componentes de demanda en millones de euros a precios de 2025."""

    household_consumption: float
    government_consumption: float
    private_investment: float
    government_investment: float
    inventories: float  # variacion de existencias y objetos valiosos: puede ser negativa
    exports: float
    imports: float

    def __post_init__(self) -> None:
        for item in fields(self):
            check = require_number if item.name == "inventories" else require_non_negative
            check(getattr(self, item.name), item.name)

    @property
    def gdp(self) -> float:
        return (
            self.household_consumption + self.government_consumption + self.private_investment
            + self.government_investment + self.inventories + self.exports - self.imports
        )


@dataclass(frozen=True)
class Prices:
    """Precio interior `pd` y cunas sobre el consumo de hogares (base 2025 = 1)."""

    pd: float
    vat_wedge: float  # V
    energy_wedge: float  # N

    def __post_init__(self) -> None:
        for item in fields(self):
            require_positive(getattr(self, item.name), item.name)

    @property
    def consumption_ex_energy(self) -> float:  # Pcx = Pd*V
        return self.pd * self.vat_wedge

    @property
    def consumption(self) -> float:  # Pc = Pd*V*N
        return self.pd * self.vat_wedge * self.energy_wedge


BASE_PRICES_2025 = Prices(pd=1.0, vat_wedge=1.0, energy_wedge=1.0)


@dataclass(frozen=True)
class NominalAccounts:
    """Cuentas a precios corrientes, millones de euros."""

    household_consumption: float
    government_consumption: float
    private_investment: float
    government_investment: float
    inventories: float
    exports: float
    imports: float
    gdp: float  # PIB_nom
    gdp_ex_vat_wedge: float  # PIB_d = Pd*Y
    gdp_deflator: float  # Pgdp

    @property
    def gdp_by_demand(self) -> float:
        return (
            self.household_consumption + self.government_consumption + self.private_investment
            + self.government_investment + self.inventories + self.exports - self.imports
        )


def nominal_accounts(
    real_gdp: float,
    volumes: DemandVolumes,
    prices: Prices,
    *,
    volume_tolerance: float = ENGINE_TOLERANCE_MEUR,
) -> NominalAccounts:
    """Valora la demanda y comprueba las dos expresiones del PIB nominal.

    `volume_tolerance` solo se amplia para datos de origen redondeados. El residuo
    de volumen admitido se arrastra al comparar ambas expresiones nominales.
    """
    y = require_positive(real_gdp, "real_gdp")
    tolerance = require_non_negative(volume_tolerance, "volume_tolerance")
    volume_residual = volumes.gdp - y
    if abs(volume_residual) > tolerance:
        raise IdentityError(
            f"Y = C+G+IP+IG+EXIST+X-M no se cumple: residuo {volume_residual:.6f} M EUR"
        )
    pd = prices.pd
    consumption = prices.consumption * volumes.household_consumption
    imports = pd * volumes.imports + (
        prices.consumption - prices.consumption_ex_energy
    ) * volumes.household_consumption
    gdp_by_wedge = pd * y + pd * (prices.vat_wedge - 1.0) * volumes.household_consumption
    result = NominalAccounts(
        household_consumption=consumption,
        government_consumption=pd * volumes.government_consumption,
        private_investment=pd * volumes.private_investment,
        government_investment=pd * volumes.government_investment,
        inventories=pd * volumes.inventories,
        exports=pd * volumes.exports,
        imports=imports,
        gdp=gdp_by_wedge,
        gdp_ex_vat_wedge=pd * y,
        gdp_deflator=gdp_by_wedge / y,
    )
    gap = result.gdp_by_demand - result.gdp - pd * volume_residual
    if abs(gap) > ENGINE_TOLERANCE_MEUR:
        raise IdentityError(f"PIB nominal por demanda y por cuna difieren en {gap:.6f} M EUR")
    return result


# --- renta de hogares -----------------------------------------------------------
def disposable_income(
    *,
    compensation: float,
    social_benefits: float,
    household_income_tax: float,
    social_contributions: float,
    other_income: float,
) -> float:
    """YD = COMP + BEN - IRPF - COTIZ + resto (nominal)."""
    return (
        require_non_negative(compensation, "compensation")
        + require_non_negative(social_benefits, "social_benefits")
        - require_non_negative(household_income_tax, "household_income_tax")
        - require_non_negative(social_contributions, "social_contributions")
        + require_number(other_income, "other_income")
    )


def residual_other_income(
    *,
    disposable: float,
    compensation: float,
    social_benefits: float,
    household_income_tax: float,
    social_contributions: float,
) -> float:
    """Residuo puente de YD; no tiene interpretacion economica."""
    explained = disposable_income(
        compensation=compensation,
        social_benefits=social_benefits,
        household_income_tax=household_income_tax,
        social_contributions=social_contributions,
        other_income=0.0,
    )
    return require_number(disposable, "disposable") - explained


@dataclass(frozen=True)
class OperationalSavingIndicator:
    """Indicador puente PROVISIONAL del modelo.

    No es una tasa estadistica de ahorro de los hogares: combina renta del sector
    S14 con consumo de S14+S15 y omite el ajuste por derechos de pension (D8).
    No debe compararse con B8G/B6G.
    """

    operational_saving_indicator_pct: float

    provisional: bool = True
    comparable_with_official_statistics: bool = False
    label: str = "Indicador operativo provisional (no es la tasa de ahorro de los hogares)"

    def __post_init__(self) -> None:
        require_number(self.operational_saving_indicator_pct, "operational_saving_indicator_pct")
        if not self.provisional or self.comparable_with_official_statistics:
            raise ValueError("El indicador operativo es provisional y no comparable por definicion")


def operational_saving_indicator(
    *, real_consumption: float, consumption_price: float, nominal_disposable_income: float
) -> OperationalSavingIndicator:
    """100 * (1 - Pc*C / YD). Exige el deflactor del consumo de forma explicita."""
    consumption = require_non_negative(real_consumption, "real_consumption") * require_positive(
        consumption_price, "consumption_price"
    )
    income = require_positive(nominal_disposable_income, "nominal_disposable_income")
    return OperationalSavingIndicator(100.0 * (1.0 - consumption / income))
