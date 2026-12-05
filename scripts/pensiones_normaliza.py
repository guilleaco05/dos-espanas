"""Normaliza el bloque de pensiones en data/processed/pensiones_v1/.

Lee solo originales de data/raw/pensiones/ (verificando su SHA-256) y detiene la
ejecucion si un control cruzado entre fuentes no se cumple. No rellena huecos.

Uso (desde la raiz):  python scripts/pensiones_normaliza.py
Biblioteca estandar y, para el unico PDF leido, la utilidad externa `pdftotext`.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import shutil
import subprocess
import zipfile
from xml.etree import ElementTree

from demografia_normaliza import cube_rows
from exterior_descarga import ROOT

RAW = ROOT / "data" / "raw" / "pensiones"
OUT = ROOT / "data" / "processed" / "pensiones_v1"
_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
       "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
CLASSES = ("jubilacion", "incapacidad", "viudedad", "orfandad", "familiares")


# --- lectura de originales ---------------------------------------------------------
def sidecars() -> dict[str, dict]:
    found = {}
    for path in sorted(RAW.glob("*/*.meta.json")):
        meta = json.loads(path.read_text(encoding="utf-8"))
        if hashlib.sha256((ROOT / meta["fichero"]).read_bytes()).hexdigest() != meta["sha256"]:
            raise ValueError(f"{meta['fichero']}: no coincide con su SHA-256")
        found[meta["id"]] = meta
    return found


def sheet(meta: dict, name: str) -> dict[int, dict[str, str]]:
    """Filas {numero: {columna: texto}} de una hoja .xlsx."""
    with zipfile.ZipFile(ROOT / meta["fichero"]) as book:
        shared = []
        if "xl/sharedStrings.xml" in book.namelist():
            for item in ElementTree.fromstring(book.read("xl/sharedStrings.xml")).findall("m:si", _NS):
                shared.append("".join(t.text or "" for t in item.iter(f"{{{_NS['m']}}}t")))
        targets = {r.get("Id"): r.get("Target")
                   for r in ElementTree.fromstring(book.read("xl/_rels/workbook.xml.rels"))}
        sheets = {s.get("name").strip(): targets[s.get(f"{{{_NS['r']}}}id")]
                  for s in ElementTree.fromstring(book.read("xl/workbook.xml")).find("m:sheets", _NS)}
        target = sheets[name].lstrip("/")
        content = book.read(target if target.startswith("xl/") else f"xl/{target}")
    rows = {}
    for row in ElementTree.fromstring(content).iter(f"{{{_NS['m']}}}row"):
        cells = {}
        for cell in row.findall("m:c", _NS):
            value, kind = cell.find("m:v", _NS), cell.get("t")
            if kind == "inlineStr":
                text = "".join(t.text or "" for t in cell.iter(f"{{{_NS['m']}}}t"))
            elif value is None:
                continue
            else:
                text = shared[int(value.text)] if kind == "s" else value.text
            cells[re.match(r"[A-Z]+", cell.get("r")).group()] = text.strip()
        if cells:
            rows[int(row.get("r"))] = cells
    return rows


def find(rows: dict, label: str, column: str = "A") -> dict[str, str]:
    for _, cells in sorted(rows.items()):
        if cells.get(column, "") == label:
            return cells
    raise ValueError(f"no se encuentra la fila {label!r}")


def number(text: str) -> float:
    return 0.0 if text in ("-", "") else float(text)


def close(label: str, a: float, b: float, tolerance: float) -> None:
    if abs(a - b) > tolerance:
        raise ValueError(f"control {label}: {a} frente a {b}")


# --- Seguridad Social --------------------------------------------------------------
def by_regime(meta: dict) -> dict[str, tuple[float, float]]:
    """Total del sistema por clase: (numero, nomina mensual en euros)."""
    rows = sheet(meta, "Régimen_clase")
    first = [c for _, c in sorted(rows.items()) if c.get("A") == "Total sistema"]
    upper, lower = first[0], first[1]
    cells = {"total": ("B", "C", upper), "incapacidad": ("E", "F", upper), "jubilacion": ("H", "I", upper),
             "viudedad": ("B", "C", lower), "orfandad": ("E", "F", lower), "familiares": ("H", "I", lower)}
    result = {k: (float(row[n]), float(row[m])) for k, (n, m, row) in cells.items()}
    close(f"clases suman total ({meta['id']})", sum(result[c][0] for c in CLASSES), result["total"][0], 0.5)
    return result


def age_profile(meta: dict) -> list[list]:
    """Pensiones por clase, sexo y grupo de edad."""
    rows = [c for _, c in sorted(sheet(meta, "Edades_Total sistema").items())]
    starts = [k for k, c in enumerate(rows) if c.get("A") == "Total"]
    if len(starts) != 2:
        raise ValueError("la hoja de edades ha cambiado de formato")
    #: (bloque, clase) -> columnas (numero, pension media) para hombres y mujeres
    columns = {(0, "incapacidad"): (("J", "K"), ("L", "M")), (0, "jubilacion"): (("P", "Q"), ("R", "S")),
               (1, "viudedad"): (("D", "E"), ("F", "G")), (1, "orfandad"): (("J", "K"), ("L", "M")),
               (1, "familiares"): (("P", "Q"), ("R", "S"))}
    totals = {(0, "incapacidad"): "H", (0, "jubilacion"): "N", (1, "viudedad"): "B", (1, "orfandad"): "H",
              (1, "familiares"): "N"}
    result = []
    for (block, kind), sexes in columns.items():
        body = []
        for cells in rows[starts[block] + 1:]:
            if cells.get("A", "").startswith("Edad media"):
                break
            body.append(cells)
        added = 0.0
        for cells in body:
            label = cells["A"]
            group = "no_consta" if label == "No consta" else (
                "Y_GE85" if label.startswith("85") else "Y" + label.replace(" ", ""))
            for sex, (count, mean) in zip(("M", "F"), sexes):
                n = number(cells.get(count, "-"))
                added += n
                result.append([kind, sex, group, format(n, ".10g"),
                               "" if cells.get(mean, "-") == "-" else format(float(cells[mean]), ".10g")])
        # "Ambos sexos" incluye algun caso sin sexo informado.
        close(f"edades suman el total de {kind}", added, float(rows[starts[block]][totals[block, kind]]), 200)
    return result


def spanish(text: str) -> float:
    return float(text.replace(".", "").replace(",", "."))


def execution_report(meta: dict) -> dict:
    """Ejecucion presupuestaria 2025 del Sistema de la Seguridad Social (millones de euros)."""
    tool = shutil.which("pdftotext")
    if not tool:
        raise RuntimeError("se necesita pdftotext para leer el informe de ejecucion")
    text = subprocess.run([tool, "-raw", "-enc", "UTF-8", str(ROOT / meta["fichero"]), "-"],
                          capture_output=True, check=True).stdout.decode("utf-8").replace(chr(13), "")
    pages = text.split("\f")

    def column(page_has: str, label: str, index: int) -> float:
        for page in pages:
            if page_has in page:
                for line in page.splitlines():
                    if line.startswith(label):
                        figures = re.findall(r"-?[\d.]*\d,\d\d", line[len(label):])
                        return spanish(figures[index])
        raise ValueError(f"PDF: no se encuentra {label!r}")

    # Ingresos: prevision, derechos reconocidos, recaudacion. Gastos: ..., obligaciones en la 4a columna.
    revenue = column("TOTAL COTIZACIONES SOCIALES", "TOTAL COTIZACIONES SOCIALES", 1)
    mei = column("TOTAL COTIZACIONES SOCIALES", "MECANISMO DE EQUIDAD INTERGENERACIONAL", 1)
    pensions = column("SUBSIDIOS Y OTRAS PRESTACIONES\nAYUDAS", "SUMA DE PENSIONES", 3)
    parts = {name: column("SUBSIDIOS Y OTRAS PRESTACIONES\nAYUDAS", label, 3) for name, label in (
        ("incapacidad", "INCAPACIDAD PERMANENTE"), ("jubilacion", "JUBILACIÓN"), ("viudedad", "VIUDEDAD"),
        ("orfandad", "ORFANDAD"), ("familiares", "A FAVOR DE FAMILIARES"))}
    close("las clases suman las pensiones contributivas", sum(parts.values()), pensions, 2.0)
    # En el nivel no contributivo, la fila "COMPL. A MINIMOS PENSIONES CONTRIBUTIVAS" aparece con la
    # etiqueta desplazada en el texto extraido: se identifica por posicion y se comprueba la suma.
    page = next(p for p in pages if "SUMA DE PENSIONES NO CONTR." in p)
    figures = [[spanish(v) for v in re.findall(r"-?[\d.]*\d,\d\d", line)] for line in page.splitlines()]
    table = [f for f in figures if len(f) >= 9][:6]
    invalidity, retirement, orphan, top_up, dana, total = (row[3] for row in table)
    close("nivel no contributivo: filas y suma", invalidity + retirement + orphan + top_up + dana, total, 0.05)
    return {"cotizaciones_sistema_meur": revenue, "cotizaciones_mei_meur": mei,
            "pensiones_contributivas_meur": pensions, "complementos_a_minimos_meur": top_up,
            "pensiones_contributivas_por_clase_meur": parts,
            "pnc_en_presupuesto_ss_meur": invalidity + retirement}


def clases_pasivas(metas: dict) -> tuple[list[list], float, float]:
    monthly = []
    for month in range(1, 13):
        rows = sheet(metas[f"ss_clases_pasivas_importes_2025_{month:02d}"], "Importes")
        if not any(c.get("A", "").endswith("2025") for c in rows.values()):
            raise ValueError(f"clases pasivas {month}: el fichero no es de 2025")
        monthly.append([2025, month, format(float(find(rows, "TOTALES")["B"]) / 1e6, ".10g")])
    count = float(find(sheet(metas["ss_clases_pasivas_numero_202512"], "número de pensiones"), "TOTALES")["B"])
    return monthly, sum(float(r[2]) for r in monthly), count


def composition_samples(metas: dict) -> list[list]:
    """Variacion de la pension media DENTRO del anio (sin revalorizacion), anualizada."""
    result = []
    for year in (2024, 2025):
        a, b = (by_regime(metas[f"ss_pensiones_regimen_{year}{m}"])["total"] for m in ("01", "12"))
        start, end = a[1] / a[0], b[1] / b[0]
        result.append([year, 1, 12, format(start, ".10g"), format(end, ".10g"),
                       format(100.0 * ((end / start) ** (12.0 / 11.0) - 1.0), ".10g")])
    rows = sheet(metas["ss_libro_pensiones_202610"], "S_Total")
    ordered = [c for _, c in sorted(rows.items())]
    first = next(k for k, c in enumerate(ordered) if c.get("A") == "2026" and c.get("B") == "1 enero")
    months = [c for c in ordered[first:first + 12] if c.get("E")]
    start, end = float(months[0]["E"]), float(months[-1]["E"])
    elapsed = len(months) - 1
    result.append([2026, 1, len(months), format(start, ".10g"), format(end, ".10g"),
                   format(100.0 * ((end / start) ** (12.0 / elapsed) - 1.0), ".10g")])
    return result


def pensioners(meta: dict) -> list[list]:
    rows = sheet(meta, "Pnes y ptas")
    return [[int(c["A"]), format(float(c["C"]), ".10g"), format(float(c["D"]), ".10g")]
            for _, c in sorted(rows.items()) if re.fullmatch(r"20\d\d", c.get("A", "")) and c.get("B") == "Diciembre"]


def retirement_age(meta: dict) -> list[list]:
    rows = sheet(meta, "EVO_acumula_altas_jub_edad")
    mean = find(rows, "Edad media")
    return [[year, format(float(mean[col]), ".10g")]
            for year, col in ((2022, "B"), (2023, "D"), (2024, "F"), (2025, "H"))]


def imserso(meta: dict) -> dict:
    rows = sheet(meta, "NÓMINA ACUM. 2026 A1")
    cells = find(rows, "AÑO 2025", "B")
    total, count = float(cells["F"]), float(cells["J"])
    close("PNC: jubilacion + incapacidad", float(cells["D"]) + float(cells["E"]), total, 1.0)
    return {"importe_meur": total / 1e6, "numero": count,
            "jubilacion": {"importe_meur": float(cells["D"]) / 1e6, "numero": float(cells["H"])},
            "incapacidad": {"importe_meur": float(cells["E"]) / 1e6, "numero": float(cells["I"])}}


# --- referencias oficiales ---------------------------------------------------------
AGEING_ROWS = {
    "ESa": {"Average labour market exit age (1)": "edad_media_salida_mercado_laboral",
            "Population (million)": "poblacion_millones"},
    "ESb": {"Public pensions, gross": "gasto_publico_pensiones_pct_pib",
            "Public pensions, contributions": "cotizaciones_pensiones_pct_pib",
            "Balance of the pension system (contributions - gross expenditure)": "saldo_sistema_pct_pib",
            "Pensioners (public, 1000 persons)": "pensionistas_miles",
            "Benefit ratio (total public pensions, gross)": "ratio_prestacion_pct"},
}


def ageing_report(meta: dict) -> list[list]:
    result = []
    for name, wanted in AGEING_ROWS.items():
        rows = sheet(meta, name)
        header = next(c for _, c in sorted(rows.items()) if c.get("D") == "2022")
        years = {column: int(float(v)) for column, v in header.items() if re.fullmatch(r"20\d\d(\.0)?", v)}
        for label, key in wanted.items():
            cells = next((c for _, c in sorted(rows.items()) if c.get("B", "").startswith(label[:60])), None)
            if cells is None:
                raise ValueError(f"Ageing Report: falta {label!r}")
            result += [[key, year, format(float(cells[column]), ".10g")]
                       for column, year in sorted(years.items(), key=lambda kv: kv[1]) if year <= 2050]
    return result


#: Transcripcion de AIReF, Opinion 2/25 (31-03-2025): texto y etiquetas de los graficos 45 y 47.
#: Solo se recogen los anios etiquetados; no se interpola.
AIREF = [["gasto_pensiones_pct_pib", 2023, 12.9], ["gasto_pensiones_pct_pib", 2029, 13.3],
         ["gasto_pensiones_pct_pib", 2041, 15.3], ["gasto_pensiones_pct_pib", 2050, 16.1]]


# --- salida ------------------------------------------------------------------------
def write_csv(name: str, header: list[str], rows: list[list]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    data = buffer.getvalue().encode("utf-8")
    (OUT / name).write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def write_json(name: str, content) -> str:
    data = (json.dumps(content, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    (OUT / name).write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    metas = sidecars()

    december = by_regime(metas["ss_pensiones_regimen_202512"])
    execution = execution_report(metas["igss_ejecucion_diciembre_2025"])
    monthly, passive_total, passive_count = clases_pasivas(metas)
    non_contributive = imserso(metas["imserso_evolucion_pnc"])
    history = pensioners(metas["ss_libro_pensiones_202610"])
    last = next(r for r in history if r[0] == 2025)
    close("pensiones de diciembre 2025 en dos fuentes", float(last[2]), december["total"][0], 0.5)

    contributive = execution["pensiones_contributivas_meur"] + execution["complementos_a_minimos_meur"]
    # La nomina ordinaria de diciembre x 14 pagas debe quedar cerca de la ejecucion anual.
    ratio = contributive / (14.0 * december["total"][1] / 1e6)
    if not 0.96 <= ratio <= 1.02:
        raise ValueError(f"ejecucion 2025 incoherente con la nomina de diciembre: razon {ratio:.3f}")

    base = {
        "anio": 2025,
        "gasto_meur": {"contributivas_ss": contributive, "clases_pasivas": passive_total,
                       "no_contributivas": non_contributive["importe_meur"]},
        "numero_pensiones": {"contributivas_ss": december["total"][0], "clases_pasivas": passive_count,
                             "no_contributivas": non_contributive["numero"]},
        "numero_contributivas_por_clase_dic_2025": {c: december[c][0] for c in CLASSES},
        "nomina_mensual_dic_2025_por_clase_meur": {c: december[c][1] / 1e6 for c in CLASSES},
        "pensionistas_contributivos_dic_2025": float(last[1]),
        "pensiones_por_pensionista_dic_2025": float(last[2]) / float(last[1]),
        "ejecucion_ss": execution,
        "no_contributivas": non_contributive,
        "control_ejecucion_sobre_nomina_diciembre_x14": ratio,
        "definiciones": {
            "contributivas_ss": "Obligaciones reconocidas 2025 en pensiones del nivel contributivo MAS complementos "
                                "a minimos de pensiones contributivas. Numero: pensiones en vigor a 1-12-2025.",
            "clases_pasivas": "Suma de las 12 nominas mensuales de 2025 (incluye pagas extra). Numero: diciembre.",
            "no_contributivas": "IMSERSO, nominas 2025 de todo el Estado. Numero: media del anio segun la fuente.",
            "cotizaciones_sistema": "Derechos reconocidos por cotizaciones del Sistema de la Seguridad Social; "
                                    "financian tambien otras prestaciones. No es el D61 de Contabilidad Nacional.",
        },
    }

    european = ageing_report(metas["ec_ageing_report_2024_fichas"])
    national = {}
    for dims, value, flag in cube_rows(metas["eurostat_gov_10a_main_sectores"]):
        national[int(dims["time"]), dims["sector"], dims["na_item"]] = (value, flag)
    esspros = [[int(d["time"]), d["spdepb"], v, f] for d, v, f in cube_rows(metas["eurostat_spr_exp_pens"])]
    employment: dict[int, dict] = {}
    for dims, value, flag in cube_rows(metas["eurostat_nama_10_pe"]):
        employment.setdefault(int(dims["time"]), {})[dims["na_item"]] = value

    hashes = {
        "base_2025.json": write_json("base_2025.json", base),
        "age_profile_2026_10.csv": write_csv(
            "age_profile_2026_10.csv", ["clase", "sexo", "grupo", "pensiones", "pension_media_eur_mes"],
            age_profile(metas["ss_pensiones_edad_202610"])),
        "clases_pasivas_monthly.csv": write_csv(
            "clases_pasivas_monthly.csv", ["anio", "mes", "nomina_meur"], monthly),
        "composition_samples.csv": write_csv(
            "composition_samples.csv", ["anio", "mes_inicial", "mes_final", "media_inicial_eur_mes",
                                        "media_final_eur_mes", "efecto_composicion_anualizado_pct"],
            composition_samples(metas)),
        "pensioners_history.csv": write_csv(
            "pensioners_history.csv", ["anio_diciembre", "pensionistas", "pensiones"], history),
        "retirement_age.csv": write_csv(
            "retirement_age.csv", ["anio", "edad_media_altas_jubilacion"],
            retirement_age(metas["ss_libro_pensiones_202610"])),
        "ageing_report_2024_es.csv": write_csv(
            "ageing_report_2024_es.csv", ["indicador", "anio", "valor"], european),
        "airef_2025.csv": write_csv("airef_2025.csv", ["indicador", "anio", "valor"], AIREF),
        "government_sectors.csv": write_csv(
            "government_sectors.csv", ["anio", "sector", "na_item", "meur", "marca"],
            [[y, s, i, v, f] for (y, s, i), (v, f) in sorted(national.items())]),
        "esspros_pensions.csv": write_csv(
            "esspros_pensions.csv", ["anio", "tipo", "meur", "marca"], sorted(esspros)),
        "employment_concepts.csv": write_csv(
            "employment_concepts.csv", ["anio", "ocupados_nacional_miles", "ocupados_interior_miles",
                                        "poblacion_nacional_miles"],
            [[y, employment[y].get("EMP_NC", ""), employment[y].get("EMP_DC", ""),
              employment[y].get("POP_NC", "")] for y in sorted(employment)]),
    }

    def source(key: str) -> dict:
        m = metas[key]
        return {"organismo": m["organismo"], "url": m["url_peticion"], "fichero": m["fichero"],
                "sha256": m["sha256"], "fecha_descarga_utc": m["fecha_descarga_utc"],
                "fecha_ultima_modificacion_http": m["http_last_modified"],
                "actualizado_fuente": m.get("actualizado_fuente")}

    write_json("manifest.json", {
        "id": "pensiones_v1", "script": "scripts/pensiones_normaliza.py", "ficheros_sha256": hashes,
        "series": {
            "base_2025.json": {"naturaleza": "observado (ejecucion y nominas 2025)", "unidad": "M EUR y pensiones",
                               "fuentes": [source(k) for k in (
                                   "igss_ejecucion_diciembre_2025", "ss_pensiones_regimen_202512",
                                   "ss_clases_pasivas_numero_202512", "imserso_evolucion_pnc",
                                   "ss_libro_pensiones_202610")]
                               + [source(f"ss_clases_pasivas_importes_2025_{m:02d}") for m in range(1, 13)]},
            "age_profile_2026_10.csv": {"naturaleza": "observado a 1-10-2026; el motor usa solo su forma",
                                        "unidad": "pensiones; EUR/mes",
                                        "fuentes": [source("ss_pensiones_edad_202610")]},
            "composition_samples.csv": {"naturaleza": "estimacion descriptiva propia a partir de observados",
                                        "unidad": "% anual",
                                        "fuentes": [source(f"ss_pensiones_regimen_{m}") for m in (
                                            "202401", "202412", "202501", "202512")]
                                        + [source("ss_libro_pensiones_202610")]},
            "ageing_report_2024_es.csv": {"naturaleza": "proyeccion oficial (Ageing Report 2024, base 2022)",
                                          "fuentes": [source("ec_ageing_report_2024_fichas")]},
            "airef_2025.csv": {"naturaleza": "proyeccion oficial; transcripcion manual del PDF (graficos 45)",
                               "fecha_publicacion": "2025-03-31",
                               "fuentes": [source("airef_opinion_sostenibilidad_2025")]},
            "government_sectors.csv": {"naturaleza": "observado", "unidad": "M EUR",
                                       "fuentes": [source("eurostat_gov_10a_main_sectores")]},
            "esspros_pensions.csv": {"naturaleza": "observado; contraste", "unidad": "M EUR",
                                     "fuentes": [source("eurostat_spr_exp_pens")]},
            "employment_concepts.csv": {"naturaleza": "observado", "unidad": "miles de personas",
                                        "fuentes": [source("eurostat_nama_10_pe")]},
        },
    })
    print(json.dumps({k: base[k] for k in ("gasto_meur", "numero_pensiones",
                                           "pensiones_por_pensionista_dic_2025",
                                           "control_ejecucion_sobre_nomina_diciembre_x14")}, indent=1))
    print(f"total pensiones {sum(base['gasto_meur'].values()):,.0f} M EUR; "
          f"cotizaciones del sistema {execution['cotizaciones_sistema_meur']:,.0f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
