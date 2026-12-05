"""Normaliza el bloque de sector exterior y genera su diagnostico de calidad.

Lee solo data/raw/exterior/ (y, para un control cruzado, core_v2). Escribe solo
data/processed/exterior_v1/. No usa la red.

  - Cada valor se copia como texto desde el original: sin redondeo, cambio de
    base, empalme ni relleno de huecos.
  - Las cifras derivadas existen unicamente en diagnostico.json, como controles
    de calidad. No son series del modelo ni calibran nada.

Uso (desde la raiz):  python scripts/exterior_normaliza.py
Solo biblioteca estandar.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import re
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "exterior"
OUT = ROOT / "data" / "processed" / "exterior_v1"
CORE = ROOT / "data" / "processed" / "core_v2" / "core_annual_wide.csv"
YEARS = tuple(range(2000, 2026))

COLUMNS = [
    "series_id", "bloque", "organismo", "codigo_oficial", "periodo", "valor", "unidad", "base",
    "socios", "deflactor", "estado", "marca_origen", "naturaleza", "fecha_publicacion",
    "verificacion_fecha", "fecha_descarga_utc", "url", "fichero_original", "sha256_original",
]

# Fecha de difusion: solo se rellena cuando se ha comprobado; el texto dice como.
RELEASES = {
    "oecd_eo119_demanda_exterior": (
        "2026-06-03",
        "indirecta: resultado de busqueda web que cita la convocatoria oficial de la OCDE; "
        "esa pagina no se ha leido ni archivado",
    ),
    "eurostat_ert_eff_ic_a": (
        None,  # se toma del campo 'updated' de la propia respuesta
        "directa: campo 'updated' de la respuesta (ultima actualizacion de los datos, no la "
        "primera publicacion de cada observacion)",
    ),
    "ecb_exr_hci_es": (
        None,
        "no verificada: la API no la declara; la cabecera Last-Modified cambia segun la "
        "consulta y no se usa como fecha de publicacion",
    ),
}

GROUPS_ECB = {
    "E01": "grupo reducido: 12 socios (HCI-12)",
    "E02": "grupo ampliado: 17 socios (HCI-17)",
    "E03": "grupo amplio: 40 socios (HCI-40)",
    "H00": "paises de la zona del euro",
    "H01": "zona del euro + 12 socios",
    "H02": "zona del euro + 17 socios",
    "H03": "zona del euro + 40 socios",
    "H37": "IC-37 (grupo de la Comision Europea)",
    "H42": "IC-42 (grupo de la Comision Europea)",
}
DEFLATORS_ECB = {
    "NN00": "ninguno (nominal)",
    "NRC0": "precios de consumo",
    "NRD0": "deflactor del PIB",
    "NRP0": "precios de produccion",
    "NRU1": "coste laboral unitario, economia total",
}
OECD_MEASURES = {
    "XMKT": ("demanda_exterior", "indicador construido por la OCDE"),
    "XPERF": ("demanda_exterior", "indicador construido por la OCDE"),
    "XGSVD": ("control", "contabilidad nacional convertida a USD a precios de referencia por la OCDE"),
}


class ExternalDataError(ValueError):
    pass


def load_originals() -> dict[str, tuple[dict[str, Any], bytes]]:
    """Originales por id, comprobando SHA-256 frente a manifiesto y sidecar."""
    manifest = json.loads((RAW / "manifest.json").read_text(encoding="utf-8"))
    loaded = {}
    for item in manifest["descargas"]:
        data = (ROOT / item["fichero"]).read_bytes()
        sidecar = json.loads((ROOT / f"{item['fichero']}.meta.json").read_text(encoding="utf-8"))
        if {item["sha256"], sidecar["sha256"]} != {hashlib.sha256(data).hexdigest()}:
            raise ExternalDataError(f"original alterado: {item['fichero']}")
        loaded[item["id"]] = (item, data)
    return loaded


def last_historical(workbook: bytes) -> dict[str, int]:
    """Ultimo ano historico de las series de Espana segun el fichero de la OCDE."""
    space = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(io.BytesIO(workbook)) as archive:
        shared = [
            "".join(t.text or "" for t in item.iter(f"{space}t"))
            for item in ET.fromstring(archive.read("xl/sharedStrings.xml")).findall(f"{space}si")
        ]
        sheet = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    result = {}
    for row in sheet.iter(f"{space}row"):
        cells = {}
        for cell in row.findall(f"{space}c"):
            value = cell.find(f"{space}v")
            text = "" if value is None else value.text
            if cell.get("t") == "s":
                text = shared[int(text)]
            cells[re.match(r"[A-Z]+", cell.get("r")).group(0)] = text
        if cells.get("A") == "ESP" and cells.get("E") in OECD_MEASURES:
            result[cells["E"]] = int(cells["H"])
    return result


def _row(meta: dict[str, Any], release: tuple[str | None, str], **fields: Any) -> dict[str, str]:
    row = {
        "fecha_publicacion": release[0] or "",
        "verificacion_fecha": release[1],
        "fecha_descarga_utc": meta["fecha_descarga_utc"],
        "url": meta["url_peticion"],
        "fichero_original": meta["fichero"],
        "sha256_original": meta["sha256"],
        **fields,
    }
    return {column: str(row[column]) for column in COLUMNS}


def oecd_rows(originals: dict[str, tuple[dict[str, Any], bytes]]) -> list[dict[str, str]]:
    meta, data = originals["oecd_eo119_demanda_exterior"]
    historical = last_historical(originals["oecd_eo119_ultimo_historico"][1])
    rows = []
    for source in csv.DictReader(io.StringIO(data.decode("utf-8-sig"))):
        code, year = source["MEASURE"], int(source["TIME_PERIOD"])
        if code not in historical:
            raise ExternalDataError(f"{code}: sin ultimo dato historico declarado")
        if year > historical[code]:
            raise ExternalDataError(f"{code} {year}: es proyeccion, no dato historico")
        if source["OBS_VALUE"] == "":
            continue
        block, nature = OECD_MEASURES[code]
        unit = {"XPERF": "factor XGSVD/XMKT", "XMKT": "USD, volumen", "XGSVD": "USD, volumen"}[code]
        rows.append(_row(
            meta, RELEASES[meta["id"]], series_id=f"oecd.{code}", bloque=block, organismo="OCDE",
            codigo_oficial=f"EO119 ESP.{code}.A", periodo=year, valor=source["OBS_VALUE"],
            unidad=unit, base=f"ano de referencia {source['BASE_PER']}" if source["BASE_PER"] else "",
            socios="socios con datos en la OCDE, ponderados por la cuota de Espana en cada uno"
            if code == "XMKT" else "",
            deflactor="", estado="historico segun la OCDE (ultimo dato anual declarado: "
            f"{historical[code]}); revisable",
            marca_origen=source["OBS_STATUS"], naturaleza=nature,
        ))
    return rows


def ecb_rows(originals: dict[str, tuple[dict[str, Any], bytes]]) -> list[dict[str, str]]:
    meta, data = originals["ecb_exr_hci_es"]
    status = {"A": "normal", "P": "provisional"}
    rows = []
    for source in csv.DictReader(io.StringIO(data.decode("utf-8-sig"))):
        group, kind = source["CURRENCY"], source["EXR_TYPE"]
        if source["EXR_SUFFIX"] != "A":  # .T son variaciones trianuales derivadas
            continue
        if source["OBS_VALUE"] == "":
            continue
        if source["OBS_STATUS"] not in status:
            raise ExternalDataError(f"{source['KEY']}: marca no prevista {source['OBS_STATUS']!r}")
        rows.append(_row(
            meta, RELEASES[meta["id"]], series_id=f"ecb.{source['KEY']}", bloque="competitividad",
            organismo="BCE", codigo_oficial=source["KEY"], periodo=int(source["TIME_PERIOD"]),
            valor=source["OBS_VALUE"], unidad="indice", base=source["UNIT_INDEX_BASE"],
            socios=GROUPS_ECB[group], deflactor=DEFLATORS_ECB[kind],
            estado=status[source["OBS_STATUS"]], marca_origen=source["OBS_STATUS"],
            naturaleza="indicador construido por el BCE",
        ))
    return rows


def estat_rows(originals: dict[str, tuple[dict[str, Any], bytes]]) -> list[dict[str, str]]:
    meta, data = originals["eurostat_ert_eff_ic_a"]
    cube = json.loads(data.decode("utf-8"), parse_float=str, parse_int=str)
    ids, sizes = cube["id"], [int(n) for n in cube["size"]]
    codes = {
        dim: {int(i): c for c, i in cube["dimension"][dim]["category"]["index"].items()}
        for dim in ids
    }
    labels = cube["dimension"]["exch_rt"]["category"]["label"]
    release = (cube["updated"], RELEASES[meta["id"]][1])
    flags = cube.get("status", {})
    rows = []
    for key, value in cube["value"].items():
        if value is None:
            continue
        rest, position = int(key), {}
        for dim, size in zip(reversed(ids), reversed(sizes)):
            rest, index = divmod(rest, size)
            position[dim] = codes[dim][index]
        code, unit = position["exch_rt"], position["unit"]
        deflator = ("precios de consumo" if code.endswith("_CPI") else
                    "coste laboral unitario, economia total" if code.endswith("_ULCT") else
                    "ninguno (nominal)")
        flag = flags.get(key, "")
        rows.append(_row(
            meta, release, series_id=f"estat.ert_eff_ic_a.{code}.{unit}", bloque="competitividad",
            organismo="Eurostat (fuente: Comision Europea, DG ECFIN)",
            codigo_oficial=f"ert_eff_ic_a {code} {unit}", periodo=int(position["time"]),
            valor=value, unidad="indice",
            base={"I15": "2015=100", "I20": "2020=100"}[unit], socios=labels[code],
            deflactor=deflator, estado="sin marca" if not flag else f"marca {flag}",
            marca_origen=flag, naturaleza="indicador construido por la Comision Europea",
        ))
    return rows


def build_rows() -> list[dict[str, str]]:
    originals = load_originals()
    rows = oecd_rows(originals) + ecb_rows(originals) + estat_rows(originals)
    seen = set()
    for row in rows:
        key = (row["series_id"], row["periodo"])
        if key in seen:
            raise ExternalDataError(f"observacion duplicada: {key}")
        seen.add(key)
        number = float(row["valor"])
        if not math.isfinite(number) or number <= 0:
            raise ExternalDataError(f"valor no valido en {key}: {row['valor']}")
        if int(row["periodo"]) not in YEARS:
            raise ExternalDataError(f"periodo fuera de 2000-2025: {key}")
    return sorted(rows, key=lambda r: (r["series_id"], int(r["periodo"])))


def series_values(rows: list[dict[str, str]]) -> dict[str, dict[int, float]]:
    result: dict[str, dict[int, float]] = {}
    for row in rows:
        result.setdefault(row["series_id"], {})[int(row["periodo"])] = float(row["valor"])
    return result


def growth(values: dict[int, float]) -> dict[int, float]:
    return {y: 100.0 * (values[y] / values[y - 1] - 1.0) for y in sorted(values) if y - 1 in values}


def compare(first: dict[int, float], second: dict[int, float]) -> dict[str, Any]:
    """Compara variaciones anuales (%), que no dependen de la base del indice."""
    a, b = growth(first), growth(second)
    years = sorted(set(a) & set(b))
    gaps = {y: a[y] - b[y] for y in years}
    worst = max(years, key=lambda y: abs(gaps[y]))
    mean_a, mean_b = sum(a[y] for y in years) / len(years), sum(b[y] for y in years) / len(years)
    cov = sum((a[y] - mean_a) * (b[y] - mean_b) for y in years)
    var = math.sqrt(sum((a[y] - mean_a) ** 2 for y in years) * sum((b[y] - mean_b) ** 2 for y in years))
    start, end = years[0] - 1, years[-1]
    return {
        "variaciones_comparadas": len(years),
        "diferencia_media_absoluta_pp": round(sum(abs(g) for g in gaps.values()) / len(years), 3),
        "diferencia_maxima_pp": round(gaps[worst], 3),
        "ano_diferencia_maxima": worst,
        "correlacion": round(cov / var, 4),
        "anos_con_signo_distinto": [y for y in years if a[y] * b[y] < 0],
        "periodo_acumulado": [start, end],
        "variacion_acumulada_primera_pct": round(100 * (first[end] / first[start] - 1), 2),
        "variacion_acumulada_segunda_pct": round(100 * (second[end] / second[start] - 1), 2),
    }


COMPARISONS = {
    "mismo_concepto_nominal_IC37": ("ecb.EXR.A.H37.ESP.NN00.A", "estat.ert_eff_ic_a.NEER_IC37.I15"),
    "mismo_concepto_nominal_IC42": ("ecb.EXR.A.H42.ESP.NN00.A", "estat.ert_eff_ic_a.NEER_IC42.I15"),
    "mismo_concepto_consumo_IC37": ("ecb.EXR.A.H37.ESP.NRC0.A", "estat.ert_eff_ic_a.REER_IC37_CPI.I15"),
    "mismo_concepto_consumo_IC42": ("ecb.EXR.A.H42.ESP.NRC0.A", "estat.ert_eff_ic_a.REER_IC42_CPI.I15"),
    "metodologia_distinta_consumo": ("ecb.EXR.A.H03.ESP.NRC0.A", "estat.ert_eff_ic_a.REER_IC42_CPI.I15"),
    "metodologia_distinta_CLU": ("ecb.EXR.A.H02.ESP.NRU1.A", "estat.ert_eff_ic_a.REER_IC37_ULCT.I15"),
    "deflactor_PIB_frente_consumo": ("ecb.EXR.A.H03.ESP.NRD0.A", "ecb.EXR.A.H03.ESP.NRC0.A"),
    "deflactor_CLU_frente_PIB": ("ecb.EXR.A.H02.ESP.NRU1.A", "ecb.EXR.A.H02.ESP.NRD0.A"),
}


def diagnose(rows: list[dict[str, str]]) -> dict[str, Any]:
    values = series_values(rows)
    coverage = {}
    for name, series in sorted(values.items()):
        changes = growth(series)
        largest = max(changes, key=lambda y: abs(changes[y]))
        coverage[name] = {
            "observaciones": len(series),
            "primer_ano": min(series),
            "ultimo_ano": max(series),
            "anos_ausentes_2000_2025": [y for y in YEARS if y not in series],
            "anos_provisionales": [
                int(r["periodo"]) for r in rows if r["series_id"] == name and r["marca_origen"] == "P"
            ],
            "mayor_variacion_anual_pct": [largest, round(changes[largest], 2)],
        }

    identity = {
        y: values["oecd.XGSVD"][y] / values["oecd.XMKT"][y] / values["oecd.XPERF"][y] - 1.0
        for y in YEARS
    }
    with CORE.open(encoding="utf-8", newline="") as handle:
        core = {
            int(r["year"]): float(r["exports_real_meur_clv20"])
            for r in csv.DictReader(handle)
            if r["exports_real_meur_clv20"] and int(r["year"]) in YEARS
        }

    rebasing = {}
    for name, series in values.items():
        if name.startswith("estat.") and name.endswith(".I15"):
            other = values.get(name[:-3] + "I20")
            if other:
                ratios = [series[y] / other[y] for y in series if y in other]
                rebasing[name[:-4]] = round(100 * (max(ratios) / min(ratios) - 1), 4)

    return {
        "nota": "Controles de calidad. Ninguna cifra de este fichero es una serie del modelo "
        "ni se ha usado para estimar o calibrar parametros.",
        "cobertura": coverage,
        "oecd_identidad_XPERF": {
            "formula": "XGSVD / XMKT = XPERF",
            "error_relativo_maximo_pct": round(100 * max(abs(v) for v in identity.values()), 4),
        },
        "oecd_exportaciones_frente_a_core_v2": compare(values["oecd.XGSVD"], core),
        "eurostat_I15_frente_a_I20_dispersion_maxima_pct": max(rebasing.values()),
        "comparaciones_de_competitividad": {
            label: {"primera": a, "segunda": b, **compare(values[a], values[b])}
            for label, (a, b) in COMPARISONS.items()
        },
    }


def catalog(rows: list[dict[str, str]]) -> dict[str, Any]:
    entries: dict[str, dict[str, Any]] = {}
    for row in rows:
        entry = entries.setdefault(row["series_id"], {
            key: row[key] for key in (
                "series_id", "bloque", "organismo", "codigo_oficial", "unidad", "base", "socios",
                "deflactor", "naturaleza", "fecha_publicacion", "verificacion_fecha",
                "fecha_descarga_utc", "url", "fichero_original", "sha256_original")
        })
        entry["observaciones"] = entry.get("observaciones", 0) + 1
    return {
        "version": "exterior_v1",
        "periodo": [YEARS[0], YEARS[-1]],
        "frecuencia": "anual",
        "usado_por_el_motor": "solo oecd.XMKT y ecb H03 NRD0/NRC0, mediante exterior_model_v1",
        "metodologia": {
            "oecd.XMKT": "XMKT_i = suma_p (XGS_i->p / XGS_mundo->p) * MGSVD_p: volumen importado por "
            "cada socio p ponderado por la cuota del pais i en las ventas a p en el ano de "
            "referencia, 2021 (documentacion EO119, pagina 71 del PDF archivado). M_p incluye "
            "las compras a Espana. Corte de datos historicos: 2026-05-27.",
            "oecd.XPERF": "XGSVD / XMKT: rendimiento exportador. No es una cuota de mercado.",
            "ecb": "HCI: ponderaciones por comercio de manufacturas (CUCI 5-8) y servicios, "
            "exportaciones con doble ponderacion e importaciones; encadenadas cada tres anos "
            "(pagina de metodologia archivada).",
            "eurostat": "NEER/REER de DG ECFIN, medias geometricas con doble ponderacion de "
            "exportaciones. Subida = apreciacion (metadatos ESMS archivados).",
        },
        "series": [entries[k] for k in sorted(entries)],
    }


def write_outputs(folder: Path) -> list[dict[str, str]]:
    rows = build_rows()
    folder.mkdir(parents=True, exist_ok=True)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    (folder / "series_long.csv").write_text(buffer.getvalue(), encoding="utf-8", newline="\n")
    for name, content in (("catalog.json", catalog(rows)), ("diagnostico.json", diagnose(rows))):
        (folder / name).write_text(
            json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return rows


if __name__ == "__main__":
    result = write_outputs(OUT)
    print(f"{len({r['series_id'] for r in result})} series, {len(result)} observaciones en {OUT}")
