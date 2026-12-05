"""Adquisicion del bloque de sector exterior: demanda exterior y competitividad.

Guarda cada respuesta byte a byte en data/raw/exterior/<organismo>/, con sidecar
*.meta.json y manifiesto propio. No modifica descargas anteriores.

Reglas:
  - Nunca sobrescribe un original existente (se omite la consulta).
  - No guarda un fichero de datos si falta un codigo exigido o llega vacio.
  - Los certificados TLS se verifican siempre. Se usa el curl del sistema porque
    el almacen de Python no valida la cadena de data-api.ecb.europa.eu.

Uso (desde la raiz):  python scripts/exterior_descarga.py
Solo biblioteca estandar y curl.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "raw" / "exterior"
PERIOD = ("2000", "2025")
OECD_DATA = (
    "https://sdmx.oecd.org/public/rest/data/OECD.ECO.MAD,DSD_EO@DF_EO,1.5/"
    "ESP.XMKT+XPERF+XGSVD.A?startPeriod=2000&endPeriod=2025&format=csvfilewithlabels"
)
ECB_DATA = (
    "https://data-api.ecb.europa.eu/service/data/EXR/A..ESP..?"
    "startPeriod=2000&endPeriod=2025&format=csvdata"
)
ESTAT_DATA = (
    "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ert_eff_ic_a?"
    "format=JSON&lang=EN&geo=ES&sinceTimePeriod=2000&untilTimePeriod=2025"
)


def check_oecd(raw: bytes) -> dict[str, Any]:
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    counts: dict[str, int] = {}
    for row in rows:
        if row["REF_AREA"] != "ESP" or row["FREQ"] != "A":
            raise ValueError("fila fuera de Espana/anual")
        if row["OBS_VALUE"] != "":
            counts[row["MEASURE"]] = counts.get(row["MEASURE"], 0) + 1
    missing = [c for c in ("XMKT", "XPERF", "XGSVD") if not counts.get(c)]
    if missing:
        raise ValueError(f"codigos sin ningun valor: {missing}")
    editions = sorted({row["STRUCTURE_NAME"] for row in rows})
    if editions != ["Economic Outlook 119"]:
        raise ValueError(f"edicion inesperada: {editions}; revisar antes de guardar")
    return {"edicion": editions[0], "valores_por_codigo": counts}


def check_ecb(raw: bytes) -> dict[str, Any]:
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    counts: dict[str, int] = {}
    for row in rows:
        if row["CURRENCY_DENOM"] != "ESP" or row["FREQ"] != "A":
            raise ValueError("fila fuera de Espana/anual")
        if row["OBS_VALUE"] != "":
            counts[row["KEY"]] = counts.get(row["KEY"], 0) + 1
    required = [f"EXR.A.H03.ESP.{kind}.A" for kind in ("NN00", "NRC0", "NRD0")]
    missing = [key for key in required if not counts.get(key)]
    if missing:
        raise ValueError(f"series sin ningun valor: {missing}")
    return {"valores_por_codigo": counts}


def check_estat(raw: bytes) -> dict[str, Any]:
    cube = json.loads(raw.decode("utf-8"))
    index = cube["dimension"]["exch_rt"]["category"]["index"]
    missing = [c for c in ("REER_IC42_CPI", "REER_IC37_ULCT", "NEER_IC42") if c not in index]
    if missing or not cube.get("value"):
        raise ValueError(f"codigos ausentes o cubo vacio: {missing}")
    return {
        "actualizado_fuente": cube.get("updated"),
        "numero_valores": len(cube["value"]),
        "codigos": sorted(index),
    }


def job(ident: str, org: str, folder: str, name: str, url: str, kind: str, why: str,
        check: Callable[[bytes], dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"id": ident, "organismo": org, "carpeta": folder, "fichero": name, "url": url,
            "tipo": kind, "motivo": why, "check": check}


JOBS = [
    job("oecd_eo119_demanda_exterior", "OCDE", "oecd", "oecd_eo119_ESP_XMKT_XPERF_XGSVD_2000_2025.csv",
        OECD_DATA, "datos", "Mercado de exportacion de Espana (bienes y servicios) y control XPERF.",
        check_oecd),
    job("oecd_dataflow_eo", "OCDE", "oecd", "oecd_dataflow_DF_EO_1.5.xml",
        "https://sdmx.oecd.org/public/rest/dataflow/OECD.ECO.MAD/DSD_EO@DF_EO/1.5",
        "soporte", "Nombre de la edicion y enlaces oficiales de documentacion."),
    job("oecd_eo119_documentacion", "OCDE", "oecd", "EO119_Database_documentation.pdf",
        "https://webfs-eco.oecd.org/files/.Stat/EO119/EO119_Database_documentation.pdf",
        "soporte", "Definiciones, convenciones y fecha de corte."),
    job("oecd_eo119_ultimo_historico", "OCDE", "oecd", "Last_Historical_observation_EO_119.xlsx",
        "https://webfs-eco.oecd.org/files/.Stat/EO119/Last_Historical_observation_EO_119.xlsx",
        "soporte", "Ultimo dato historico por serie: separa historico de proyeccion."),
    job("ecb_exr_hci_es", "BCE", "ecb", "ecb_EXR_A_ESP_2000_2025.csv", ECB_DATA, "datos",
        "Indicadores armonizados de competitividad (HCI) de Espana.", check_ecb),
    job("ecb_hci_metodologia", "BCE", "ecb", "ecb_hci_metodologia.html",
        "https://www.ecb.europa.eu/stats/balance_of_payments_and_external/hci/html/index.en.html",
        "soporte", "Metodologia de los HCI."),
    job("ecb_hci_calendario", "BCE", "ecb", "ecb_hci_calendario.html",
        "https://www.ecb.europa.eu/press/calendars/statscal/ext/html/stphci.en.html",
        "soporte", "Calendario de difusion de los HCI."),
    job("eurostat_ert_eff_ic_a", "Eurostat (fuente: Comision Europea, DG ECFIN)", "eurostat",
        "eurostat_ert_eff_ic_a_ES_2000_2025.json", ESTAT_DATA, "datos",
        "Tipos de cambio efectivos nominales y reales de Espana.", check_estat),
    job("eurostat_ert_eff_metadatos", "Eurostat", "eurostat", "ert_eff_esms.html",
        "https://ec.europa.eu/eurostat/cache/metadata/en/ert_eff_esms.htm",
        "soporte", "Metadatos ESMS de los tipos de cambio efectivos."),
]


def curl_path() -> str:
    if sys.platform == "win32":
        system = Path(os.environ["SystemRoot"]) / "System32" / "curl.exe"
        if system.is_file():
            return str(system)
    found = shutil.which("curl")
    if not found:
        raise RuntimeError("no se encuentra curl")
    return found


def fetch(url: str) -> tuple[bytes, int, str, str | None]:
    """Devuelve (cuerpo, estado, url final, cabecera Last-Modified)."""
    with tempfile.TemporaryDirectory() as folder:
        body, headers = Path(folder) / "body", Path(folder) / "headers"
        done = subprocess.run(
            [curl_path(), "--fail", "--silent", "--show-error", "--location", "--proto", "=https",
             "--max-time", "300", "--user-agent", "data-client/1.0",
             "--dump-header", str(headers), "--output", str(body),
             "--write-out", "%{http_code} %{url_effective}", url],
            capture_output=True, text=True,
        )
        if done.returncode:
            raise RuntimeError(done.stderr.strip() or f"curl devolvio {done.returncode}")
        status, final_url = done.stdout.strip().split(" ", 1)
        modified = None
        for line in headers.read_text(encoding="latin-1").splitlines():
            if line.lower().startswith("last-modified:"):
                modified = line.split(":", 1)[1].strip()
        return body.read_bytes(), int(status), final_url, modified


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
            extra = item["check"](raw) if item["check"] else {}
        except Exception as exc:  # se informa y se continua con el resto
            failures += 1
            print(f"[ERR] {item['id']}: {exc}")
            continue
        meta = {
            "id": item["id"],
            "grupo": "sector exterior",
            "tipo": item["tipo"],
            "organismo": item["organismo"],
            "fichero": dest.relative_to(ROOT).as_posix(),
            "url_peticion": item["url"],
            "url_final": final_url,
            "http_status": status,
            "http_last_modified": modified,
            "fecha_descarga_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tamano_bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "motivo": item["motivo"],
            **extra,
        }
        dest.write_bytes(raw)
        Path(f"{dest}.meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
        )
        print(f"[OK ] {item['id']}: {len(raw)} bytes")

    # El manifiesto se reconstruye desde los sidecar presentes.
    sidecars = sorted(BASE.glob("*/*.meta.json"))
    manifest = {
        "grupo": "sector exterior",
        "script": "scripts/exterior_descarga.py",
        "periodo_solicitado": list(PERIOD),
        "descargas": [json.loads(p.read_text(encoding="utf-8")) for p in sidecars],
    }
    (BASE / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
