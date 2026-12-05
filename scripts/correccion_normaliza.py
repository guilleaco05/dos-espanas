"""Normaliza los datos de la correccion 0.8.3 en data/processed/cohortes_v2/.

  estado_civil_2021.csv     casados o con pareja registrada por sexo y edad (Censo 2021)
  edad_matrimonio.csv       edad media al primer matrimonio por sexo, 1990-2024
  revalorizacion_legal.csv  revalorizacion general 2023-2026 (BOE)
  movimientos_sexo.csv      altas y bajas por sexo y clase: anual y acumulado enero-septiembre
  nomina_mensual.csv        pensiones y nomina mensual: diciembres 2022-2025, 2026 y los meses
                            de 2025 deducidos de la variacion interanual publicada
  clase_principal.csv       pensionistas por su clase principal (octubre 2026)
  resto_diciembre.csv       pension media de diciembre a diciembre: revalorizacion, altas,
                            bajas y resto, con la MISMA definicion que usa el modelo
  manifest.json

Uso (desde la raiz):  python scripts/correccion_normaliza.py
"""

from __future__ import annotations

import csv
import hashlib
import io
import itertools
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from pensiones_normaliza import close, sheet, sidecars  # noqa: E402

RAW = ROOT / "data" / "raw" / "cohortes_v2"
OUT = ROOT / "data" / "processed" / "cohortes_v2"
CLASSES = ("jubilacion", "incapacidad", "viudedad", "orfandad", "familiares")
FLOW_COLUMNS = {"total": ("C", "D"), "incapacidad": ("E", "F"), "jubilacion": ("G", "H"),
                "viudedad": ("I", "J"), "orfandad": ("K", "L"), "familiares": ("M", "N")}
STOCK_COLUMNS = {"total": ("C", "D"), "incapacidad": ("F", "G"), "jubilacion": ("I", "J"),
                 "viudedad": ("L", "M"), "orfandad": ("O", "P"), "familiares": ("R", "S")}
MONTHS = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre")
#: (anio, norma, texto del BOE que fija el porcentaje)
REVALUATION = ((2023, "BOE-A-2022-22694", "8,5"), (2024, "BOE-A-2023-26452", "3,8"),
               (2025, "BOE-A-2025-1560", "2,8"), (2026, "BOE-A-2026-2548", "2,7"))


def raw_files() -> dict[str, dict]:
    found = {}
    for path in sorted(RAW.glob("*/*.meta.json")):
        meta = json.loads(path.read_text(encoding="utf-8"))
        if hashlib.sha256((ROOT / meta["fichero"]).read_bytes()).hexdigest() != meta["sha256"]:
            raise ValueError(f"{meta['fichero']}: no coincide con su SHA-256")
        found[meta["id"]] = meta
    return found


def json_stat(meta: dict) -> list[tuple[dict[str, str], float]]:
    data = json.loads((ROOT / meta["fichero"]).read_text(encoding="utf-8"))
    ids = data["id"]
    codes = [sorted(data["dimension"][k]["category"]["index"], key=data["dimension"][k]["category"]["index"].get)
             for k in ids]
    return [(dict(zip(ids, combo)), float(data["value"][str(i)]))
            for i, combo in enumerate(itertools.product(*codes)) if str(i) in data["value"]]


def marital(meta: dict) -> list[list]:
    cells: dict[tuple[str, str], dict[str, float]] = {}
    for key, value in json_stat(meta):
        cells.setdefault((key["sex"], key["age"]), {})[key["marsta"]] = value
    groups = [(a, a + 4, f"Y{a}-{a + 4}") for a in range(15, 100, 5)] + [(100, 100, "Y_GE100")]
    rows = []
    for sex in ("M", "F"):
        for low, high, code in groups:
            item = cells[sex, code]
            known = item["TOTAL"] - item.get("UNK", 0.0)
            parts = sum(item.get(k, 0.0) for k in ("SIN", "MAR_REP", "WID_DTHREP", "DIV_DISREP"))
            close(f"estado civil {sex} {code}", parts, known, max(10.0, known * 1e-4))  # redondeo censal
            rows.append([sex, low, high, format(item.get("MAR_REP", 0.0), ".10g"), format(known, ".10g")])
    return rows


def marriage_age(meta: dict) -> list[list]:
    found: dict[int, dict[str, float]] = {}
    for key, value in json_stat(meta):
        if key["indic_de"] in ("MAGEMAR1", "FAGEMAR1"):
            found.setdefault(int(key["time"]), {})[key["indic_de"]] = value
    return [[year, v["MAGEMAR1"], v["FAGEMAR1"], format(v["MAGEMAR1"] - v["FAGEMAR1"], ".4g")]
            for year, v in sorted(found.items()) if len(v) == 2]


