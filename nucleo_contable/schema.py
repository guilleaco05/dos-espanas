"""Esquemas, unidades y errores del nucleo contable (Fase 1).

Convenciones: niveles monetarios en millones de euros (sufijo `_meur`), tasas en
porcentaje (`_pct`), indices de precio con base 2025 = 1. Un valor ausente es un
error: nunca se sustituye por cero.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum

UNIT_MEUR = "millones EUR"
UNIT_PCT = "%"
UNIT_THOUSAND_PERSONS = "miles de personas"

#: Redondeo maximo observado en las fuentes (identidad de demanda 1995-2025).
SOURCE_TOLERANCE_MEUR = 0.1 + 1e-6
#: Tolerancia de las identidades calculadas por el propio nucleo.
ENGINE_TOLERANCE_MEUR = 0.01


class AccountingError(Exception):
    """Error base del nucleo contable."""


class ValidationError(AccountingError):
    """Entrada con tipo, rango o forma no admitidos."""


class MissingValueError(ValidationError):
    """Falta un valor obligatorio."""


class IdentityError(AccountingError):
    """Una identidad contable no se cumple."""


class OutOfScopeError(AccountingError):
    """Se ha pedido algo fuera del alcance de la Fase 1."""


class ReferenceDataError(AccountingError):
    """Los datos de referencia no coinciden con la version sellada."""


def require_number(value: object, name: str) -> float:
    """Devuelve `value` como float finito o lanza un error que nombra el campo."""
    if value is None or (isinstance(value, str) and not value.strip()):
        raise MissingValueError(f"{name}: falta el valor (no se sustituye por cero)")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{name}: se esperaba un numero y llego {type(value).__name__}")
    number = float(value)
    if not math.isfinite(number):
        raise ValidationError(f"{name}: valor no finito ({number})")
    return number


def require_positive(value: object, name: str) -> float:
    number = require_number(value, name)
    if number <= 0:
        raise ValidationError(f"{name}: debe ser mayor que cero ({number})")
    return number


def require_non_negative(value: object, name: str) -> float:
    number = require_number(value, name)
    if number < 0:
        raise ValidationError(f"{name}: no puede ser negativo ({number})")
    return number


class Origin(str, Enum):
    OBSERVED = "observado"
    DERIVED = "derivado"
    ASSUMPTION = "supuesto"
    CALIBRATED = "calibrado"


class ParameterKind(str, Enum):
    """Etiquetas de la especificacion, seccion 0."""

    CALIBRATED = "C"
    DIAGNOSTIC = "D"
    HYPOTHESIS = "H"
    ESTIMATED = "E"  # estimacion reducida, no causal
    NULL = "N"


@dataclass(frozen=True)
class Parameter:
    """Parametro del modelo. El nucleo no define valores por defecto."""

    name: str
    value: float | None
    unit: str
    kind: ParameterKind
    basis: str

    def require(self) -> float:
        if self.kind is ParameterKind.NULL:
            raise MissingValueError(f"{self.name}: parametro N, pendiente de fuente")
        return require_number(self.value, self.name)


@dataclass(frozen=True)
class Provenance:
    organisation: str
    url: str
    raw_file: str
    sha256: str
    downloaded_utc: str
    #: Actualizacion del conjunto declarada por la fuente; None si no consta.
    source_updated: str | None
    #: Fecha de publicacion de la observacion: no se capturo en la adquisicion.
    publication_date: str | None = None


@dataclass(frozen=True)
class Observation:
    variable_id: str
    period: int
    value: float
    unit: str
    definition: str
    method_code: str
    origin: Origin
    source_flag: str
    provenance: Provenance

    def __post_init__(self) -> None:
        require_number(self.value, f"{self.variable_id}[{self.period}]")

    @property
    def data_status(self) -> str:
        """`provisional` si la fuente lo marca. Sin marca NO significa definitivo."""
        return "provisional" if "p" in self.source_flag else "sin_marca"


@dataclass(frozen=True)
class DerivedValue:
    name: str
    value: float
    unit: str
    formula: str
    inputs: tuple[str, ...]
    origin: Origin = Origin.DERIVED

    def __post_init__(self) -> None:
        require_number(self.value, self.name)
