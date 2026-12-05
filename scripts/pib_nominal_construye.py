"""Construye la senda comun de PIB nominal 2025-2046 en data/processed/pib_nominal_v1/.

  2025        observado (el mismo dato del nucleo contable)
  2026-2028   tasas de la prevision de otonio 2026 de la Comision (PIB real y deflactor)
  2029-2046   real: PIB potencial del Ageing Report 2027; deflactor: SUPUESTO PROPIO
              (se toma la senda de IPCA del mismo informe como aproximacion)

Los niveles en euros desde 2026 son un CALCULO PROPIO: se encadenan tasas.
No usa el motor ni ninguna politica.

Uso (desde la raiz):  python scripts/pib_nominal_construye.py
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nucleo_contable.init_state import load_state_2025  # noqa: E402

RAW = ROOT / "data" / "raw" / "pib_nominal" / "comision_europea"
OUT = ROOT / "data" / "processed" / "pib_nominal_v1"
FICHES_2027 = RAW / "ec_ageing_report_2027_country_fiches.xlsx"
FICHES_2024 = ROOT / "data/raw/pensiones/comision_europea/ec_ageing_report_2024_country_fiches.xlsx"
YEARS = range(2025, 2047)
FIRST_LONG_TERM_YEAR = 2029
DEFLATOR_SENSITIVITY_PP = 0.5

#: Transcritos a mano de la tabla III.7.1 (Spain), pagina 137 del PDF ip348. % anual.
AUTUMN_2026_REAL = {2026: 2.6, 2027: 2.1, 2028: 1.9}
AUTUMN_2026_DEFLATOR = {2026: 3.0, 2027: 3.1, 2028: 2.4}

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def sheet_cells(path: Path, sheet: str) -> dict[str, str]:
    with zipfile.ZipFile(path) as book:
        def xml(name: str):
            return ElementTree.fromstring(book.read(name))
        strings = ["".join(t.text or "" for t in item.iter(f"{{{NS['m']}}}t"))
                   for item in xml("xl/sharedStrings.xml").findall("m:si", NS)]
        targets = {r.get("Id"): r.get("Target").lstrip("/") for r in xml("xl/_rels/workbook.xml.rels")}
        found = [s for s in xml("xl/workbook.xml").find("m:sheets", NS) if s.get("name") == sheet]
        if len(found) != 1:
            raise ValueError(f"{path.name}: no hay una unica hoja {sheet!r}")
        target = targets[found[0].get(REL)]
        cells = {}
        for cell in xml(target if target.startswith("xl/") else f"xl/{target}").iter(f"{{{NS['m']}}}c"):
            value = cell.find("m:v", NS)
            if value is not None:
                cells[cell.get("r")] = strings[int(value.text)] if cell.get("t") == "s" else value.text
        return cells


def _split(reference: str) -> tuple[str, int]:
    letters = reference.rstrip("0123456789")
    return letters, int(reference[len(letters):])


def annual_row(cells: dict[str, str], section: str, label: str) -> dict[int, float]:
    """Fila `label` de la seccion `section`; los anios estan en la fila de la cabecera."""
    heads = [_split(r)[1] for r, v in cells.items() if r.startswith("B") and v.strip() == section]
    if len(heads) != 1:
        raise ValueError(f"seccion no unica: {section!r}")
    head = heads[0]
    rows = sorted(_split(r)[1] for r, v in cells.items()
                  if r.startswith("B") and v.strip() == label and _split(r)[1] > head)
    if not rows:
        raise ValueError(f"fila no encontrada: {label!r}")
    result = {}
    for reference, value in cells.items():
        column, row = _split(reference)
        if row != head or column in ("B", "C"):
            continue
        year = int(float(value))
        data = cells.get(f"{column}{rows[0]}")
        if data is None:
            raise ValueError(f"{label} {year}: celda vacia")
        result[year] = float(data)
    return result


def official_long_term() -> tuple[dict[int, float], dict[int, float], dict[int, float]]:
    """(PIB potencial AR2027, IPCA AR2027, PIB potencial AR2024)."""
    new = sheet_cells(FICHES_2027, "ES")
    old = sheet_cells(FICHES_2024, "ESa")
    return (annual_row(new, "Macroeconomic assumptions", "Potential GDP (growth rate)"),
            annual_row(new, "Macroeconomic assumptions", "HICP (growth rate)"),
            annual_row(old, "Macroeconomic assumptions", "Potential GDP (growth rate)"))


def build_rows(gdp_2025: float) -> list[dict]:
    potential, hicp, potential_2024 = official_long_term()
    variants = {  # nombre -> (desplazamiento del deflactor desde 2029, PIB real de largo plazo)
        "central": (0.0, potential),
        "deflactor_menos": (-DEFLATOR_SENSITIVITY_PP, potential),
        "deflactor_mas": (DEFLATOR_SENSITIVITY_PP, potential),
        "real_ageing_2024": (0.0, potential_2024),
    }
    rows = []
    for variant, (shift, long_real) in variants.items():
        level = gdp_2025
        for year in YEARS:
            if year == 2025:
                real = deflator = None
                nature = ("observado_provisional", "observado", "observado")
                sources = ("nucleo_core_v2", "nucleo_core_v2")
            elif year < FIRST_LONG_TERM_YEAR:
                real, deflator = AUTUMN_2026_REAL[year], AUTUMN_2026_DEFLATOR[year]
                nature = ("calculo_propio_sobre_prevision_oficial", "prevision_oficial", "prevision_oficial")
                sources = ("ec_prevision_otonio_2026", "ec_prevision_otonio_2026")
            else:
                real, deflator = long_real[year], hicp[year] + shift
                old = variant == "real_ageing_2024"
                nature = ("estimacion_propia", "supuesto_oficial_largo_plazo", "supuesto_propio")
                sources = ("ec_ageing_report_2024_fichas" if old else "ec_ageing_report_2027_fichas",
                           "propio_ipca_ageing_2027" + (f"{shift:+.1f}pp" if shift else ""))
            if real is not None:
                # Se encadena con las mismas cifras que se publican en el fichero.
                real, deflator = round(real, 6), round(deflator, 6)
                level *= (1 + real / 100) * (1 + deflator / 100)
            rows.append({
                "variante": variant, "anio": year, "pib_nominal_meur": f"{level:.1f}",
                "crecimiento_real_pct": "" if real is None else f"{real:.6f}",
                "deflactor_pct": "" if deflator is None else f"{deflator:.6f}",
                "naturaleza_nivel": nature[0], "naturaleza_real": nature[1], "naturaleza_deflactor": nature[2],
                "fuente_real": sources[0], "fuente_deflactor": sources[1]})
    return rows


def render_csv(rows: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    content = render_csv(build_rows(load_state_2025().observed("gdp_nominal_meur")))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "senda_pib_nominal.csv").write_text(content, encoding="utf-8", newline="\n")
    (OUT / "manifest.json").write_text(json.dumps({
        "id": "pib_nominal_v1", "script": "scripts/pib_nominal_construye.py",
        "estado": "propuesta_pendiente_de_aprobacion", "unidad": "millones EUR corrientes",
        "uso": "Solo como denominador para convertir importes a % del PIB. No es una proyeccion oficial "
               "ni una salida del motor.",
        "ficheros_sha256": {"senda_pib_nominal.csv": hashlib.sha256(content.encode()).hexdigest()},
        "insumos_sha256": {p.relative_to(ROOT).as_posix(): sha(p) for p in (
            FICHES_2027, RAW / "ec_ip348_prevision_otonio_2026.pdf", FICHES_2024)},
        "transcrito_a_mano": {"documento": "ec_ip348_prevision_otonio_2026.pdf", "pagina_pdf": 137,
                              "tabla": "III.7.1 Spain", "pib_real_pct": AUTUMN_2026_REAL,
                              "deflactor_pct": AUTUMN_2026_DEFLATOR},
        "supuestos_propios": [
            "Niveles desde 2026: encadenamiento de tasas publicadas con un decimal (2026-2028).",
            "2029-2046: el PIB potencial se usa como PIB real.",
            "2029-2046: el deflactor del PIB se iguala al IPCA supuesto en el Ageing Report 2027.",
            "Empalme sobre el nivel de 2028 de la prevision de otonio de tasas calculadas sobre la de primavera.",
            f"Sensibilidad del deflactor: +/-{DEFLATOR_SENSITIVITY_PP} pp, amplitud elegida sin fuente."],
    }, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print("senda_pib_nominal.csv escrito")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
