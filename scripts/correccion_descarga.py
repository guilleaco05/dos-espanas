"""Adquisicion de las series de la correccion 0.8.3 (viudedad y arranque de 2026).

  estado civil por sexo y edad, Censo 2021 (Eurostat cens_21m)
  edad media al primer matrimonio por sexo, 1990-2024 (Eurostat demo_nind)
  normas del BOE con la revalorizacion general de 2023, 2024 y 2025
  (la de 2026, RDL 3/2026, ya esta en data/raw/ingresos_pensiones/boe/)

Guarda cada respuesta byte a byte en data/raw/cohortes_v2/ con su sidecar y
manifiesto. Nunca sobrescribe un original.

Uso (desde la raiz):  python scripts/correccion_descarga.py
Solo biblioteca estandar y curl.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from exterior_descarga import ROOT, fetch

BASE = ROOT / "data" / "raw" / "cohortes_v2"
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
BOE = "https://www.boe.es/diario_boe/xml.php?id="

#: (id, carpeta, fichero, URL, organismo, texto que debe contener, motivo)
SOURCES = (
    ("eurostat_cens_21m_estado_civil", "eurostat", "eurostat_cens_21m_ES.json",
     f"{EUROSTAT}/cens_21m?format=JSON&lang=EN&geo=ES&time=2021&sex=M&sex=F&unit=NR", "Eurostat (fuente: INE)",
     "MAR_REP", "Proporcion de personas casadas o con pareja registrada por sexo y edad."),
    ("eurostat_demo_nind_matrimonio", "eurostat", "eurostat_demo_nind_ES.json",
     f"{EUROSTAT}/demo_nind?format=JSON&lang=EN&geo=ES", "Eurostat (fuente: INE)",
     "MAGEMAR1", "Diferencia de edad entre conyuges (edad media al primer matrimonio por sexo)."),
    ("boe_revalorizacion_2023", "boe", "BOE-A-2022-22694.xml", BOE + "BOE-A-2022-22694", "BOE",
     "8,5 por ciento", "Revalorizacion general de 2023 (RD 1058/2022)."),
    ("boe_revalorizacion_2024", "boe", "BOE-A-2023-26452.xml", BOE + "BOE-A-2023-26452", "BOE",
     "3,8 por ciento", "Revalorizacion general de 2024 (RDL 8/2023)."),
    ("boe_revalorizacion_2025", "boe", "BOE-A-2025-1560.xml", BOE + "BOE-A-2025-1560", "BOE",
     "2,8 por ciento", "Revalorizacion general de 2025 (RDL 1/2025)."),
)


def main() -> int:
    for ident, group, name, url, body, required, reason in SOURCES:
        folder = BASE / group
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / name
        if dest.exists():
            print(f"[YA ] {name}: original existente, no se sobrescribe")
            continue
        raw, status, final_url, modified = fetch(url)
        if status != 200 or not raw:
            raise ValueError(f"{ident}: HTTP {status}, {len(raw)} bytes")
        if required.encode() not in raw:
            raise ValueError(f"{ident}: la respuesta no contiene {required!r}")
        meta = {
            "id": ident, "grupo": "cohortes_v2", "organismo": body,
            "fichero": dest.relative_to(ROOT).as_posix(), "url_peticion": url, "url_final": final_url,
            "http_status": status, "http_last_modified": modified,
            "fecha_descarga_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tamano_bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "motivo": reason,
        }
        dest.write_bytes(raw)
        dest.with_name(name + ".meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        print(f"[OK ] {name}: {len(raw)} bytes")
    sidecars = sorted(BASE.glob("*/*.meta.json"))
    (BASE / "manifest.json").write_text(json.dumps(
        {"grupo": "cohortes_v2", "script": "scripts/correccion_descarga.py",
         "descargas": [json.loads(p.read_text(encoding="utf-8")) for p in sidecars]},
        ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
