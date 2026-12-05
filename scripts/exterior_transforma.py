"""Transformacion versionada: series exteriores que usa el motor (exterior_model_v1).

Lee data/processed/exterior_v1/series_long.csv, despues de comprobar que coincide
con lo que se obtiene hoy de los originales. No modifica ningun original.

  - Niveles: copiados como texto (XMKT, BCE H03 NRD0 y NRC0).
  - Diferencias logaritmicas: ln(v[t]) - ln(v[t-1]). No se rellena ningun hueco.
  - No se cambia la base: el motor divide por el anio inicial de cada simulacion.

Uso (desde la raiz):  python scripts/exterior_transforma.py
Solo biblioteca estandar y sin red.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import exterior_normaliza as normaliza  # noqa: E402

VERSION = "exterior_model_v1"
ROOT = normaliza.ROOT
SOURCE = normaliza.OUT / "series_long.csv"
OUT = ROOT / "data" / "processed" / VERSION
#: columna -> serie de exterior_v1. Decisiones cerradas por el responsable del proyecto.
SERIES = {
    "xmkt": "oecd.XMKT",
    "reer_nrd0": "ecb.EXR.A.H03.ESP.NRD0.A",
    "reer_nrc0": "ecb.EXR.A.H03.ESP.NRC0.A",
}


def _sha_lf(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def source_rows() -> tuple[list[dict[str, str]], str]:
    stored = SOURCE.read_bytes()
    rows = list(csv.DictReader(io.StringIO(stored.decode("utf-8"))))
    if rows != normaliza.build_rows():
        raise normaliza.ExternalDataError("exterior_v1 no coincide con los originales")
    return rows, _sha_lf(stored)


def build() -> tuple[str, dict]:
    rows, source_hash = source_rows()
    selected = {column: {int(r["periodo"]): r for r in rows if r["series_id"] == series}
                for column, series in SERIES.items()}
    for column, found in selected.items():
        missing = [y for y in normaliza.YEARS if y not in found]
        if missing:
            raise normaliza.ExternalDataError(f"{SERIES[column]}: faltan los anios {missing}")

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["year", *SERIES, *[f"dln_{c}" for c in SERIES], *[f"estado_{c}" for c in SERIES]])
    for year in normaliza.YEARS:
        levels = [selected[c][year]["valor"] for c in SERIES]
        changes = ["" if year - 1 not in selected[c] else format(
            math.log(float(selected[c][year]["valor"])) - math.log(float(selected[c][year - 1]["valor"])), ".12g")
            for c in SERIES]
        writer.writerow([year, *levels, *changes, *[selected[c][year]["estado"] for c in SERIES]])
    table = buffer.getvalue()

    first = {c: selected[c][normaliza.YEARS[0]] for c in SERIES}
    manifest = {
        "version": VERSION,
        "script": "scripts/exterior_transforma.py",
        "entrada": {"fichero": SOURCE.relative_to(ROOT).as_posix(), "sha256_lf": source_hash},
        "salida": {"fichero": "annual.csv", "sha256_lf": _sha_lf(table.encode("utf-8"))},
        "convenciones": {
            "xmkt": "volumen en USD, referencia OCDE 2021",
            "reer": "indice 1999T1=100; subida = apreciacion = perdida de competitividad (mismo signo que q=Pd/Pf)",
            "dln": "diferencia logaritmica anual, en tanto por uno",
        },
        "series": {c: {k: first[c][k] for k in (
            "series_id", "codigo_oficial", "organismo", "unidad", "base", "naturaleza", "url",
            "fecha_publicacion", "verificacion_fecha", "fecha_descarga_utc", "sha256_original")}
            for c in SERIES},
    }
    return table, manifest


def write(folder: Path = OUT) -> None:
    table, manifest = build()
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "annual.csv").write_text(table, encoding="utf-8", newline="\n")
    (folder / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    write()
    print(f"Escrito {OUT}")
