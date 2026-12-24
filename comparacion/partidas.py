"""Partidas de gasto: de la partida a los instrumentos g e ig (docs/DISENO_FASE_3.md §2)."""

from __future__ import annotations

import json
from pathlib import Path
from types import MappingProxyType

from nucleo_contable.schema import ValidationError

COMPOSICION = Path(__file__).resolve().parents[1] / "data" / "processed" / "cofog_v1" / "composicion.json"
PARTIDAS = MappingProxyType(json.loads(COMPOSICION.read_text(encoding="utf-8"))["partidas"])
NO_EVALUABLES = MappingProxyType({
    "proteccion_social_no_contributiva":
        "no evaluable: el motor no tiene un canal propio para las prestaciones en dinero"})
INSTRUMENTOS = ("g", "ig")


def peso(partida: str, instrumento: str) -> float:
    if partida in NO_EVALUABLES:
        raise ValidationError(f"{partida}: {NO_EVALUABLES[partida]}")
    if partida not in PARTIDAS:
        raise ValidationError(f"partida desconocida: {partida!r}; usa {sorted(PARTIDAS)}")
    return PARTIDAS[partida][f"s_{instrumento}"]


def nivel_observado(partida: str, instrumento: str) -> float:
    """pp del PIB que hoy se gasta en esa parte de la partida: no se puede recortar mas."""
    return peso(partida, instrumento) * PARTIDAS[partida]["gasto_bienes_servicios_inversion_pct_pib"]


def repartir(partida: str, valor_pp: float) -> tuple[tuple[str, float], ...]:
    """(instrumento, pp) de una decision por partida; se omite la parte nula."""
    parts = ((name, valor_pp * peso(partida, name)) for name in INSTRUMENTOS)
    return tuple((name, value) for name, value in parts if value != 0)
