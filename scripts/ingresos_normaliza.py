"""Normaliza los parametros legales y las bases de los ingresos legislados de pensiones.

Los calendarios se EXTRAEN del XML del BOE (no se teclean) y se cruzan con las
ordenes de cotizacion de 2025 y 2026. Escribe en data/processed/ingresos_pensiones_v1/:

  parametros_legales.json       tipos, calendarios y regla del tope, con su norma
  distribucion_salarial_2024.csv asalariados y masa salarial por tramo (AEAT)
  calibracion_2025.json         cifras observadas usadas para estimar las bases
  manifest.json                 huellas y procedencia

Uso (desde la raiz):  python scripts/ingresos_normaliza.py
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nucleo_contable.init_state import load_panel  # noqa: E402

RAW = ROOT / "data" / "raw" / "ingresos_pensiones"
OUT = ROOT / "data" / "processed" / "ingresos_pensiones_v1"
PENSION_BASE = ROOT / "data" / "processed" / "pensiones_v1" / "base_2025.json"
LGSS = "boe/BOE-A-2015-11724_consolidado.xml"


def clean(element) -> str:
    return " ".join("".join(element.itertext()).split())


def number(text: str) -> float:
    return float(text.replace(".", "").replace(",", "."))


def sidecars() -> dict[str, dict]:
    found = {}
    for path in sorted(RAW.glob("*/*.meta.json")):
        meta = json.loads(path.read_text(encoding="utf-8"))
        raw = (ROOT / meta["fichero"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != meta["sha256"]:
            raise ValueError(f"{meta['fichero']}: el original no coincide con su huella")
        found[meta["id"]] = meta
    return found


def consolidated_block(document, ident: str):
    """Ultima version del bloque (la vigente) y la norma que la introdujo."""
    for block in document.iter("bloque"):
        if block.get("id") == ident:
            version = block.findall("version")[-1]
            return version, {"bloque": ident, "titulo": block.get("titulo"), "norma": version.get("id_norma"),
                             "publicacion": version.get("fecha_publicacion"),
                             "vigencia": version.get("fecha_vigencia")}
    raise ValueError(f"falta el bloque {ident}")


def paragraphs(version) -> str:
    return " ".join(clean(p) for p in version.findall("p"))


def norm_text(name: str) -> str:
    root = ET.parse(RAW / "boe" / f"{name}.xml").getroot()
    return " ".join(clean(p) for p in root.find("texto").iter() if p.tag in ("p", "tr"))


def one(pattern: str, text: str, label: str) -> tuple[str, ...]:
    found = re.search(pattern, text)
    if not found:
        raise ValueError(f"no se encuentra: {label}")
    return found.groups()


def mei_schedule(version) -> dict[str, dict[str, float]]:
    text = paragraphs(version)
    pattern = (r"En el año (\d{4}), será de ([\d,]+) puntos? porcentual(?:es)?, de(?:l que| los que) el ([\d,]+) "
               r"corresponderá a la empresa y el ([\d,]+) al trabajador")
    rows = {y: {"total": number(t), "empresa": number(e), "trabajador": number(w)}
            for y, t, e, w in re.findall(pattern, text)}
    if sorted(rows) != [str(y) for y in range(2023, 2030)]:
        raise ValueError(f"escala del MEI incompleta: {sorted(rows)}")
    start, end, rate = one(r"Desde el año (\d{4}) hasta (\d{4}) se mantendrá el mismo porcentaje del (\d+(?:,\d+)?)",
                           text, "MEI desde 2030")
    for year in range(int(start), int(end) + 1):
        rows[str(year)] = {**rows["2029"], "total": number(rate)}
    for year, row in rows.items():
        if abs(row["empresa"] + row["trabajador"] - row["total"]) > 0.011:
            raise ValueError(f"MEI {year}: el reparto no suma el total")
    return rows


def solidarity_schedule(version) -> dict[str, list[float]]:
    table = version.find("table")
    rows = {}
    for row in table.iter("tr"):
        cells = [clean(c) for c in row if c.tag in ("td", "th")]
        if cells and re.fullmatch(r"20\d\d", cells[0]):
            rows[cells[0]] = [number(c) for c in cells[1:4]]
    if sorted(rows) != [str(y) for y in range(2025, 2046)]:
        raise ValueError(f"tabla de solidaridad incompleta: {sorted(rows)}")
    return rows


def legal_parameters(metas: dict) -> dict:
    lgss = ET.parse(RAW / LGSS).getroot()
    mei_block, mei_source = consolidated_block(lgss, "dt-14")
    solidarity_block, solidarity_source = consolidated_block(lgss, "dt-13")
    permanent_block, permanent_source = consolidated_block(lgss, "a1-4")
    cap_block, cap_source = consolidated_block(lgss, "dt-9")
    article19, article19_source = consolidated_block(lgss, "a19")
    article58, article58_source = consolidated_block(lgss, "a58")

    mei = mei_schedule(mei_block)
    solidarity = solidarity_schedule(solidarity_block)
    permanent = [number(v) for v in one(
        r"tipo del ([\d,]+) por ciento a la parte .*?el tipo del ([\d,]+) por ciento a la parte .*?"
        r"y el tipo del ([\d,]+) por ciento", paragraphs(permanent_block), "art. 19 bis")]
    if solidarity["2045"] != permanent:
        raise ValueError("el tipo de 2045 no coincide con el definitivo del art. 19 bis")
    first, last, uplift = one(r"Desde el año (\d{4}) hasta el año (\d{4}).*?cuantía fija anual de ([\d,]+) puntos",
                              paragraphs(cap_block), "subida del tope")
    if "revalorización de las pensiones contributivas de acuerdo con el artículo 58.2" not in paragraphs(article19):
        raise ValueError("el art. 19.3 ya no liga el tope a la revalorizacion")
    if "fuera negativo, el importe de las pensiones no variará" not in paragraphs(article58):
        raise ValueError("el art. 58.3 ya no fija suelo cero")

    order25, order26 = norm_text("BOE-A-2025-3780"), norm_text("BOE-A-2026-7296")
    decree26 = norm_text("BOE-A-2026-2548")
    caps = {
        "2025": number(one(r"desde el 1 de enero de 2025, de ([\d.,]+) euros mensuales", order25, "tope 2025")[0]),
        "2026": number(one(r"desde el 1 de enero de 2026, de ([\d.,]+) euros mensuales", order26, "tope 2026")[0])}
    # Cruces con las ordenes anuales
    for year, text in (("2025", order25), ("2026", order26)):
        rate = number(one(rf"Desde el 1 de enero de {year}, la cotización adicional correspondiente al mecanismo de "
                          r"equidad intergeneracional en el Régimen General.{0,200}?tipo del ([\d,]+) por ciento",
                          text, f"MEI {year} en la orden")[0])
        if rate != mei[year]["total"]:
            raise ValueError(f"MEI {year}: la orden ({rate}) no coincide con la LGSS")
    rates26 = [number(v) for v in one(
        r"a\) El ([\d,]+) por ciento a la parte de la retribución comprendida entre 5\.101,21.*?b\) El ([\d,]+) por "
        r"ciento.*?c\) El ([\d,]+) por ciento", decree26, "solidaridad 2026 en el RDL 3/2026")]
    if rates26 != solidarity["2026"]:
        raise ValueError("solidaridad 2026: el RDL 3/2026 no coincide con la LGSS")
    general = {
        "contingencias_comunes": number(one(r"Para las contingencias comunes, el ([\d,]+) por ciento, del que el "
                                            r"23,60", order26, "contingencias comunes")[0]),
        "desempleo": number(one(r"Contratación indefinida, incluidos.{0,900}?(7,05) por ciento", order26,
                                "desempleo")[0]),
        "fogasa": number(one(r"Fondo de Garantía Salarial: el ([\d,]+) por ciento", order26, "FOGASA")[0]),
        "formacion_profesional": number(one(r"Formación profesional: el ([\d,]+) por ciento", order26, "FP")[0])}

    def url(norm: str) -> str:
        return f"https://www.boe.es/buscar/act.php?id={norm}"

    return {
        "unidades": "tipos en porcentaje; tope en euros al mes",
        "naturaleza": "parametros LEGALES vigentes; no son hipotesis",
        "consultado": metas["boe_lgss_consolidada"]["fecha_descarga_utc"],
        "mei": {"fuente": {**mei_source, "url": url("BOE-A-2015-11724"), "precepto": "LGSS art. 127 bis y DT 43"},
                "ultimo_anio": 2050, "por_anio": dict(sorted(mei.items()))},
        "solidaridad": {
            "fuente": {**solidarity_source, "url": url("BOE-A-2015-11724"), "precepto": "LGSS DT 42"},
            "fuente_definitiva": {**permanent_source, "precepto": "LGSS art. 19 bis"},
            "tramos_sobre_tope": [0.0, 0.10, 0.50], "por_anio": solidarity, "desde_2046": permanent},
        "tope_maximo": {
            "fuente": {**cap_source, "url": url("BOE-A-2015-11724"), "precepto": "LGSS art. 19.3 y DT 38"},
            "fuente_art_19": article19_source, "fuente_art_58": {**article58_source, "precepto": "LGSS art. 58.2-3"},
            "mensual_publicado_eur": caps,
            "norma_2025": "BOE-A-2025-3780 (Orden PJC/178/2025)",
            "norma_2026": "BOE-A-2026-2548 (RDL 3/2026, art. 3.1) y BOE-A-2026-7296 (Orden PJC/297/2026)",
            "puntos_adicionales_anuales": number(uplift), "desde": int(first), "hasta": int(last),
            "suelo_revalorizacion_pct": 0.0},
        "tipos_generales_2026": {
            "fuente": "BOE-A-2026-7296 (Orden PJC/297/2026): contingencias comunes, desempleo de contrato "
                      "indefinido, FOGASA y formacion profesional",
            "pct": general,
            "excluido": "accidentes de trabajo y enfermedades profesionales: tarifa distinta por actividad"},
    }


class Rows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.cell = [], None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.rows.append([])
        elif tag in ("td", "th"):
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None and self.rows:
            self.rows[-1].append(" ".join("".join(self.cell).split()))
            self.cell = None


def salary_distribution(metas: dict) -> tuple[list[list], float, float]:
    raw = (ROOT / metas["aeat_tramos_salario_2024"]["fichero"]).read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    smi = number(one(r"SMI:\s*([\d.]+) euros", re.sub(r"<[^>]+>", " ", text), "SMI")[0])
    parser = Rows()
    parser.feed(text)
    rows, total = [], None
    for cells in parser.rows:
        if len(cells) != 5:
            continue
        label = cells[0]
        if label == "Total" and re.fullmatch(r"[\d.]+", cells[1]):
            total = (number(cells[1]), number(cells[3]))
            continue
        found = re.fullmatch(r"De ([\d,]+) a [\d,]+ SMI", label) or re.fullmatch(r"M[aá]s de ([\d,]+) SMI", label)
        if found:
            rows.append([number(found.group(1)), int(number(cells[1])), int(number(cells[3]))])
    if total is None or len(rows) != 13:
        raise ValueError(f"tabla de la AEAT inesperada: {len(rows)} tramos")
    if abs(sum(r[1] for r in rows) - total[0]) > 1 or abs(sum(r[2] for r in rows) - total[1]) > 20:
        raise ValueError("los tramos de la AEAT no suman el total publicado")
    return rows, smi, total[1]


def calibration(smi: float, salary_total: float) -> dict:
    pensions = json.loads(PENSION_BASE.read_text(encoding="utf-8"))
    panel = load_panel(ROOT)

    def value(name: str, year: int) -> float:
        return panel.observation(name, year).value

    return {
        "mei_recaudacion_2025_meur": pensions["ejecucion_ss"]["cotizaciones_mei_meur"],
        "mei_recaudacion_fuente": "IGSS, ejecucion del presupuesto de la Seguridad Social, diciembre 2025 "
                                  "(derechos reconocidos netos); data/processed/pensiones_v1/base_2025.json",
        "remuneracion_asalariados_meur": {str(y): value("compensation_employees_meur", y) for y in (2024, 2025)},
        "ocupados_miles": {str(y): value("employment_ths", y) for y in (2024, 2025)},
        "remuneracion_publica_2025_meur": value("gov_compensation_meur", 2025),
        "fuente_panel": "data/processed/core_v2 (Eurostat; fuente primaria INE e IGAE)",
        "aeat_smi_2024_eur": smi,
        "aeat_masa_salarial_2024_eur": salary_total,
        "aeat_cobertura": "Territorio de regimen fiscal comun: excluye Pais Vasco y Navarra",
        "recaudacion_solidaridad_2025_prensa_meur": {
            "rango": [418.0, 422.41],
            "uso": "SOLO contraste; no es entrada del modelo ni fuente oficial primaria",
            "urls": [
                "https://www.eleconomista.es/economia/noticias/13896898/04/26/el-gobierno-recauda-422-millones-"
                "por-la-cotizacion-extra-de-los-sueldos-mas-altos-que-se-destina-a-pagar-las-pensiones.html",
                "https://www.vozpopuli.com/economia/macroeconomia/la-seguridad-social-recauda-un-73-mas-por-las-"
                "cotizaciones-de-los-salarios-mas-altos.html"]},
    }


def write(name: str, text: str) -> str:
    (OUT / name).write_text(text, encoding="utf-8", newline="\n")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    metas = sidecars()
    legal = legal_parameters(metas)
    rows, smi, total = salary_distribution(metas)
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["desde_smi", "asalariados", "masa_salarial_eur"])
    writer.writerows(rows)
    hashes = {
        "parametros_legales.json": write("parametros_legales.json",
                                         json.dumps(legal, ensure_ascii=False, indent=2) + "\n"),
        "distribucion_salarial_2024.csv": write("distribucion_salarial_2024.csv", buffer.getvalue()),
        "calibracion_2025.json": write("calibracion_2025.json",
                                       json.dumps(calibration(smi, total), ensure_ascii=False, indent=2) + "\n")}
    manifest = {
        "dataset": "ingresos_pensiones_v1", "script": "scripts/ingresos_normaliza.py", "ficheros_sha256": hashes,
        "originales": {m["fichero"]: m["sha256"] for m in metas.values()}}
    write("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(legal["mei"]["por_anio"]["2030"]), legal["solidaridad"]["desde_2046"],
          legal["tope_maximo"]["mensual_publicado_eur"], legal["tipos_generales_2026"]["pct"], len(rows), smi)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
