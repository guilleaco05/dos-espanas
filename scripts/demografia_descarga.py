"""Adquisicion del bloque demografico y laboral: poblacion, actividad, empleo y horas.

Guarda cada respuesta byte a byte en data/raw/demografia/<organismo>/, con sidecar
*.meta.json y manifiesto propio. No modifica descargas anteriores.

Reglas (las mismas que el bloque exterior):
  - Nunca sobrescribe un original existente (se omite la consulta).
  - No guarda un fichero de datos si falta un codigo exigido o llega vacio.
  - Los certificados TLS se verifican siempre (curl del sistema).

Uso (desde la raiz):  python scripts/demografia_descarga.py
Solo biblioteca estandar y curl.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from typing import Any, Callable

from exterior_descarga import ROOT, fetch

BASE = ROOT / "data" / "raw" / "demografia"
ESTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
INE_CSV = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/"


def estat_check(required: dict[str, list[str]]) -> Callable[[bytes], dict[str, Any]]:
    """Exige que cada categoria pedida tenga al menos un valor."""

    def check(raw: bytes) -> dict[str, Any]:
        cube = json.loads(raw.decode("utf-8"))
        ids, size = cube.get("id", []), cube.get("size", [])
        if not cube.get("value"):
            raise ValueError("cubo vacio")
        for dim, codes in required.items():
            position = ids.index(dim)
            stride = 1
            for n in size[position + 1:]:
                stride *= n
            index = cube["dimension"][dim]["category"]["index"]
            found = {(int(k) // stride) % size[position] for k, v in cube["value"].items() if v is not None}
            missing = [c for c in codes if c not in index or index[c] not in found]
            if missing:
                raise ValueError(f"{dim}: codigos sin ningun valor {missing}")
        times = sorted(cube["dimension"]["time"]["category"]["index"])
        return {"actualizado_fuente": cube.get("updated"), "numero_valores": len(cube["value"]),
                "periodos": [times[0], times[-1]], "etiqueta_dataset": cube.get("label")}

    return check


def ine_check(columns: list[str], first: str, last: str) -> Callable[[bytes], dict[str, Any]]:
    def check(raw: bytes) -> dict[str, Any]:
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";"))
        if rows[0] != columns:
            raise ValueError(f"columnas inesperadas: {rows[0]}")
        years = sorted({r[-2] for r in rows[1:]})
        if (years[0], years[-1]) != (first, last):
            raise ValueError(f"periodos inesperados: {years[0]}-{years[-1]}")
        return {"filas": len(rows) - 1, "periodos": [years[0], years[-1]]}

    return check


def ine_catalogue_check(raw: bytes) -> dict[str, Any]:
    tables = {str(t["Id"]): t for t in json.loads(raw.decode("utf-8"))}
    return {"ultima_modificacion": {i: tables[i]["Ultima_Modificacion"] for i in ("36643", "36652")}}


def job(ident, org, folder, name, url, kind, why, check):
    return {"id": ident, "organismo": org, "carpeta": folder, "fichero": name, "url": url,
            "tipo": kind, "motivo": why, "check": check}


def estat(ident, dataset, query, name, why, required):
    return job(ident, "Eurostat", "eurostat", name,
               f"{ESTAT}{dataset}?format=JSON&lang=EN&geo=ES&{query}", "datos", why, estat_check(required))


_LFS = "citizen=TOTAL&sex=T&sex=M&sex=F&sinceTimePeriod=2000"
_LFS_AGES = {"sex": ["M", "F", "T"], "age": ["Y15-19", "Y20-24", "Y60-64", "Y65-69", "Y70-74", "Y15-74"]}

JOBS = [
    job("ine_prop_catalogo", "INE", "ine", "ine_tablas_operacion_PROP.json",
        "https://servicios.ine.es/wstempus/js/ES/TABLAS_OPERACION/PROP", "soporte",
        "Fecha de ultima modificacion de las tablas de proyecciones.", ine_catalogue_check),
    job("ine_prop_36643", "INE", "ine", "ine_prop_36643_poblacion_sexo_edad.csv",
        INE_CSV + "36643.csv", "datos", "Proyecciones de Poblacion 2026-2076, escenario central.",
        ine_check(["Sexo", "Edad", "Periodo", "Total"], "2026", "2076")),
    job("ine_prop_36652", "INE", "ine", "ine_prop_36652_sensibilidad.csv",
        INE_CSV + "36652.csv", "datos", "Analisis de sensibilidad de las Proyecciones de Poblacion.",
        ine_check(["Escenario", "Sexo", "Edad", "Periodo", "Total"], "2026", "2076")),
    estat("eurostat_demo_pjan_sexo_edad", "demo_pjan", "unit=NR&sex=M&sex=F&sex=T&sinceTimePeriod=2000",
          "eurostat_demo_pjan_ES_sexo_edad_2000.json", "Poblacion historica a 1 de enero por edad simple y sexo.",
          {"sex": ["M", "F", "T"], "age": ["Y_LT1", "Y15", "Y74", "TOTAL"]}),
    estat("eurostat_proj_25np", "proj_25np",
          "projection=BSL&sex=M&sex=F&sex=T&sinceTimePeriod=2025&untilTimePeriod=2048",
          "eurostat_proj_25np_ES_BSL_2048.json", "Contraste con la proyeccion europea (no la usa el motor).",
          {"sex": ["M", "F"], "age": ["Y_LT1", "Y15", "Y74", "TOTAL"]}),
    estat("eurostat_lfsa_argan", "lfsa_argan", "unit=PC&" + _LFS, "eurostat_lfsa_argan_ES_sexo_edad.json",
          "Tasas de actividad EPA por sexo y edad.", _LFS_AGES),
    estat("eurostat_lfsa_agan", "lfsa_agan", "unit=THS_PER&" + _LFS, "eurostat_lfsa_agan_ES_sexo_edad.json",
          "Activos EPA por sexo y edad.", _LFS_AGES),
    estat("eurostat_lfsa_egan", "lfsa_egan", "unit=THS_PER&" + _LFS, "eurostat_lfsa_egan_ES_sexo_edad.json",
          "Ocupados EPA por sexo y edad.", _LFS_AGES),
    estat("eurostat_lfsa_ugan", "lfsa_ugan", "unit=THS_PER&" + _LFS, "eurostat_lfsa_ugan_ES_sexo_edad.json",
          "Parados EPA por sexo y edad.", {"sex": ["M", "F", "T"], "age": ["Y20-24", "Y15-74"]}),
    estat("eurostat_nama_10_a10_e", "nama_10_a10_e",
          "nace_r2=TOTAL&na_item=EMP_DC&na_item=SAL_DC&unit=THS_HW&unit=THS_PER&sinceTimePeriod=2000",
          "eurostat_nama_10_a10_e_ES_horas.json", "Horas totales y ocupados de Contabilidad Nacional.",
          {"unit": ["THS_HW", "THS_PER"], "na_item": ["EMP_DC"]}),
    estat("eurostat_lfsa_ewhan2", "lfsa_ewhan2",
          "nace_r2=TOTAL&wstatus=EMP&worktime=TOTAL&sex=T&sex=M&sex=F&sinceTimePeriod=2008&untilTimePeriod=2025",
          "eurostat_lfsa_ewhan2_ES_horas_semanales.json",
          "Horas semanales efectivas EPA por sexo y edad (contexto; no la usa el motor).",
          {"sex": ["M", "F", "T"], "age": ["Y15-24", "Y25-54", "Y55-64"]}),
]


def main() -> int:
    failures = 0
    for item in JOBS:
        folder = BASE / item["carpeta"]
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / item["fichero"]
        if dest.exists():
            print(f"[YA ] {item['id']}: original existente, no se sobrescribe")
            continue
        try:
            raw, status, final_url, modified = fetch(item["url"])
            if status != 200 or not raw:
                raise ValueError(f"HTTP {status}, {len(raw)} bytes")
            extra = item["check"](raw)
        except Exception as exc:  # se informa y se continua con el resto
            failures += 1
            print(f"[ERR] {item['id']}: {exc}")
            continue
        meta = {
            "id": item["id"], "grupo": "demografia y mercado laboral", "tipo": item["tipo"],
            "organismo": item["organismo"], "fichero": dest.relative_to(ROOT).as_posix(),
            "url_peticion": item["url"], "url_final": final_url, "http_status": status,
            "http_last_modified": modified,
            "fecha_descarga_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tamano_bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "motivo": item["motivo"],
            **extra,
        }
        dest.write_bytes(raw)
        dest.with_name(dest.name + ".meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        print(f"[OK ] {item['id']}: {len(raw)} bytes")

    sidecars = sorted(BASE.glob("*/*.meta.json"))
    manifest = {"grupo": "demografia y mercado laboral", "script": "scripts/demografia_descarga.py",
                "descargas": [json.loads(p.read_text(encoding="utf-8")) for p in sidecars]}
    (BASE / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
