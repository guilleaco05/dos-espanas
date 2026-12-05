"""Carga del estado contable desde el panel sellado `core_v2`.

Solo hay estado observado hasta 2025. Antes de leer se comprueba que el panel y
el catalogo son la version aprobada y que los originales usados no han cambiado.
Ninguna cifra esta escrita en el codigo.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from .accounts import DemandVolumes, residual_other_income
from .debt import implicit_rate_pct, observed_sfa
from .fiscal import ExpenditureLines, RevenueLines, residual_line
from .schema import (
    UNIT_MEUR,
    UNIT_PCT,
    DerivedValue,
    MissingValueError,
    Observation,
    Origin,
    OutOfScopeError,
    Provenance,
    ReferenceDataError,
    ValidationError,
)

ROOT = Path(__file__).resolve().parents[1]
REFERENCE_LOCK = Path(__file__).with_name("core_v2_reference.json")
PANEL_DIR = Path("data/processed/core_v2")
BASE_YEAR = 2025
FIRST_ACCOUNT_YEAR = 1996  # exige la deuda del anio anterior

ACCOUNT_VARIABLES: tuple[str, ...] = (
    "gdp_nominal_meur",
    "household_consumption_nominal_meur",
    "gov_consumption_nominal_meur",
    "final_consumption_nominal_meur",
    "gfcf_nominal_meur",
    "gross_capital_formation_nominal_meur",
    "exports_nominal_meur",
    "imports_nominal_meur",
    "compensation_employees_meur",
    "household_disposable_income_meur",
    "gov_revenue_meur",
    "gov_vat_meur",
    "gov_pit_meur",
    "gov_cit_meur",
    "gov_social_contributions_meur",
    "gov_expenditure_meur",
    "gov_investment_meur",
    "gov_social_benefits_meur",
    "gov_subsidies_meur",
    "gov_interest_meur",
    "gov_net_lending_meur",
    "gov_debt_meur",
)
#: Solo para el ancla de calibracion de las prestaciones en 2025.
ANCHOR_VARIABLES: tuple[str, ...] = ("employment_ths", "unemployment_ths")


def normalised_sha256(path: Path) -> str:
    """SHA-256 con finales de linea LF (Git con autocrlf no altera el sello)."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def verify_reference(root: Path = ROOT, lock_path: Path = REFERENCE_LOCK) -> None:
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    for relative, expected in lock["files_sha256_lf"].items():
        path = root / relative
        if not path.is_file():
            raise ReferenceDataError(f"falta el fichero de referencia {relative}")
        if normalised_sha256(path) != expected:
            raise ReferenceDataError(f"{relative} no coincide con la version sellada de core_v2")


@dataclass(frozen=True)
class Panel:
    root: Path
    rows: Mapping[int, Mapping[str, str]]
    catalog: Mapping[str, dict]

    def observation(self, variable_id: str, year: int) -> Observation:
        if year > BASE_YEAR:
            raise OutOfScopeError(f"{year}: la Fase 1 solo usa datos observados hasta {BASE_YEAR}")
        entry = self.catalog.get(variable_id)
        if entry is None:
            raise MissingValueError(f"{variable_id}: no esta en el catalogo")
        text = self.rows.get(year, {}).get(variable_id, "")
        if not text.strip():
            raise MissingValueError(f"{variable_id}[{year}]: sin dato en core_v2 (no se sustituye por cero)")
        source = entry.get("procedencia")
        if entry["origen"] != Origin.OBSERVED.value or source is None:
            raise ValidationError(f"{variable_id}: el estado solo admite series observadas con procedencia")
        return Observation(
            variable_id=variable_id,
            period=year,
            value=float(text),
            unit=entry["unidad"],
            definition=entry["definicion"],
            method_code=entry["codigo"],
            origin=Origin.OBSERVED,
            source_flag=entry["marcas_por_anio"].get(str(year), ""),
            provenance=Provenance(
                organisation=source["organismo"],
                url=source["url"],
                raw_file=source["fichero"],
                sha256=source["sha256"],
                downloaded_utc=source["fecha_descarga_utc"],
                source_updated=source["actualizacion_fuente"],
            ),
        )


def verify_raw_sources(root: Path, observations: Mapping[str, Observation]) -> None:
    expected = {o.provenance.raw_file: o.provenance.sha256 for o in observations.values()}
    for relative, digest in expected.items():
        if hashlib.sha256((root / relative).read_bytes()).hexdigest() != digest.lower():
            raise ReferenceDataError(f"el original {relative} no coincide con su SHA-256")


def load_panel(root: Path = ROOT, lock_path: Path = REFERENCE_LOCK) -> Panel:
    verify_reference(root, lock_path)
    text = (root / PANEL_DIR / "core_annual_wide.csv").read_text(encoding="utf-8")
    rows = {int(r["year"]): MappingProxyType(r) for r in csv.DictReader(io.StringIO(text))}
    catalog = json.loads((root / PANEL_DIR / "core_catalog.json").read_text(encoding="utf-8"))
    return Panel(root=root, rows=MappingProxyType(rows), catalog=MappingProxyType(catalog))


@dataclass(frozen=True)
class AccountingState:
    """Cierre contable de un anio observado. No contiene variables dinamicas."""

    year: int
    observations: Mapping[str, Observation]
    derived: Mapping[str, DerivedValue]
    previous_debt: Observation
    #: Volumenes a precios del propio anio (en 2025 coinciden con la base del modelo).
    demand: DemandVolumes
    revenue: RevenueLines
    expenditure: ExpenditureLines

    def observed(self, variable_id: str) -> float:
        return self.observations[variable_id].value

    def derived_value(self, name: str) -> float:
        return self.derived[name].value


