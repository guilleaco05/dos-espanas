"""Bases de la calculadora a partir de los originales archivados (docs/DATOS_FISCALES.md)."""

from __future__ import annotations

import csv
import hashlib
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "fiscal_v1"
SALIDA = ROOT / "data" / "processed" / "fiscal_v1" / "bases.json"
DEDUCCIONES = ("547", "549", "552", "560", "562", "567", "607", "608")
ANIO_IRPF, ANIO_IS, ANIO_IVA = 2024, 2024, 2025


def _celdas(path: Path) -> list[str]:
    texto = re.sub(r"<script.*?</script>|<style.*?</style>", "", path.read_text(encoding="utf-8"), flags=re.S)
    texto = html.unescape(re.sub(r"<[^>]+>", "|", texto))
    return [c.strip() for c in texto.split("|") if c.strip()]


def _numero(texto: str) -> float:
    return float(texto.replace(".", "").replace(",", "."))


def deduccion(codigo: str) -> dict:
    """Fila `Total` de la partida: declaraciones, %, con partida, %, importe, %, media."""
    path = RAW / "aeat" / f"irpf_deduccion_{codigo}_{ANIO_IRPF}.html"
    celdas = _celdas(path)
    if "Unidad: Importe en euros" not in celdas:
        raise ValueError(f"{path.name}: unidad no reconocida")
    total = len(celdas) - 1 - celdas[::-1].index("Total")
    declarantes, importe, media = (_numero(celdas[total + k]) for k in (3, 5, 7))
    if abs(importe / declarantes - media) > 1:
        raise ValueError(f"{path.name}: la fila de totales no cuadra")
    nombre = next(c for c in celdas if c.startswith(f"{codigo}. "))
    return {"nombre": nombre.removeprefix(f"{codigo}. "), "importe_eur": importe}


def bases_is() -> dict:
    """Base imponible positiva por tramo de cifra de negocios (miles de euros en el original)."""
    celdas = _celdas(RAW / "aeat" / f"is_cifra_negocios_{ANIO_IS}.html")
    tramo = re.compile(r"^(?:([\d.]+) - ([\d.]+)|(?:Mayor|M.s) de ([\d.]+)|> ?([\d.]+))$")
    filas, total = {}, None
    for i, celda in enumerate(celdas):
        if celda == "Total" and total is None and re.fullmatch(r"[\d.]+", celdas[i + 1]):
            total = _numero(celdas[i + 7]) * 1000
        encontrado = tramo.match(celda)
        if encontrado and celda not in filas and re.fullmatch(r"[\d.]+", celdas[i + 1]):
            desde, hasta, mayor, signo = encontrado.groups()
            filas[celda] = {"desde_miles": _numero(desde or mayor or signo),
                            "hasta_miles": None if hasta is None else _numero(hasta),
                            "base_eur": _numero(celdas[i + 7]) * 1000}
    if total is None or abs(sum(f["base_eur"] for f in filas.values()) - total) > total * 1e-4:
        raise ValueError("Sociedades: los tramos no suman el total")
    return {"tramos": sorted(filas.values(), key=lambda f: f["desde_miles"]), "total_eur": total}


def _anual(variable: str, anio: int) -> float:
    with (ROOT / "data" / "processed" / "core_v2" / "core_annual_wide.csv").open(encoding="utf-8") as handle:
        return next(float(r[variable]) for r in csv.DictReader(handle) if r["year"] == str(anio))


def consumo() -> dict:
    """Gasto de los hogares por categoria: media por persona de la EPF por poblacion a 1 de enero."""
    series = json.loads((RAW / "ine" / "epf_73781_2025.json").read_text(encoding="utf-8"))
    poblacion = _anual("population_total_pjan", ANIO_IVA)
    salida = {}
    for serie in series:
        nombre = serie["Nombre"]
        if not all(t in nombre for t in ("Gasto total.", "Gasto medio por persona", "Precios corrientes")):
            continue
        categoria = nombre.split(". ")[0].strip()
        datos = [d for d in serie["Data"] if d["Anyo"] == ANIO_IVA and d["Valor"] is not None]
        if not datos:
            continue
        if categoria in salida:
            raise ValueError(f"categoria repetida: {categoria}")
        salida[categoria] = datos[0]["Valor"] * poblacion
    return salida


def construir() -> dict:
    return {
        "id": "fiscal_v1", "unidad": "euros",
        "ejercicios": {"irpf": ANIO_IRPF, "iva": ANIO_IVA, "is": ANIO_IS},
        "pib_eur": {str(a): _anual("gdp_nominal_meur", a) * 1e6 for a in sorted({ANIO_IRPF, ANIO_IS, ANIO_IVA})},
        "originales_sha256": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                              for p in sorted(RAW.glob("*/*")) if not p.name.endswith(".meta.json")},
        "irpf_deducciones": {c: deduccion(c) for c in DEDUCCIONES},
        "is_bases": bases_is(),
        "iva_consumo": consumo()}


def main() -> int:
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(construir(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
