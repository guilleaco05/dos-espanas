"""Denominador comun para convertir importes en % del PIB.

Es un fichero fijo: no depende del motor, de la politica ni del pais. El
protocolo da prioridad al PIB que use la propia fuente del coste; esta senda es
el recurso cuando la fuente no lo da. Estado: propuesta pendiente de aprobacion.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from nucleo_contable.schema import MissingValueError, ValidationError, require_number

FOLDER = Path(__file__).resolve().parents[1] / "data" / "processed" / "pib_nominal_v1"
SERIES_ID = "pib_nominal_v1"
VARIANTS = ("central", "deflactor_menos", "deflactor_mas", "real_ageing_2024")


def load_path(variant: str = "central") -> dict[int, dict]:
    """anio -> fila. Comprueba la huella del fichero antes de usarlo."""
    if variant not in VARIANTS:
        raise ValidationError(f"variante desconocida: {variant!r}")
    data = (FOLDER / "senda_pib_nominal.csv").read_bytes().replace(b"\r\n", b"\n")
    manifest = json.loads((FOLDER / "manifest.json").read_text(encoding="utf-8"))
    if hashlib.sha256(data).hexdigest() != manifest["ficheros_sha256"]["senda_pib_nominal.csv"]:
        raise ValidationError("la senda de PIB nominal no coincide con su huella")
    rows = csv.DictReader(data.decode("utf-8").splitlines())
    return {int(r["anio"]): r for r in rows if r["variante"] == variant}


def pct_of_gdp(amount_meur: float, year: int, *, price_basis: str, variant: str = "central") -> float:
    """100 * importe / PIB nominal del anio. Solo admite importes en euros corrientes de ese anio."""
    if price_basis != "corrientes_del_anio":
        raise ValidationError("importe sin base de precios corrientes del anio: queda pendiente")
    path = load_path(variant)
    if year not in path:
        raise MissingValueError(f"{year}: fuera de la senda comun")
    return 100.0 * require_number(amount_meur, "importe") / float(path[year]["pib_nominal_meur"])
