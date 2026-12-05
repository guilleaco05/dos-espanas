"""Guardado de originales con sidecar y manifiesto. Nunca sobrescribe un original."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from exterior_descarga import ROOT, fetch


def save(base: Path, group: str, folder: str, name: str, ident: str, url: str, body: str,
         required: bytes, reason: str, published: str | None = None) -> None:
    """Descarga `url` byte a byte. Exige HTTP 200 y que la respuesta contenga `required`."""
    dest = base / folder / name
    if dest.exists():
        print(f"[YA ] {name}: original existente, no se sobrescribe")
        return
    raw, status, final_url, modified = fetch(url)
    if status != 200 or not raw:
        raise ValueError(f"{ident}: HTTP {status}, {len(raw)} bytes")
    if required not in raw:
        raise ValueError(f"{ident}: la respuesta no contiene {required!r}")
    meta = {
        "id": ident, "grupo": group, "organismo": body,
        "fichero": dest.relative_to(ROOT).as_posix(), "url_peticion": url, "url_final": final_url,
        "http_status": status, "http_last_modified": modified, "fecha_publicacion": published,
        "fecha_descarga_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tamano_bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "motivo": reason,
    }
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)
    dest.with_name(name + ".meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print(f"[OK ] {name}: {len(raw)} bytes")


def write_manifest(base: Path, group: str, script: str) -> None:
    sidecars = sorted(base.glob("*/*.meta.json"))
    (base / "manifest.json").write_text(json.dumps(
        {"grupo": group, "script": script,
         "descargas": [json.loads(p.read_text(encoding="utf-8")) for p in sidecars]},
        ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