def revaluation(metas: dict) -> list[list]:
    previous = ROOT / "data" / "raw" / "ingresos_pensiones" / "boe"
    rows = []
    for year, norm, text in REVALUATION:
        own = next((m for m in metas.values() if m["fichero"].endswith(f"{norm}.xml")), None)
        path = ROOT / own["fichero"] if own else previous / f"{norm}.xml"
        plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", path.read_text(encoding="utf-8")))
        if not re.search(rf"revaloriz[^.]{{0,400}}\b{text} por ciento|\b{text} por ciento[^.]{{0,200}}revaloriz",
                         plain, re.IGNORECASE):
            raise ValueError(f"{norm}: no se encuentra la revalorizacion del {text} %")
        rows.append([year, text.replace(",", "."), norm])
    return rows


def flows_by_sex(meta: dict) -> list[list]:
    """Anual 2021-2025 y acumulado enero-septiembre de 2025 y 2026 (mismos meses)."""
    rows = []
    for movement, stem in (("alta", "altas"), ("baja", "bajas")):
        for sex, suffix in (("T", "ambos_sexos"), ("M", "hombres"), ("F", "mujeres")):
            ordered = [c for _, c in sorted(sheet(meta, f"EVO_{stem}_{suffix}").items())]
            annual, partial = {}, []
            for cells in ordered:
                label = cells.get("A", "")
                if re.fullmatch(r"202[1-5]", label) and "B" not in cells and int(label) not in annual:
                    annual[int(label)] = cells
                elif label == "Acumulado anual" and len(partial) < 2:
                    partial.append(cells)
            if sorted(annual) != list(range(2021, 2026)) or len(partial) != 2:
                raise ValueError(f"EVO_{stem}_{suffix}: formato inesperado")
            periods = [(str(y), c) for y, c in sorted(annual.items())]
            periods += [("2025_ene_sep", partial[0]), ("2026_ene_sep", partial[1])]
            for period, cells in periods:
                counts = {c: float(cells[n]) for c, (n, _) in FLOW_COLUMNS.items()}
                close(f"{stem} {sex} {period}", sum(counts[c] for c in CLASSES), counts["total"], 0.5)
                rows += [[period, movement, sex, c, format(counts[c], ".10g"),
                          format(float(cells[FLOW_COLUMNS[c][1]]), ".10g")] for c in FLOW_COLUMNS]
    index = {(r[0], r[1], r[2], r[3]): float(r[4]) for r in rows}
    for (period, movement, sex, kind), value in index.items():
        if sex == "T":
            parts = index[period, movement, "M", kind] + index[period, movement, "F", kind]
            # El total de ambos sexos incluye unos pocos casos sin sexo consignado.
            close(f"{movement} {period} {kind}: sexos", parts, value, max(60.0, value * 0.002))
    return rows


def monthly_payroll(meta: dict) -> list[list]:
    ordered = [c for _, c in sorted(sheet(meta, "S_Total").items())]
    split = next(i for i, c in enumerate(ordered) if c.get("A") == "Periodo")
    levels, changes = ordered[:split], ordered[split + 1:]
    rows = []
    for cells in levels:
        if cells.get("B") == "31 diciembre" and re.fullmatch(r"202[2-5]", cells.get("A", "")):
            rows += [[f"{cells['A']}-12-31", c, format(float(cells[n]), ".10g"),
                      format(float(cells[m]) / 1000, ".10g"), "publicado"] for c, (n, m) in STOCK_COLUMNS.items()]
    year_2026 = {}
    start = next(i for i, c in enumerate(levels) if c.get("A") == "2026")
    for month, cells in zip(MONTHS, levels[start:start + len(MONTHS)]):
        if cells["B"] != f"1 {month}":
            raise ValueError(f"S_Total: se esperaba 1 {month} y hay {cells['B']}")
        year_2026[month] = cells
    start = next(i for i, c in enumerate(changes) if c.get("A") == "2026")
    change = {}
    for month, cells in zip(MONTHS, changes[start:start + len(MONTHS)]):
        if cells["B"] != f"1 {month}":
            raise ValueError(f"S_Total (%): se esperaba 1 {month} y hay {cells['B']}")
        change[month] = cells
    #: En la tabla de variaciones las columnas son las mismas: numero e importe por clase.
    for number, month in enumerate(MONTHS, start=1):
        for kind, (n, m) in STOCK_COLUMNS.items():
            count, amount = float(year_2026[month][n]), float(year_2026[month][m]) / 1000
            rows.append([f"2026-{number:02d}-01", kind, format(count, ".10g"), format(amount, ".10g"), "publicado"])
            rows.append([f"2025-{number:02d}-01", kind,
                         format(count / (1 + float(change[month][n]) / 100), ".10g"),
                         format(amount / (1 + float(change[month][m]) / 100), ".10g"),
                         "deducido de la variacion interanual publicada"])
    return sorted(rows)


