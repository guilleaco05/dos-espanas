"""Incidencia de los impuestos de politica: quien paga cada euro de recaudacion ex ante.

IVA:        T = consumidores (precio) + propietarios hogares (menor renta)
                + empresas (menor beneficio retenido) + Hacienda (menor Sociedades)
Sociedades: T = propietarios hogares + empresas
IRPF:       lo paga integro la renta disponible de los hogares.

`chi` es la parte del IVA que va a precios. El resto reduce el excedente
empresarial, que se reparte con la proporcion hogares/empresas calibrada en 2025.
La parte de Hacienda es la perdida de Sociedades por la menor base. Los importes
son negativos si el impuesto baja. No se repercute nada sobre salarios por esta
via: no hay base en el modelo para hacerlo.
"""

from __future__ import annotations

from dataclasses import dataclass

from nucleo_contable.schema import ValidationError


@dataclass(frozen=True)
class VatIncidence:
    total: float  # recaudacion ex ante, M EUR corrientes
    consumers: float
    household_owners: float
    firms_retained: float
    government_corporate_tax_offset: float

    @property
    def firm_margins(self) -> float:
        """Parte no trasladada a precios."""
        return self.total - self.consumers

    @property
    def residual(self) -> float:
        return self.total - (self.consumers + self.household_owners + self.firms_retained
                             + self.government_corporate_tax_offset)


@dataclass(frozen=True)
class CorporateTaxIncidence:
    total: float
    household_owners: float
    firms_retained: float


def vat_price_wedge(vat_policy_pp: float, *, gdp_volume: float, consumption_volume: float, chi: float) -> float:
    """V = 1 + chi * (z/100) * Y/C: el precio recauda exactamente chi * z * PIB_d.

    Depende del NIVEL de la medida (al retirarla V vuelve a 1) y usa el consumo del
    propio anio, por lo que se resuelve junto con la demanda.
    """
    return 1.0 + chi * vat_policy_pp / 100.0 * gdp_volume / consumption_volume


def split_vat(
    total: float, *, consumer_price_content: float, household_share: float, corporate_tax_offset: float,
) -> VatIncidence:
    if not 0.0 <= household_share <= 1.0:
        raise ValidationError(f"parte de los hogares en el excedente fuera de 0-1: {household_share:.3f}")
    margins = total - consumer_price_content
    owners = household_share * margins
    return VatIncidence(
        total=total, consumers=consumer_price_content, household_owners=owners,
        firms_retained=margins - owners - corporate_tax_offset,
        government_corporate_tax_offset=corporate_tax_offset)


def split_corporate_tax(total: float, household_share: float) -> CorporateTaxIncidence:
    return CorporateTaxIncidence(total, household_share * total, (1.0 - household_share) * total)


def business_surplus(*, gdp_ex_vat_wedge: float, compensation: float, vat_margin_burden: float) -> float:
    """Excedente (incl. rentas mixtas y otros impuestos netos) antes de Sociedades.

    PIB_nom = remuneracion + IVA de politica ex ante + excedente.
    """
    return gdp_ex_vat_wedge - compensation - vat_margin_burden
