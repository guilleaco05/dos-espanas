"""P0.2 - Adquisicion complementaria del nucleo (solo series que faltaban).

Guarda cada respuesta byte a byte en data/raw/core_ext/eurostat/, con sidecar
*.meta.json y manifiesto propio. No modifica descargas anteriores.

Reglas:
  - Nunca sobrescribe un original existente (se omite la consulta).
  - No guarda nada si algun codigo solicitado llega sin ningun valor.

Uso:  python scripts/p0_2_ext_descarga.py
Solo biblioteca estandar.
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "raw" / "core_ext"
API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"

JOBS: list[dict[str, Any]] = [
    {
        "id": "eurostat_gov_10a_taxag",
        "fichero": "eurostat_gov_10a_taxag_ES_S13_MIO_EUR.json",
        "dataset": "gov_10a_taxag",
        "query": "format=JSON&lang=EN&geo=ES&sector=S13&unit=MIO_EUR"
        "&na_item=D211&na_item=D51A_C1&na_item=D51B_C2&na_item=D61&sinceTimePeriod=1995",
        "obligatorios": {"na_item": ["D211", "D51A_C1", "D51B_C2", "D61"]},
        "motivo": "IRPF y Sociedades: gov_10a_main no devolvio valores para estos conceptos.",
    },
    {
        "id": "eurostat_gov_10a_exp",
        "fichero": "eurostat_gov_10a_exp_ES_S13_TE_MIO_EUR.json",
        "dataset": "gov_10a_exp",
        "query": "format=JSON&lang=EN&geo=ES&sector=S13&unit=MIO_EUR&na_item=TE"
        "&cofog99=TOTAL&cofog99=GF02&cofog99=GF07&cofog99=GF09&cofog99=GF10&cofog99=GF1002"
        "&sinceTimePeriod=1995",
        "obligatorios": {"cofog99": ["TOTAL", "GF02", "GF07", "GF09", "GF10", "GF1002"]},
        "motivo": "Gasto por funcion (defensa, sanidad, educacion, proteccion social, vejez).",
    },
    {
        "id": "eurostat_nama_10_gdp_ext",
        "fichero": "eurostat_nama_10_gdp_ES_P3S13_P5G.json",
        "dataset": "nama_10_gdp",
        "query": "format=JSON&lang=EN&geo=ES&unit=CP_MEUR&unit=CLV20_MEUR"
        "&na_item=P3_S13&na_item=P5G&sinceTimePeriod=1995",
        "obligatorios": {"na_item": ["P3_S13", "P5G"]},
        "motivo": "Consumo publico real y formacion bruta de capital (incluye existencias).",
    },
]


def values_by_category(js: dict[str, Any], dim: str) -> dict[str, int]:
    """Numero de valores no nulos por categoria de una dimension JSON-stat."""
    ids, size = js["id"], js["size"]
    pos = ids.index(dim)
    stride = 1
    for n in size[pos + 1 :]:
        stride *= n
    index_to_code = {i: c for c, i in js["dimension"][dim]["category"]["index"].items()}
    counts = {c: 0 for c in index_to_code.values()}
    for key, value in js.get("value", {}).items():
        if value is not None:
            counts[index_to_code[(int(key) // stride) % size[pos]]] += 1
    return counts


def main() -> int:
    out = BASE / "eurostat"
    out.mkdir(parents=True, exist_ok=True)
    failures = 0
    for job in JOBS:
        dest = out / job["fichero"]
        if dest.exists():
            print(f"[YA ] {job['id']}: original existente, no se sobrescribe")
            continue
        url = f"{API}{job['dataset']}?{job['query']}"
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "data-client/1.0"})
            with urllib.request.urlopen(request, timeout=180) as resp:
                raw = resp.read()
                status, final_url = resp.status, resp.geturl()
            js = json.loads(raw.decode("utf-8"))
            counts: dict[str, int] = {}
            for dim, codes in job["obligatorios"].items():
                found = values_by_category(js, dim) if dim in js.get("id", []) else {}
                missing = [c for c in codes if not found.get(c)]
                if missing:
                    raise ValueError(f"codigos sin ningun valor: {missing}")
                counts.update(found)
        except Exception as exc:  # se informa y se continua con el resto
            failures += 1
            print(f"[ERR] {job['id']}: {exc}")
            continue

        periods = sorted(js["dimension"]["time"]["category"]["index"])
        meta = {
            "id": job["id"],
            "grupo": "P0.2 core_ext",
            "organismo": "Eurostat",
            "codigo_oficial": job["dataset"],
            "fichero": dest.relative_to(ROOT).as_posix(),
            "url_peticion": url,
            "url_final": final_url,
            "http_status": status,
            "fecha_descarga_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "actualizado_fuente": js.get("updated"),
            "tamano_bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "frecuencia": "anual",
            "periodos_solicitados": [periods[0], periods[-1]],
            "valores_por_codigo": counts,
            "etiquetas": {
                dim: js["dimension"][dim]["category"].get("label", {})
                for dim in js["id"]
                if dim != "time"
            },
            "motivo": job["motivo"],
        }
        dest.write_bytes(raw)
        Path(f"{dest}.meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"[OK ] {job['id']}: {len(raw)} bytes, {counts}")

    # El manifiesto se reconstruye desde los sidecar presentes.
    sidecars = sorted(out.glob("*.meta.json"))
    manifest = {
        "grupo": "P0.2 core_ext",
        "script": "scripts/p0_2_ext_descarga.py",
        "descargas": [json.loads(p.read_text(encoding="utf-8")) for p in sidecars],
    }
    (BASE / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
