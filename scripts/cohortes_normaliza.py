"""Normaliza los datos del mecanismo de cohortes en data/processed/cohortes_v1/.

  mortalidad_ine.csv         riesgo de muerte por sexo y edad, 2026-2047 (INE)
  movimientos_anuales.csv    altas y bajas por clase, 2021-2025: numero y pension media
  plantilla_anual.csv        pensiones en vigor por clase, diciembre 2022-2025
  altas_sexo_2026_09.csv     pension media de las altas por clase y sexo (un mes)
  salarios_precios.csv       remuneracion por ocupado e IAPC, 1996-2025
  ageing_report_nuevas.csv   tasa de sustitucion y carrera de las nuevas pensiones (AR 2024)
  descomposicion_observada.csv  efecto de altas y bajas en la pension media, 2022-2025
  manifest.json

Uso (desde la raiz):  python scripts/cohortes_normaliza.py
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from nucleo_contable.init_state import load_panel  # noqa: E402
from pensiones_normaliza import close, sheet, sidecars  # noqa: E402

OUT = ROOT / "data" / "processed" / "cohortes_v1"
PENSIONS = ROOT / "data" / "processed" / "pensiones_v1"
MORTALITY_META = ROOT / "data" / "raw" / "cohortes" / "ine" / "ine_prop_36774_mortalidad_proyectada.csv.meta.json"
CLASSES = ("jubilacion", "incapacidad", "viudedad", "orfandad", "familiares")
#: Columnas (numero, pension media) en las hojas de evolucion de altas y bajas.
FLOW_COLUMNS = {"total": ("C", "D"), "incapacidad": ("E", "F"), "jubilacion": ("G", "H"),
                "viudedad": ("I", "J"), "orfandad": ("K", "L"), "familiares": ("M", "N")}
STOCK_COLUMNS = {"total": ("C", "E"), "incapacidad": ("F", "H"), "jubilacion": ("I", "K"),
                 "viudedad": ("L", "N"), "orfandad": ("O", "Q"), "familiares": ("R", "T")}
SEX_COLUMNS = {"total": ("B", "D"), "incapacidad": ("E", "G"), "jubilacion": ("H", "J"),
               "viudedad": ("K", "M"), "orfandad": ("N", "P"), "familiares": ("Q", "S")}


def annual_rows(meta: dict, name: str) -> dict[int, dict]:
    """Primera aparicion de cada anio: las siguientes son variaciones porcentuales."""
    found: dict[int, dict] = {}
    for _, cells in sorted(sheet(meta, name).items()):
        label = cells.get("A", "")
        if re.fullmatch(r"202[1-5]", label) and "B" not in cells and int(label) not in found:
            found[int(label)] = cells
    if sorted(found) != list(range(2021, 2026)):
        raise ValueError(f"{name}: anios inesperados {sorted(found)}")
    return found


def movements(meta: dict) -> list[list]:
    rows = []
    for kind, name in (("alta", "EVO_altas_ambos_sexos"), ("baja", "EVO_bajas_ambos_sexos")):
        for year, cells in sorted(annual_rows(meta, name).items()):
            counts = {c: float(cells[n]) for c, (n, _) in FLOW_COLUMNS.items()}
            close(f"{name} {year}: clases suman total", sum(counts[c] for c in CLASSES), counts["total"], 0.5)
            rows += [[year, kind, c, format(counts[c], ".10g"), format(float(cells[FLOW_COLUMNS[c][1]]), ".10g")]
                     for c in FLOW_COLUMNS]
    return rows


def stock(meta: dict) -> list[list]:
    found = {}
    for _, cells in sorted(sheet(meta, "S_Total").items()):
        label = cells.get("A", "")
        if cells.get("B") == "31 diciembre" and re.fullmatch(r"202[2-5]", label) and int(label) not in found:
            found[int(label)] = cells
    if sorted(found) != list(range(2022, 2026)):
        raise ValueError("S_Total: faltan diciembres")
    return [[year, c, format(float(cells[n]), ".10g"), format(float(cells[m]), ".10g")]
            for year, cells in sorted(found.items()) for c, (n, m) in STOCK_COLUMNS.items()]


def entries_by_sex(meta: dict) -> list[list]:
    ordered = [c for _, c in sorted(sheet(meta, "A_régimen y sexo").items())]
    totals = [c for c in ordered if c.get("A") == "Total sistema"]
    if len(totals) != 3:
        raise ValueError("A_régimen y sexo ha cambiado de formato")
    rows = []
    for sex, cells in zip(("T", "M", "F"), totals):
        rows += [[sex, c, format(float(cells[n]), ".10g"), format(float(cells[m]), ".10g")]
                 for c, (n, m) in SEX_COLUMNS.items()]
    return rows


def wages_prices() -> list[list]:
    panel = load_panel(ROOT)
    return [[year, format(panel.observation("compensation_per_employee_eur", year).value, ".10g"),
             format(panel.observation("hicp_headline_pct", year).value, ".10g")] for year in range(1996, 2026)]


def ageing_report_new(meta: dict) -> list[list]:
    rows = sheet(meta, "ESb")
    header = next(c for _, c in sorted(rows.items()) if c.get("D", "").split(".")[0] == "2022")
    columns = {int(float(v)): col for col, v in header.items()
               if re.fullmatch(r"20\d\d(\.0)?", v) and 2022 <= float(v) <= 2050}
    wanted = {"Gross replacement rate at retirement (earnings-related public pensions)": "tasa_sustitucion_bruta_pct",
              "Average contributory period (new earnings-related pensions)": "periodo_cotizado_nuevas_anios",
              "Average accrual rate (new earnings-related pensions)": "tasa_devengo_nuevas_pct"}
    result = []
    for label, name in wanted.items():
        cells = next(c for _, c in sorted(rows.items()) if c.get("B", "").strip() == label)
        result += [[name, year, format(float(cells[col]), ".10g")] for year, col in sorted(columns.items())]
    return result


def decomposition(flows: list[list], stocks: list[list]) -> list[list]:
    """Efecto de altas y bajas sobre la pension media, y resto frente a la muestra intranual.

    altas = (A/N) x (a/m - 1);  bajas = (B/N) x (1 - b/m)
    N: media de las plantillas de dos diciembres; m: media de la plantilla en diciembre del anio.
    """
    f = {(int(y), kind, c): (float(n), float(m)) for y, kind, c, n, m in flows}
    s = {(int(y), c): (float(n), float(m)) for y, c, n, m in stocks}
    with (PENSIONS / "composition_samples.csv").open(encoding="utf-8") as handle:
        samples = {int(r["anio"]): float(r["efecto_composicion_anualizado_pct"]) for r in csv.DictReader(handle)}
    rows = []
    for year in range(2023, 2026):
        for c in ("total", *CLASSES):
            count, mean = (s[year - 1, c][0] + s[year, c][0]) / 2, s[year, c][1]
            entries, entry_mean = f[year, "alta", c]
            exits, exit_mean = f[year, "baja", c]
            entry = 100 * entries / count * (entry_mean / mean - 1)
            leaving = 100 * exits / count * (1 - exit_mean / mean)
            sample = samples.get(year) if c == "total" else None
            rows.append([year, c, format(entries / count * 100, ".6g"), format(exits / count * 100, ".6g"),
                         format(entry_mean / mean, ".6g"), format(exit_mean / mean, ".6g"),
                         format(entry, ".6g"), format(leaving, ".6g"), format(entry + leaving, ".6g"),
                         "" if sample is None else format(sample, ".6g"),
                         "" if sample is None else format(sample - entry - leaving, ".6g")])
    return rows


def write_csv(name: str, header: list[str], rows: list[list]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    (OUT / name).write_text(buffer.getvalue(), encoding="utf-8", newline="\n")
    return hashlib.sha256(buffer.getvalue().encode("utf-8")).hexdigest()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    metas = sidecars()
    mortality = json.loads(MORTALITY_META.read_text(encoding="utf-8"))
    raw = (ROOT / mortality["fichero"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != mortality["sha256"]:
        raise ValueError("el original de mortalidad no coincide con su huella")
    deaths = []
    for sex, age, year, value in (line.split(";") for line in raw.decode("utf-8-sig").splitlines()[1:]):
        if sex in ("Hombres", "Mujeres") and 2026 <= int(year) <= 2047:
            found = re.match(r"(\d+)", age)
            deaths.append([int(year), "M" if sex == "Hombres" else "F", int(found.group(1)),
                           format(float(value.replace(".", "").replace(",", ".")) / 1000, ".9g")])
    deaths.sort()
    if len(deaths) != 22 * 2 * 101:
        raise ValueError(f"mortalidad: {len(deaths)} filas, se esperaban {22 * 2 * 101}")
    book, report = metas["ss_libro_pensiones_202610"], metas["ec_ageing_report_2024_fichas"]
    flows, stocks = movements(book), stock(book)
    hashes = {
        "mortalidad_ine.csv": write_csv("mortalidad_ine.csv", ["anio", "sexo", "edad", "riesgo_muerte"], deaths),
        "movimientos_anuales.csv": write_csv(
            "movimientos_anuales.csv", ["anio", "movimiento", "clase", "pensiones", "pension_media_eur_mes"], flows),
        "plantilla_anual.csv": write_csv(
            "plantilla_anual.csv", ["anio_diciembre", "clase", "pensiones", "pension_media_eur_mes"], stocks),
        "altas_sexo_2026_09.csv": write_csv(
            "altas_sexo_2026_09.csv", ["sexo", "clase", "pensiones", "pension_media_eur_mes"], entries_by_sex(book)),
        "salarios_precios.csv": write_csv(
            "salarios_precios.csv", ["anio", "remuneracion_por_ocupado_eur", "iapc_pct"], wages_prices()),
        "ageing_report_nuevas.csv": write_csv(
            "ageing_report_nuevas.csv", ["indicador", "anio", "valor"], ageing_report_new(report)),
        "descomposicion_observada.csv": write_csv(
            "descomposicion_observada.csv",
            ["anio", "clase", "altas_sobre_plantilla_pct", "bajas_sobre_plantilla_pct", "pension_alta_sobre_media",
             "pension_baja_sobre_media", "efecto_altas_pct", "efecto_bajas_pct", "efecto_flujos_pct",
             "crecimiento_extra_observado_pct", "resto_no_explicado_pct"], decomposition(flows, stocks)),
    }
    manifest = {
        "dataset": "cohortes_v1", "script": "scripts/cohortes_normaliza.py", "ficheros_sha256": hashes,
        "originales": {m["fichero"]: m["sha256"] for m in (mortality, book, report)},
        "otras_entradas": ["data/processed/core_v2 (salarios y precios)",
                           "data/processed/pensiones_v1/composition_samples.csv"]}
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print((OUT / "descomposicion_observada.csv").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
