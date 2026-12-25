"""Calculo estatico propio de recaudacion (docs/METODO_E5.md).

Recibe un cambio de parametros y devuelve su efecto. No conoce partidos ni fichas.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from nucleo_contable.schema import ValidationError

ROOT = Path(__file__).resolve().parents[1]
DATOS = ROOT / "data" / "processed" / "fiscal_v1" / "bases.json"

#: Categorias del metodo retiradas en el bloque 15: no existe la tabla oficial que exigen.
RETIRADAS = {
    "irpf_escala_general": "Hacienda publica el IRPF por tramos de rendimientos, no de base liquidable",
    "irpf_escala_ahorro": "Hacienda publica el IRPF por tramos de rendimientos, no de base del ahorro",
    "iva_tipo": "las bases de IVA publicadas incluyen las ventas entre empresas, que se deducen",
}
CATEGORIAS = {"irpf_deduccion": "irpf", "iva_reclasifica": "iva", "is_tipo": "is"}


@dataclass(frozen=True)
class Efecto:
    euros: float  # positivo = recaudar mas
    pp_pib: float
    ejercicio: int


def datos() -> dict:
    return json.loads(DATOS.read_text(encoding="utf-8"))


def _claves(item: object, claves: tuple[str, ...], donde: str) -> None:
    if not isinstance(item, Mapping) or set(item) != set(claves):
        raise ValidationError(f"{donde}: se esperaban exactamente los campos {sorted(claves)}")


def _fraccion(valor: object, donde: str) -> float:
    if type(valor) not in (int, float) or not math.isfinite(valor) or not 0 <= valor <= 1:
        raise ValidationError(f"{donde}: {valor!r} no es una fraccion entre 0 y 1 (21 % = 0.21)")
    return float(valor)


def _deduccion(antes: Mapping, despues: Mapping, bases: Mapping) -> float:
    _claves(antes, ("partida", "porcentaje"), "antes")
    _claves(despues, ("porcentaje",), "despues")
    partida = bases["irpf_deducciones"].get(antes["partida"])
    if partida is None:
        raise ValidationError(f"partida {antes['partida']!r} sin datos: {sorted(bases['irpf_deducciones'])}")
    viejo = _fraccion(antes["porcentaje"], "antes.porcentaje")
    if viejo == 0:
        raise ValidationError("antes.porcentaje: una deduccion de 0 no existe; las nuevas no se calculan")
    variacion = _fraccion(despues["porcentaje"], "despues.porcentaje") / viejo - 1.0
    return -variacion * partida["importe_eur"]


def _reclasifica(antes: Mapping, despues: Mapping, bases: Mapping) -> float:
    _claves(antes, ("categorias", "tipo"), "antes")
    _claves(despues, ("tipo",), "despues")
    categorias = antes["categorias"]
    if not isinstance(categorias, list) or not categorias or len(set(categorias)) != len(categorias):
        raise ValidationError("antes.categorias: lista sin repetidos y no vacia")
    consumo = bases["iva_consumo"]
    if unknown := [c for c in categorias if c == "Total" or c not in consumo]:
        raise ValidationError(f"categorias sin datos en la EPF: {unknown}")
    viejo = _fraccion(antes["tipo"], "antes.tipo")
    gasto = math.fsum(consumo[c] for c in categorias)
    return (_fraccion(despues["tipo"], "despues.tipo") - viejo) / (1.0 + viejo) * gasto


def _sociedades(antes: Mapping, despues: Mapping, bases: Mapping) -> float:
    _claves(antes, ("cifra_negocios_hasta_miles", "tipo"), "antes")
    _claves(despues, ("tipo",), "despues")
    limite = antes["cifra_negocios_hasta_miles"]
    tramos = bases["is_bases"]["tramos"]
    limites = [t["hasta_miles"] for t in tramos if t["hasta_miles"] is not None]
    if limite not in limites:
        raise ValidationError(f"antes.cifra_negocios_hasta_miles: {limite!r} no es un limite de la estadistica "
                              f"({limites})")
    base = math.fsum(t["base_eur"] for t in tramos if t["hasta_miles"] is not None and t["hasta_miles"] <= limite)
    return (_fraccion(despues["tipo"], "despues.tipo") - _fraccion(antes["tipo"], "antes.tipo")) * base


_FORMULAS = {"irpf_deduccion": _deduccion, "iva_reclasifica": _reclasifica, "is_tipo": _sociedades}


def efecto(impuesto: str, categoria: str, antes: Mapping, despues: Mapping, bases: Mapping | None = None) -> Efecto:
    if categoria in RETIRADAS:
        raise ValidationError(f"{categoria}: no calculable, {RETIRADAS[categoria]}")
    if CATEGORIAS.get(categoria) != impuesto:
        raise ValidationError(f"categoria {categoria!r} desconocida para {impuesto!r}: {sorted(CATEGORIAS)}")
    bases = datos() if bases is None else bases
    euros = _FORMULAS[categoria](antes, despues, bases)
    ejercicio = bases["ejercicios"][impuesto]
    return Efecto(euros, 100.0 * euros / bases["pib_eur"][str(ejercicio)], ejercicio)


def banda(valor: float, errores: Sequence[float]) -> tuple[float, float] | None:
    """(baja, alta) por tamano del efecto. None: sin reformas validas no hay cifra para paquetes."""
    if not errores or min(errores) <= -1:
        return None
    return valor * (1 + min(0, *errores)), valor * (1 + max(0, *errores))
