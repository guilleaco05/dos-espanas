"""Archivo de los programas originales.

El registro (versionado) guarda procedencia y huella; el PDF queda en local, en
data/raw/programas/. Este modulo no descarga nada: el fichero se obtiene a mano
desde la fuente oficial, con el mismo procedimiento para todos los partidos.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

from nucleo_contable.schema import MissingValueError, ValidationError

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "politicas" / "programas_v1.json"
FOLDER = "data/raw/programas"
PARTIES = ("pp", "psoe")
ENTRY_KEYS = ("documento_id", "partido_id", "url_pagina_oficial", "url_documento", "estado",
              "fecha_publicacion", "evidencia_fecha_publicacion", "fecha_descarga", "metodo_obtencion",
              "descargado_por", "fichero", "sha256", "tamano_bytes", "paginas_pdf", "convocatoria",
              "evidencia_convocatoria", "intentos_de_descarga", "nota")
CALL = {"denominacion": "Elecciones generales de 29-11-2026", "norma": "Real Decreto 806/2026",
        "boe_id": "BOE-A-2026-20742"}
#: Se rellenan al archivar; antes deben ser null.
ARCHIVE_KEYS = ("fecha_descarga", "metodo_obtencion", "descargado_por", "fichero", "sha256", "tamano_bytes")
METHODS = ("descarga_manual_navegador", "entregado_por_el_partido", "descarga_directa_url_oficial")


def validate_entry(entry: dict) -> None:
    where = entry.get("documento_id", "?")
    if set(entry) != set(ENTRY_KEYS):
        raise ValidationError(f"{where}: claves del registro incorrectas {sorted(set(entry) ^ set(ENTRY_KEYS))}")
    if entry["partido_id"] not in PARTIES:
        raise ValidationError(f"{where}: partido desconocido")
    for key in ("url_pagina_oficial", "url_documento"):
        if not str(entry[key] or "").startswith("https://"):
            raise MissingValueError(f"{where}: falta la fuente oficial {key}")
    if entry["convocatoria"] != CALL:
        raise ValidationError(f"{where}: solo se admiten programas de {CALL['denominacion']}")
    if (entry["fecha_publicacion"] is None) != (entry["evidencia_fecha_publicacion"] is None):
        raise ValidationError(f"{where}: la fecha de publicacion y su evidencia van juntas")
    if entry["estado"] == "pendiente_de_archivo":
        filled = [k for k in (*ARCHIVE_KEYS, "paginas_pdf") if entry[k] is not None]
        if filled:
            raise ValidationError(f"{where}: pendiente con datos de archivo {filled}")
    elif entry["estado"] == "archivado":
        missing = [k for k in (*ARCHIVE_KEYS, "evidencia_convocatoria") if not entry[k]]
        if missing:
            raise MissingValueError(f"{where}: archivado sin {missing}")
        if entry["metodo_obtencion"] not in METHODS:
            raise ValidationError(f"{where}: metodo de obtencion desconocido")
        date.fromisoformat(entry["fecha_descarga"])
    else:
        raise ValidationError(f"{where}: estado desconocido {entry['estado']!r}")


def load_registry(path: Path = REGISTRY) -> dict[str, dict]:
    entries = json.loads(path.read_text(encoding="utf-8"))["programas"]
    for entry in entries:
        validate_entry(entry)
    result = {e["documento_id"]: e for e in entries}
    if len(result) != len(entries):
        raise ValidationError("documento_id repetido en el registro")
    return result


def verify_files(registry: dict[str, dict], root: Path = ROOT) -> list[str]:
    """Programas archivados cuyo fichero falta o no coincide con la huella."""
    failures = []
    for ident, entry in registry.items():
        if entry["estado"] == "archivado":
            path = root / entry["fichero"]
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
                failures.append(ident)
    return failures


def require_both_archived(registry: dict[str, dict], root: Path = ROOT) -> None:
    """Condicion para empezar la extraccion comparada (protocolo, apartado 1)."""
    done = {e["partido_id"] for e in registry.values() if e["estado"] == "archivado"}
    missing = sorted(set(PARTIES) - done)
    if missing:
        raise MissingValueError(f"la extraccion comparada no empieza: faltan los programas de {missing}")
    failures = verify_files(registry, root)
    if failures:
        raise ValidationError(f"programas archivados que no coinciden con su huella: {failures}")


def archive(registry_path: Path, document_id: str, source: Path, *, downloaded_on: str, method: str,
            downloaded_by: str, call_evidence: str, pages: int | None = None,
            published_on: str | None = None,
            published_evidence: str | None = None, root: Path = ROOT) -> dict:
    """Copia byte a byte el PDF obtenido a mano y completa su entrada. No sobrescribe."""
    data = json.loads(registry_path.read_text(encoding="utf-8"))
    entry = next((e for e in data["programas"] if e["documento_id"] == document_id), None)
    if entry is None:
        raise ValidationError(f"documento no previsto: {document_id!r}")
    if entry["estado"] == "archivado":
        raise ValidationError(f"{document_id}: ya archivado; una version nueva necesita otra entrada")
    raw = Path(source).read_bytes()
    if not raw.startswith(b"%PDF"):
        raise ValidationError(f"{source}: no es un PDF (posible pagina de bloqueo); no se archiva")
    digest = hashlib.sha256(raw).hexdigest()
    relative = f"{FOLDER}/{entry['partido_id']}/{document_id}__{digest[:12]}.pdf"
    entry.update(estado="archivado", fecha_descarga=downloaded_on, metodo_obtencion=method,
                 descargado_por=downloaded_by, fichero=relative, sha256=digest, tamano_bytes=len(raw),
                 paginas_pdf=pages, evidencia_convocatoria=call_evidence)
    if published_on is not None or published_evidence is not None:
        entry.update(fecha_publicacion=published_on, evidencia_fecha_publicacion=published_evidence)
    validate_entry(entry)
    destination = root / relative
    if destination.exists():
        raise ValidationError(f"{relative}: ya existe; no se sobrescribe un original")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(raw)
    registry_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return entry
