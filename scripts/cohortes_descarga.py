"""Adquisicion de la unica serie nueva del Bloque 0.8.2: mortalidad proyectada del INE.

Altas, bajas, medias por edad y evolucion historica ya estan en el libro de pensiones
descargado en el Bloque 2.8. Guarda la respuesta byte a byte en data/raw/cohortes/ine/
con su sidecar y manifiesto. Nunca sobrescribe un original.

Uso (desde la raiz):  python scripts/cohortes_descarga.py
Solo biblioteca estandar y curl.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from exterior_descarga import ROOT, fetch

BASE = ROOT / "data" / "raw" / "cohortes"
URL = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/36774.csv"
NAME = "ine_prop_36774_mortalidad_proyectada.csv"


def check(raw: bytes) -> dict:
    lines = raw.decode("utf-8-sig").splitlines()
    if lines[0] != "Sexo;Edad;Periodo;Total":
        raise ValueError(f"cabecera inesperada: {lines[0]!r}")
    rows = [line.split(";") for line in lines[1:]]
    sexes, years = {r[0] for r in rows}, {int(r[2]) for r in rows}
    if not {"Hombres", "Mujeres"} <= sexes or not set(range(2026, 2047)) <= years:
        raise ValueError("faltan sexos o anios del horizonte")
    return {"filas": len(rows), "primer_anio": min(years), "ultimo_anio": max(years),
            "unidad": "riesgo de muerte en tanto por mil"}


def main() -> int:
    folder = BASE / "ine"
    folder.mkdir(parents=True, exist_ok=True)
    dest = folder / NAME
    if dest.exists():
        print("[YA ] original existente, no se sobrescribe")
    else:
        raw, status, final_url, modified = fetch(URL)
        if status != 200 or not raw:
            raise ValueError(f"HTTP {status}, {len(raw)} bytes")
        meta = {
            "id": "ine_mortalidad_proyectada", "grupo": "cohortes", "organismo": "INE",
            "fichero": dest.relative_to(ROOT).as_posix(), "url_peticion": URL, "url_final": final_url,
            "http_status": status, "http_last_modified": modified,
            "fecha_descarga_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tamano_bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "motivo": "Salidas del sistema: mortalidad por edad y sexo (Tablas de mortalidad proyectadas, PROP).",
            **check(raw),
        }
        dest.write_bytes(raw)
        dest.with_name(NAME + ".meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        print(f"[OK ] {len(raw)} bytes, {meta['primer_anio']}-{meta['ultimo_anio']}")
    sidecars = sorted(BASE.glob("*/*.meta.json"))
    (BASE / "manifest.json").write_text(json.dumps(
        {"grupo": "cohortes", "script": "scripts/cohortes_descarga.py",
         "descargas": [json.loads(p.read_text(encoding="utf-8")) for p in sidecars]},
        ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
