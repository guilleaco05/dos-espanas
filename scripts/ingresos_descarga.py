"""Adquisicion de las fuentes de los ingresos legislados de pensiones (Bloque 0.8.1).

Normas (BOE), distribucion salarial (AEAT) y evaluacion de la regla de gasto (AIReF).
Guarda cada respuesta byte a byte en data/raw/ingresos_pensiones/<organismo>/, con
sidecar *.meta.json y manifiesto propio. Nunca sobrescribe un original ni guarda un
fichero que no supere su control.

Uso (desde la raiz):  python scripts/ingresos_descarga.py
Solo biblioteca estandar y curl.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

from exterior_descarga import ROOT, curl_path

BASE = ROOT / "data" / "raw" / "ingresos_pensiones"
BOE_DOC = "https://www.boe.es/diario_boe/xml.php?id="
BOE_API = "https://www.boe.es/datosabiertos/api/legislacion-consolidada/id/{}/texto"
AEAT = ("https://sede.agenciatributaria.gob.es/AEAT/Contenidos_Comunes/La_Agencia_Tributaria/Estadisticas/"
        "Publicaciones/sites/mercado/2024/")


def norm_check(title: str):
    def check(raw: bytes) -> dict:
        document = ET.fromstring(raw)
        found = document.findtext("metadatos/titulo") or ""
        if title not in found:
            raise ValueError(f"titulo inesperado: {found[:120]!r}")
        if document.findtext("metadatos/estatus_derogacion") == "S":
            raise ValueError("la norma figura como derogada")
        return {"titulo": found, "fecha_publicacion": document.findtext("metadatos/fecha_publicacion"),
                "fecha_vigencia": document.findtext("metadatos/fecha_vigencia"),
                "estatus_derogacion": document.findtext("metadatos/estatus_derogacion")}

    return check


def consolidated_check(raw: bytes) -> dict:
    document = ET.fromstring(raw)
    blocks = {b.get("id") for b in document.iter("bloque")}
    missing = {"a19", "a1-4", "a1-5", "a58", "dt-9", "dt-13", "dt-14"} - blocks
    if missing:
        raise ValueError(f"faltan bloques: {sorted(missing)}")
    return {"bloques": len(blocks), "version": "texto consolidado vigente en la fecha de descarga"}


def contains(*pieces: bytes):
    def check(raw: bytes) -> dict:
        for piece in pieces:
            if piece not in raw:
                raise ValueError(f"no contiene {piece!r}")
        return {}

    return check


def job(ident, org, folder, name, url, why, check, accept=None):
    return {"id": ident, "organismo": org, "carpeta": folder, "fichero": name, "url": url, "motivo": why,
            "check": check, "accept": accept}


def boe(ident, boe_id, why, title):
    return job(ident, "Boletin Oficial del Estado", "boe", f"{boe_id}.xml", BOE_DOC + boe_id, why, norm_check(title))


JOBS = [
    job("boe_lgss_consolidada", "Boletin Oficial del Estado", "boe", "BOE-A-2015-11724_consolidado.xml",
        BOE_API.format("BOE-A-2015-11724"),
        "LGSS: arts. 19, 19 bis, 58, 127 bis y disposiciones transitorias 38, 42 y 43.", consolidated_check,
        accept="application/xml"),
    boe("boe_rdl_2_2023", "BOE-A-2023-6967", "Reforma que crea el MEI, la solidaridad y la subida de la base maxima.",
        "Real Decreto-ley 2/2023"),
    boe("boe_rdl_13_2022", "BOE-A-2022-12482", "Cotizacion de autonomos: tablas transitorias.",
        "Real Decreto-ley 13/2022"),
    boe("boe_orden_cotizacion_2025", "BOE-A-2025-3780", "Tipos y topes de 2025 (anio base).", "Orden PJC/178/2025"),
    boe("boe_rdl_3_2026", "BOE-A-2026-2548", "Tope maximo, MEI y solidaridad de 2026.", "Real Decreto-ley 3/2026"),
    boe("boe_orden_cotizacion_2026", "BOE-A-2026-7296", "Tipos de cotizacion vigentes en 2026.",
        "Orden PJC/297/2026"),
    job("aeat_tramos_salario_2024", "Agencia Tributaria (AEAT)", "aeat", "aeat_mtp_2024_tramos_salario.html",
        AEAT + "jrubikfd3ba377d194f23eb16b78f119e126b7f66239a7.html",
        "Asalariados y masa salarial por tramos: masa por encima del tope.",
        contains(b"Ejercicio 2024", b"de 10 SMI")),
    job("aeat_metodologia_2024", "Agencia Tributaria (AEAT)", "aeat", "aeat_mtp_2024_metodologia.pdf",
        AEAT + "docs/mtp/markoff_metod_mtp2024.pdf", "Cobertura territorial y concepto de salario.",
        contains(b"%PDF")),
    job("airef_regla_gasto_2025", "AIReF", "airef", "airef_regla_gasto_pensiones_2025_resumen.pdf",
        "https://www.airef.es/wp-content/uploads/2025/03/Informe_regla_de_gasto_de_pensiones/"
        "Resumen-Ejecutivo-Informe.pdf",
        "Estado de la clausula condicional del MEI y estimacion oficial de las medidas de ingresos.",
        contains(b"%PDF")),
    job("airef_regla_gasto_estudio_2026", "AIReF", "airef", "airef_estudio_regla_gasto_pensiones_2026.pdf",
        "https://www.airef.es/wp-content/uploads/2026/05/Pensiones/Estudio_Regla_Gasto_Pensiones-2026.pdf",
        "Contraste por medida (MEI, bases maximas, solidaridad); ratifica que no se supera el limite.",
        contains(b"%PDF")),
]


def fetch(url: str, accept: str | None) -> tuple[bytes, int, str]:
    with tempfile.TemporaryDirectory() as folder:
        body = Path(folder) / "body"
        command = [curl_path(), "--fail", "--silent", "--show-error", "--location", "--proto", "=https",
                   "--max-time", "300", "--user-agent", "data-client/1.0", "--output", str(body),
                   "--write-out", "%{http_code} %{url_effective}"]
        if accept:
            command += ["--header", f"Accept: {accept}"]
        done = subprocess.run([*command, url], capture_output=True, text=True)
        if done.returncode:
            raise RuntimeError(done.stderr.strip() or f"curl devolvio {done.returncode}")
        status, final_url = done.stdout.strip().split(" ", 1)
        return body.read_bytes(), int(status), final_url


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
            raw, status, final_url = fetch(item["url"], item["accept"])
            if status != 200 or not raw:
                raise ValueError(f"HTTP {status}, {len(raw)} bytes")
            extra = item["check"](raw)
        except Exception as exc:  # se informa y se continua con el resto
            failures += 1
            print(f"[ERR] {item['id']}: {exc}")
            continue
        meta = {
            "id": item["id"], "grupo": "ingresos legislados de pensiones", "organismo": item["organismo"],
            "fichero": dest.relative_to(ROOT).as_posix(), "url_peticion": item["url"], "url_final": final_url,
            "cabecera_accept": item["accept"], "http_status": status,
            "fecha_descarga_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tamano_bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "motivo": item["motivo"], **extra,
        }
        dest.write_bytes(raw)
        dest.with_name(dest.name + ".meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        print(f"[OK ] {item['id']}: {len(raw)} bytes")

    sidecars = sorted(BASE.glob("*/*.meta.json"))
    manifest = {"grupo": "ingresos legislados de pensiones", "script": "scripts/ingresos_descarga.py",
                "descargas": [json.loads(p.read_text(encoding="utf-8")) for p in sidecars]}
    (BASE / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