def build_accounting_state(panel: Panel, year: int) -> AccountingState:
    if not FIRST_ACCOUNT_YEAR <= year <= BASE_YEAR:
        raise OutOfScopeError(f"{year}: solo hay cuentas para {FIRST_ACCOUNT_YEAR}-{BASE_YEAR}")
    obs = {v: panel.observation(v, year) for v in ACCOUNT_VARIABLES}
    previous = panel.observation("gov_debt_meur", year - 1)
    for item in obs.values():
        if item.unit != UNIT_MEUR:
            raise ValidationError(f"{item.variable_id}: unidad inesperada {item.unit!r}")
    verify_raw_sources(panel.root, {**obs, "gov_debt_meur_previous": previous})

    def v(name: str) -> float:
        return obs[name].value

    derived: dict[str, DerivedValue] = {}

    def derive(name: str, value: float, formula: str, inputs: tuple[str, ...], unit: str = UNIT_MEUR) -> float:
        derived[name] = DerivedValue(name, value, unit, formula, inputs)
        return value

    inventories = derive(
        "inventories_meur", v("gross_capital_formation_nominal_meur") - v("gfcf_nominal_meur"),
        "P5G - P51G", ("gross_capital_formation_nominal_meur", "gfcf_nominal_meur"))
    private_investment = derive(
        "private_investment_meur", v("gfcf_nominal_meur") - v("gov_investment_meur"),
        "FBCF total - FBCF de las AAPP", ("gfcf_nominal_meur", "gov_investment_meur"))
    revenue_other = derive(
        "revenue_other_meur",
        residual_line(v("gov_revenue_meur"), v("gov_vat_meur"), v("gov_pit_meur"), v("gov_cit_meur"),
                      v("gov_social_contributions_meur")),
        "TR - D211 - D51A_C1 - D51B_C2 - D61 (residuo puente)",
        ("gov_revenue_meur", "gov_vat_meur", "gov_pit_meur", "gov_cit_meur", "gov_social_contributions_meur"))
    expenditure_other = derive(
        "expenditure_other_meur",
        residual_line(v("gov_expenditure_meur"), v("gov_consumption_nominal_meur"), v("gov_investment_meur"),
                      v("gov_social_benefits_meur"), v("gov_subsidies_meur"), v("gov_interest_meur")),
        "TE - P3_S13 - P51G - D62 - D3 - D41 (residuo puente)",
        ("gov_expenditure_meur", "gov_consumption_nominal_meur", "gov_investment_meur",
         "gov_social_benefits_meur", "gov_subsidies_meur", "gov_interest_meur"))
    derive(
        "household_other_income_meur",
        residual_other_income(
            disposable=v("household_disposable_income_meur"), compensation=v("compensation_employees_meur"),
            social_benefits=v("gov_social_benefits_meur"), household_income_tax=v("gov_pit_meur"),
            social_contributions=v("gov_social_contributions_meur")),
        "YD - COMP - D62 + D51A_C1 + D61 (residuo puente)",
        ("household_disposable_income_meur", "compensation_employees_meur", "gov_social_benefits_meur",
         "gov_pit_meur", "gov_social_contributions_meur"))
    derive(
        "debt_stock_flow_adjustment_meur",
        observed_sfa(v("gov_debt_meur"), previous.value, v("gov_net_lending_meur")),
        "D[t] - D[t-1] + B9 (residuo)", ("gov_debt_meur", "gov_net_lending_meur"))
    derive(
        "implicit_interest_rate_pct", implicit_rate_pct(v("gov_interest_meur"), previous.value),
        "100 * D41 / D[t-1]", ("gov_interest_meur", "gov_debt_meur"), UNIT_PCT)

    demand = DemandVolumes(
        household_consumption=v("household_consumption_nominal_meur"),
        government_consumption=v("gov_consumption_nominal_meur"),
        private_investment=private_investment,
        government_investment=v("gov_investment_meur"),
        inventories=inventories,
        exports=v("exports_nominal_meur"),
        imports=v("imports_nominal_meur"),
    )
    revenue = RevenueLines(
        vat=v("gov_vat_meur"), household_income_tax=v("gov_pit_meur"), corporate_tax=v("gov_cit_meur"),
        social_contributions=v("gov_social_contributions_meur"), other=revenue_other)
    expenditure = ExpenditureLines(
        government_consumption=v("gov_consumption_nominal_meur"), government_investment=v("gov_investment_meur"),
        social_benefits=v("gov_social_benefits_meur"), subsidies=v("gov_subsidies_meur"),
        interest=v("gov_interest_meur"), other=expenditure_other,
        extraordinary=0.0)  # el gasto observado ya esta en las demas partidas
    return AccountingState(
        year=year, observations=MappingProxyType(obs), derived=MappingProxyType(derived),
        previous_debt=previous, demand=demand, revenue=revenue, expenditure=expenditure)


def unemployment_anchor(panel: Panel) -> DerivedValue:
    """u_2025 sin redondear. Es un ancla de calibracion, no un bloque laboral."""
    employed = panel.observation("employment_ths", BASE_YEAR)
    unemployed = panel.observation("unemployment_ths", BASE_YEAR)
    verify_raw_sources(panel.root, {o.variable_id: o for o in (employed, unemployed)})
    return DerivedValue(
        "unemployment_anchor_pct", 100.0 * unemployed.value / (employed.value + unemployed.value),
        UNIT_PCT, "100 * parados / (ocupados + parados), LFS 15-74", ANCHOR_VARIABLES)


def load_state_2025(root: Path = ROOT) -> AccountingState:
    return build_accounting_state(load_panel(root), BASE_YEAR)
