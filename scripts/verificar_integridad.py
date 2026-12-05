"""Comprueba la integridad de originales, core_v2 y baseline. Solo lectura.

  - Originales: SHA-256 byte a byte frente a todos los manifiestos y sidecars.
  - Derivados con huella en su manifiesto (senda de PIB y criba legislativa).
  - Programas archivados frente a su registro.
  - core_v2: sello (LF) y reconstruccion desde los originales en una carpeta
    temporal, comparando el contenido de los cuatro ficheros.
  - Baseline: no tenia SHA-256 registrado. Se compara con el contenido versionado
    en HEAD y se muestran sus huellas.

Uso (desde la raiz):  python scripts/verificar_integridad.py
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from comparacion.programas import load_registry, verify_files  # noqa: E402

BASELINE = "data/baseline_2026-11-27.json"
PANEL = "data/processed/core_v2"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def lf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def check_originals() -> tuple[int, list[str]]:
    total, failures = 0, []
    for path in sorted((ROOT / "data/raw").glob("*/manifest.json")):
        manifest = json.loads(path.read_text(encoding="utf-8-sig"))
        for item in manifest["descargas"]:
            total += 1
            data = (ROOT / item["fichero"]).read_bytes()
            meta = json.loads((ROOT / f"{item['fichero']}.meta.json").read_text(encoding="utf-8-sig"))
            expected = {item["sha256"].lower(), meta["sha256"].lower()}
            if expected != {sha(data)} or len(data) != item.get("tamano_bytes", len(data)):
                failures.append(item["fichero"])
    return total, failures


def check_derived() -> list[str]:
    """Ficheros derivados de las carpetas nuevas, con huella en LF."""
    failures = []
    for folder in ("pib_nominal_v1", "legislacion_v1"):
        base = ROOT / "data/processed" / folder
        manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
        failures += [f"{folder}/{name}" for name, digest in manifest["ficheros_sha256"].items()
                     if sha(lf((base / name).read_bytes())) != digest]
    return failures


def check_panel() -> tuple[list[str], list[str]]:
    lock = json.loads((ROOT / "nucleo_contable/core_v2_reference.json").read_text(encoding="utf-8"))
    seal = [name for name, digest in lock["files_sha256_lf"].items() if sha(lf((ROOT / name).read_bytes())) != digest]
    spec = importlib.util.spec_from_file_location("build_v2", ROOT / "scripts/p0_2_core_build_v2.py")
    build = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = build
    spec.loader.exec_module(build)
    different = []
    with tempfile.TemporaryDirectory() as folder:
        build.OUT = Path(folder)
        with contextlib.redirect_stdout(io.StringIO()):
            build.main()
        for path in sorted((ROOT / PANEL).iterdir()):
            rebuilt = Path(folder) / path.name
            if not rebuilt.is_file() or lf(rebuilt.read_bytes()) != lf(path.read_bytes()):
                different.append(path.name)
    return seal, different


def main() -> int:
    total, raw_failures = check_originals()
    print(f"Originales: {total - len(raw_failures)}/{total} coinciden byte a byte {raw_failures or ''}")
    derived_failures = check_derived()
    print(f"Derivados con huella: {'correctos' if not derived_failures else derived_failures}")
    registry = load_registry()
    program_failures = verify_files(registry)
    archived = sum(e["estado"] == "archivado" for e in registry.values())
    print(f"Programas archivados: {archived}/{len(registry)} {program_failures or ''}")
    raw_failures += derived_failures + program_failures
    seal, different = check_panel()
    print(f"core_v2 sello: {'correcto' if not seal else seal}")
    print(f"core_v2 reconstruido desde originales: {'identico (ignorando CRLF/LF)' if not different else different}")
    for path in sorted((ROOT / PANEL).iterdir()):
        print(f"  {path.name:<24} bytes {sha(path.read_bytes())}\n  {'':<24} LF    {sha(lf(path.read_bytes()))}")
    working = (ROOT / BASELINE).read_bytes()
    committed = subprocess.run(["git", "show", f"HEAD:{BASELINE}"], cwd=ROOT, capture_output=True, check=True).stdout
    same = lf(working) == lf(committed)
    print(f"Baseline frente a HEAD: {'mismo contenido' if same else 'DIFIERE'}")
    print(f"  disco  bytes {sha(working)}\n  HEAD   bytes {sha(committed)}\n  disco  LF    {sha(lf(working))}")
    return 0 if not (raw_failures or seal or different) and same else 1


if __name__ == "__main__":
    raise SystemExit(main())