def principal_class(meta: dict) -> list[list]:
    cells_by_label = {c.get("A"): c for _, c in sorted(sheet(meta, "Pensionistas_sexo_edad").items())}
    names = {"Incapacidad Permanente": "incapacidad", "Jubilación": "jubilacion", "Viudedad": "viudedad",
             "Orfandad": "orfandad", "Favor de familiares": "familiares", "Total": "total"}
    return [[kind, cells_by_label[label]["B"], cells_by_label[label]["E"], cells_by_label[label]["H"]]
            for label, kind in names.items()]


def december_residual(flows: list[list], payroll: list[list], rates: list[list]) -> list[list]:
    """resto = (N[t] - altas) / ((1+r) N[t-1] - bajas) - 1, con N = nomina de diciembre.

    Altas y bajas del anio: numero x pension media (en cuantias del propio anio).
    """
    f = {(period, kind): (float(n), float(m)) for period, kind, sex, c, n, m in flows if sex == "T" and c == "total"}
    stock = {d: (float(n), float(a)) for d, c, n, a, _ in payroll if c == "total"}
    r = {int(year): float(value) for year, value, _ in rates}
    rows = []
    for year in (2023, 2024, 2025):
        count0, pay0 = stock[f"{year - 1}-12-31"]
        count1, pay1 = stock[f"{year}-12-31"]
        entries, entry_mean = f[str(year), "alta"]
        exits, exit_mean = f[str(year), "baja"]
        entry_pay, exit_pay = entries * entry_mean / 1e6, exits * exit_mean / 1e6
        rate = r[year] / 100
        residual = (pay1 - entry_pay) / ((1 + rate) * pay0 - exit_pay) - 1
        extra = (pay1 / count1) / (pay0 / count0) / (1 + rate) - 1
        average, mean = (count0 + count1) / 2, pay1 / count1 * 1e6
        rows.append([year, r[year], format(100 * extra, ".6g"),
                     format(100 * entries / average * (entry_mean / mean - 1), ".6g"),
                     format(100 * exits / average * (1 - exit_mean / mean), ".6g"),
                     format(100 * residual, ".6g"), format(count1 - count0 - entries + exits, ".10g")])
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
    metas = raw_files()
    book = sidecars()["ss_libro_pensiones_202610"]
    rates = revaluation(metas)
    flows, payroll = flows_by_sex(book), monthly_payroll(book)
    tables = {
        "estado_civil_2021.csv": (["sexo", "edad_desde", "edad_hasta", "casados_o_pareja", "estado_conocido"],
                                  marital(metas["eurostat_cens_21m_estado_civil"])),
        "edad_matrimonio.csv": (["anio", "edad_hombres", "edad_mujeres", "diferencia"],
                                marriage_age(metas["eurostat_demo_nind_matrimonio"])),
        "revalorizacion_legal.csv": (["anio", "pct", "boe"], rates),
        "movimientos_sexo.csv": (["periodo", "movimiento", "sexo", "clase", "pensiones", "pension_media_eur_mes"],
                                 flows),
        "nomina_mensual.csv": (["fecha", "clase", "pensiones", "nomina_meur", "origen"], payroll),
        "clase_principal.csv": (["clase_principal", "pensionistas", "hombres", "mujeres"], principal_class(book)),
        "resto_diciembre.csv": (["anio", "revalorizacion_general_pct", "crecimiento_extra_pct", "efecto_altas_pct",
                                 "efecto_bajas_pct", "resto_pct", "variacion_numero_no_explicada"],
                                december_residual(flows, payroll, rates)),
    }
    hashes = {name: write_csv(name, header, rows) for name, (header, rows) in tables.items()}
    manifest = {
        "dataset": "cohortes_v2", "script": "scripts/correccion_normaliza.py", "ficheros_sha256": hashes,
        "originales": {m["fichero"]: m["sha256"] for m in (*metas.values(), book)},
        "otras_entradas": ["data/raw/ingresos_pensiones/boe/BOE-A-2026-2548.xml"]}
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print((OUT / "resto_diciembre.csv").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
