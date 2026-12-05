"""Legislacion comun: criba de reales decretos-ley y archivo de las normas citadas.

1. Recorre los sumarios diarios del BOE entre START y CUTOFF y extrae TODOS los
   reales decretos-ley y los acuerdos de convalidacion o derogacion del Congreso.
   De los sumarios solo se conserva el resultado, con la huella de cada respuesta.
2. Guarda byte a byte el XML de las normas citadas en politicas/legislacion_comun_v1.json
   y el de sus acuerdos del Congreso.

No cubre de forma sistematica leyes ordinarias, reales decretos ni ordenes.

Uso (desde la raiz):  python scripts/legislacion_descarga.py
Solo biblioteca estandar y curl.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

from descarga_comun import ROOT, save, write_manifest
from exterior_descarga import curl_path

ATTEMPTS = 5
START, CUTOFF = dt.date(2025, 12, 1), dt.date(2026, 11, 28)
BASE = ROOT / "data" / "raw" / "legislacion"
OUT = ROOT / "data" / "processed" / "legislacion_v1"
LIST = ROOT / "politicas" / "legislacion_comun_v1.json"
SUMMARY = "https://www.boe.es/datosabiertos/api/boe/sumario/"
XML = "https://www.boe.es/diario_boe/xml.php?id="


def day(date: dt.date) -> tuple[dt.date, str, list[tuple[str, str]]]:
    """(fecha, sha256 de la respuesta, [(identificador, titulo)]). Domingo: sin sumario."""
    command = [curl_path(), "-sS", "--max-time", "90", "--retry", "3",
               "-H", "Accept: application/json", f"{SUMMARY}{date:%Y%m%d}"]
    for attempt in range(1, ATTEMPTS + 1):
        done = subprocess.run(command, capture_output=True)
        raw = done.stdout
        if date.weekday() == 6 and b"<code>404</code>" in raw:
            return date, "", []  # domingo sin BOE: la API responde 404 en XML
        try:
            data = json.loads(raw.decode("utf-8"))
            break
        except ValueError:
            if attempt == ATTEMPTS:
                raise ValueError(f"{date}: respuesta no valida tras {ATTEMPTS} intentos "
                                 f"(curl {done.returncode}, {done.stdout[:120]!r}, {done.stderr[:200]!r})")
            time.sleep(3 * attempt)
    code = data.get("status", {}).get("code")
    if code != "200":
        if date.weekday() != 6:
            raise ValueError(f"{date}: sin sumario (codigo {code})")
        return date, "", []
    found: list[tuple[str, str]] = []

    def walk(node) -> None:
        if isinstance(node, dict):
            if "identificador" in node and "titulo" in node:
                found.append((node["identificador"], node["titulo"]))
        for child in (node.values() if isinstance(node, dict) else node if isinstance(node, list) else ()):
            walk(child)

    walk(data["data"])
    return date, hashlib.sha256(raw).hexdigest(), found


def screen() -> None:
    days = [START + dt.timedelta(i) for i in range((CUTOFF - START).days + 1)]
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(day, days))
    decrees, agreements = {}, {}
    for date, _, items in results:
        for ident, title in items:
            decree = re.match(r"Real Decreto-ley (\d+/\d{4}), de", title)
            if decree and ident.startswith("BOE-A"):
                decrees[decree.group(1)] = (date, ident, title)
            agreement = re.search(r"Acuerdo de (convalidación|derogación) del Real Decreto-ley (\d+/\d{4})", title)
            if agreement and "Congreso" in title:
                agreements[agreement.group(2)] = (agreement.group(1), date, ident)
    last = max(int(n.split("/")[0]) for n in decrees if n.endswith("/2026"))
    missing = [n for n in range(1, last + 1) if f"{n}/2026" not in decrees]
    if missing:
        raise ValueError(f"faltan reales decretos-ley de 2026: {missing}")
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["numero", "fecha_boe", "boe_id", "acuerdo_congreso", "fecha_acuerdo_boe",
                     "acuerdo_boe_id", "titulo"])
    for number, (date, ident, title) in sorted(decrees.items(), key=lambda x: (x[1][0], x[1][1])):
        state, when, agreement_id = agreements.get(number, ("sin_acuerdo_publicado_al_corte", "", ""))
        writer.writerow([number, date, ident, state, when, agreement_id, title])
    OUT.mkdir(parents=True, exist_ok=True)
    content = buffer.getvalue()
    (OUT / "criba_rdl.csv").write_text(content, encoding="utf-8", newline="\n")
    (OUT / "manifest.json").write_text(json.dumps({
        "id": "legislacion_v1", "script": "scripts/legislacion_descarga.py",
        "periodo": [str(START), str(CUTOFF)], "fuente": SUMMARY,
        "fecha_criba_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reales_decretos_ley": len(decrees), "ficheros_sha256": {
            "criba_rdl.csv": hashlib.sha256(content.encode()).hexdigest()},
        "sumarios_sha256": {str(date): digest for date, digest, _ in results if digest},
        "nota": "Las respuestas de los sumarios no se archivan; solo su huella y la criba.",
    }, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print(f"criba: {len(decrees)} reales decretos-ley")


def archive() -> None:
    listing = json.loads(LIST.read_text(encoding="utf-8"))
    wanted: dict[str, str] = {}
    for entry in listing["normas"]:
        for ident in entry["boe_ids"]:
            wanted.setdefault(ident, f"Norma citada en {entry['id']}")
    for item in listing["seguimiento_rdl_pendientes"]:
        wanted.setdefault(item["boe_id"], f"Seguimiento del RDL {item['numero']}")
    wanted.setdefault(listing["convocatoria_electoral"]["boe_id"], "Convocatoria de las elecciones")
    rows = list(csv.DictReader((OUT / "criba_rdl.csv").read_text(encoding="utf-8").splitlines()))
    for row in rows:
        derogated = row["acuerdo_congreso"] == "derogación"
        if row["acuerdo_boe_id"] and (row["boe_id"] in wanted or derogated):
            wanted.setdefault(row["acuerdo_boe_id"], f"Acuerdo del Congreso sobre el RDL {row['numero']}")
    for ident, reason in sorted(wanted.items()):
        save(BASE, "legislacion", "boe", f"{ident}.xml", ident, XML + ident, "BOE",
             ident.encode(), reason)
    write_manifest(BASE, "legislacion", "scripts/legislacion_descarga.py")


def main() -> int:
    screen()
    archive()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
