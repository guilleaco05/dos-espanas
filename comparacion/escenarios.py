"""Paises gemelos sobre un unico entorno compartido.

`Environment` es todo lo que NO puede diferir entre paises: estado inicial,
parametros y exogenos (series, shocks y bloques laboral, de pensiones y de
ingresos). Cada pais solo aporta un `PolicyInputs` con los instrumentos del motor.

No hay indice agregado ni ganador: `differences` devuelve filas por periodo e indicador.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType

from motor.engine import Trajectory, simulate
from motor.inputs import (
    INSTRUMENTS,
    ExogenousInputs,
    ModelParameters,
    PolicyChange,
    PolicyInputs,
    Shock,
)
from motor.outputs import UNITS, manifest
from motor.state import InitialState
from nucleo_contable.schema import ValidationError

#: 2026 es el anio puente; los cambios de politica empiezan en 2027.
PERIODS = tuple(str(year) for year in range(2026, 2047))
BRIDGE_YEARS = 1
NEUTRAL = PolicyInputs()


@dataclass(frozen=True)
class Environment:
    initial: InitialState
    parameters: ModelParameters
    exogenous: ExogenousInputs

    def with_shocks(self, shocks: Mapping[str, Shock]) -> "Environment":
        """Otro entorno con esos shocks, comunes a todos los paises que se ejecuten en el."""
        return Environment(self.initial, self.parameters, self.exogenous.with_shocks(shocks))


@dataclass(frozen=True)
class World:
    """Paises simulados en un mismo entorno. Cada trayectoria es independiente."""

    environment: Environment
    environment_sha256: str
    policies: Mapping[str, PolicyInputs]
    trajectories: Mapping[str, Trajectory]

    def __getitem__(self, country: str) -> Trajectory:
        if country not in self.trajectories:
            raise ValidationError(f"pais desconocido: {country!r}")
        return self.trajectories[country]


def environment_fingerprint(environment: Environment, trajectory: Trajectory) -> str:
    """Huella de todo lo compartido: el manifiesto sin la politica, mas el estado inicial."""
    definition = manifest(trajectory, environment.exogenous, NEUTRAL)
    for key in ("politica", "definicion_sha256"):
        del definition[key]
    content = json.dumps(definition, sort_keys=True) + repr(environment.initial)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def run_world(environment: Environment, policies: Mapping[str, PolicyInputs]) -> World:
    if not policies:
        raise ValidationError("hace falta al menos un pais")
    trajectories = {
        country: simulate(environment.initial, environment.parameters, environment.exogenous, policy,
                          years=len(PERIODS) - BRIDGE_YEARS, bridge_years=BRIDGE_YEARS)
        for country, policy in policies.items()}
    first = next(iter(trajectories.values()))
    return World(environment, environment_fingerprint(environment, first),
                 MappingProxyType(dict(policies)), MappingProxyType(trajectories))


def policy_from_path(path: Mapping[str, Sequence[float]], label: str, *,
                     extrapolate: bool = False) -> PolicyInputs:
    """Niveles anuales por instrumento (uno por periodo de PERIODS) como cambios sin duracion."""
    changes = []
    for name, levels in path.items():
        previous = 0.0
        for period, level in zip(PERIODS, levels, strict=True):
            if level != previous:
                limits = INSTRUMENTS[name]
                outside = extrapolate and not limits.minimum <= level <= limits.maximum
                changes.append(PolicyChange(name, period, level, extrapolate=outside))
                previous = level
    return PolicyInputs(label=label, changes=tuple(changes))


def override_years(
    policy: PolicyInputs, instrument: str, year: int | str, value: float,
    years: int | None = 1, *, label: str | None = None,
) -> PolicyInputs:
    """Politica nueva que difiere SOLO en los niveles decididos de [year, year+years).

    Fuera de la ventana se conserva la senda original. Hace falta porque en el motor un
    cambio con `duration` vuelve a 0 al acabar, no al nivel que estuviera vigente.
    `years=None` sustituye desde `year` hasta el final del horizonte.
    Los efectos pueden durar mas que la ventana por los retardos y los stocks.
    """
    if instrument not in INSTRUMENTS:
        raise ValidationError(f"instrumento desconocido: {instrument!r}")
    year = str(year)
    if year not in PERIODS[BRIDGE_YEARS:]:
        raise ValidationError(f"{year}: solo se admiten cambios entre {PERIODS[BRIDGE_YEARS]} y {PERIODS[-1]}")
    if years is not None and years < 1:
        raise ValidationError("years debe ser al menos 1")
    PolicyChange(instrument, year, value)  # valida el rango

    path = {name: list(v) for name, v in policy.decided_path(PERIODS, BRIDGE_YEARS).items()}
    start = PERIODS.index(year)
    end = len(PERIODS) if years is None else min(len(PERIODS), start + years)
    path[instrument][start:end] = [float(value)] * (end - start)

    return policy_from_path(path, label or policy.label)


def differences(
    base: World, base_country: str, other: World, other_country: str, variables: Sequence[str],
) -> list[dict]:
    """Filas `other - base` por periodo e indicador. Exige el mismo entorno."""
    if base.environment_sha256 != other.environment_sha256:
        raise ValidationError(
            "entornos distintos: la diferencia mezclaria politica con estado inicial, parametros o exogenos")
    unknown = sorted(set(variables) - set(UNITS))
    if unknown:
        raise ValidationError(f"indicadores desconocidos: {unknown}")
    left, right = base[base_country], other[other_country]
    rows = []
    for name in variables:
        for period, a, b in zip(left.periods, left.series(name), right.series(name)):
            rows.append({"periodo": period, "variable": name, "base": a, "alternativa": b,
                         "diferencia": None if a is None or b is None else b - a,
                         "unidad_nivel": UNITS[name], "tipo": "simulado", "estado": left.status})
    return rows
