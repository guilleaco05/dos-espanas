"""Adquisicion del bloque de pensiones y de las series para los diagnosticos laborales.

Guarda cada respuesta byte a byte en data/raw/pensiones/<organismo>/, con sidecar
*.meta.json y manifiesto propio. No modifica descargas anteriores.

Reglas (las mismas que los bloques anteriores): nunca sobrescribe un original, no
guarda un fichero que no supere su control y verifica siempre los certificados.

Uso (desde la raiz):  python scripts/pensiones_descarga.py
Solo biblioteca estandar y curl.
"""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from datetime import datetime, timezone
from typing import Any, Callable

from demografia_descarga import estat_check
from exterior_descarga import ROOT, fetch

BASE = ROOT / "data" / "raw" / "pensiones"
ESTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
SS = "https://www.seg-social.es/wps/wcm/connect/wss/"
IMSERSO = "https://imserso.es/documents/20123/"
EC = "https://economy-finance.ec.europa.eu/document/download/"


def xlsx_check(sheet: str) -> Callable[[bytes], dict[str, Any]]:
    def check(raw: bytes) -> dict[str, Any]:
        with zipfile.ZipFile(io.BytesIO(raw)) as book:
            names = book.read("xl/workbook.xml").decode("utf-8")
        if f'name="{sheet}"' not in names:
            raise ValueError(f"falta la hoja {sheet!r}")
        return {"hoja_exigida": sheet}

    return check


def pdf_check(raw: bytes) -> dict[str, Any]:
    if not raw.startswith(b"%PDF"):
        raise ValueError("no es un PDF")
    return {}


def job(ident, org, folder, name, url, why, check, kind="datos"):
    return {"id": ident, "organismo": org, "carpeta": folder, "fichero": name, "url": url,
            "tipo": kind, "motivo": why, "check": check}


def ss(ident, path, name, why, sheet):
    return job(ident, "Seguridad Social (INSS)", "seg_social", name, f"{SS}{path}?MOD=AJPERES", why,
               xlsx_check(sheet))


_CP = {  # nomina mensual de Clases Pasivas 2025: mes -> (identificador del gestor documental, nombre)
    1: ("8f0c756d-3ed5-4fe2-92aa-42c0127c297b", "Enero"), 2: ("c5312d41-7b49-4db3-bc65-389496c44c63", "Febrero"),
    3: ("59c7bc64-a019-427c-b10e-0cc7f06bd09c", "Marzo"), 4: ("1593f6dd-bfa2-464e-acdb-c65e2a6647a5", "Abril"),
    5: ("ae7b2b24-bced-423e-a6b7-c622a256c2d3", "Mayo"), 6: ("cc4efcce-b52c-4e8f-abb4-7ab83480b89b", "Junio"),
    7: ("58ea1310-9d04-4889-b030-f91df54e3cf9", "Julio"), 8: ("02f2803f-0967-43db-8c85-d94bcb383139", "Agosto"),
    9: ("547eeb54-256a-4b8b-9f51-8a968e3aa1b3", "Septiembre"),
    10: ("de931138-d9b9-4faf-bd2e-e6dcf7a79510", "Octubre"),
    11: ("faa8e90d-bb5e-49c4-8228-d38fd333eb8f", "Noviembre"),
    12: ("1e4a0c63-c5e2-48dd-bbf0-9b44089aa498", "Diciembre"),
}
_REG = {"202401": "ffc7cd9b-4ed4-414a-8be8-7fce98192d81", "202412": "9838a508-43da-4e88-b8b9-85db3b40d281",
        "202501": "25531ab0-5016-4c58-8d9d-9a2093984083", "202512": "f5268f7a-ccb4-4b4c-9306-9b75115de92d"}

JOBS = [
    ss("ss_libro_pensiones_202610", "65ab91bc-4ba2-4a30-b968-9b6ec69d68d1/202610_LIBRO+DE+PENSIONES+octubre.xlsx",
       "ss_libro_pensiones_202610.xlsx", "Pensionistas/pensiones, pension media 2022-2026 y edad de altas.",
       "S_Total"),
    ss("ss_pensiones_edad_202610", "9a130d7f-83d3-4009-aece-d56ab3b81aa0/ED202610.xlsx",
       "ss_pensiones_edad_202610.xlsx", "Pensiones por clase, sexo y edad (perfil de cobertura).",
       "Edades_Total sistema"),
    *(ss(f"ss_pensiones_regimen_{m}", f"{ident}/REG{m}.xlsx", f"ss_pensiones_regimen_{m}.xlsx",
         "Pensiones en vigor por clase: base 2025 y efecto composicion intranual.", "Régimen_clase")
      for m, ident in _REG.items()),
    *(ss(f"ss_clases_pasivas_importes_2025_{m:02d}", f"{ident}/0101+ImportesCCPP{name}2025.xlsx",
         f"ss_clases_pasivas_importes_2025_{m:02d}.xlsx", "Nomina mensual de Clases Pasivas.", "Importes")
      for m, (ident, name) in _CP.items()),
    ss("ss_clases_pasivas_numero_202512", "52cd36df-0a71-4d83-a15b-88b090b7097d/0102+NumeroCCPPEDiciembre2025.xlsx",
       "ss_clases_pasivas_numero_202512.xlsx", "Numero de pensiones de Clases Pasivas.", "número de pensiones"),
    job("igss_ejecucion_diciembre_2025", "Intervencion General de la Seguridad Social", "seg_social",
        "igss_ejecucion_presupuesto_diciembre_2025.pdf",
        "https://www.inclusion.gob.es/documents/20121/812318/Ejecucion+Presupuestaria+diciembre+25.pdf/"
        "7cd535e1-94bd-9714-23b7-9e699465664d", "Gasto en pensiones contributivas y cotizaciones 2025.",
        pdf_check),
    job("imserso_evolucion_pnc", "IMSERSO", "imserso", "imserso_evolucion_pnc_202610.xlsx",
        IMSERSO + "121856/evolpncs.xlsx/706b8f90-698b-6b77-941d-8f7f6d3938c6",
        "Pensiones no contributivas: numero e importe de las nominas.", xlsx_check("NÓMINA ACUM. 2026 A1")),
    job("ec_ageing_report_2024_fichas", "Comision Europea (DG ECFIN y Ageing Working Group)", "comision_europea",
        "ec_ageing_report_2024_country_fiches.xlsx",
        EC + "e248db46-f876-4e72-8821-efae678e81ea_en?filename=2024_Ageing_Report-Statistical_annex_all_"
        "countryfiches.xlsx", "Proyeccion oficial de gasto en pensiones (referencia).", xlsx_check("ESb")),
    job("airef_opinion_sostenibilidad_2025", "AIReF", "airef", "airef_opinion_sostenibilidad_2025.pdf",
        "https://www.airef.es/wp-content/uploads/2025/03/Opini%C3%B3n_sobre_la_sostenibilidad_de_las_AAPP_largo_"
        "plazo/Opinion.pdf", "Proyeccion espanola de gasto en pensiones (referencia).", pdf_check),
    job("eurostat_gov_10a_main_sectores", "Eurostat (fuente primaria: IGAE)", "eurostat",
        "eurostat_gov_10a_main_ES_S13_S1314.json",
        ESTAT + "gov_10a_main?format=JSON&lang=EN&geo=ES&unit=MIO_EUR&sector=S13&sector=S1314&na_item=D61REC"
        "&na_item=D62PAY&sinceTimePeriod=2000", "Cotizaciones y prestaciones por sector (contraste).",
        estat_check({"sector": ["S13", "S1314"], "na_item": ["D61REC", "D62PAY"]})),
    job("eurostat_spr_exp_pens", "Eurostat (ESSPROS)", "eurostat", "eurostat_spr_exp_pens_ES.json",
        ESTAT + "spr_exp_pens?format=JSON&lang=EN&geo=ES&unit=MIO_EUR&spdepm=TOTAL&sinceTimePeriod=2000",
        "Gasto en pensiones ESSPROS (contraste; no lo usa el motor).", estat_check({"spdepb": ["TOTAL", "OLD"]})),
    job("eurostat_nama_10_pe", "Eurostat", "eurostat", "eurostat_nama_10_pe_ES.json",
        ESTAT + "nama_10_pe?format=JSON&lang=EN&geo=ES&unit=THS_PER&na_item=POP_NC&na_item=EMP_NC"
        "&na_item=EMP_DC&sinceTimePeriod=2000", "Ocupados concepto nacional e interior (diagnostico de horas).",
        estat_check({"na_item": ["EMP_NC", "EMP_DC"]})),
]


def main() -> int:
    failures = 0
    for item in JOBS:
        folder = BASE / item["carpeta"]
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / item["fichero"]
        if dest.exists():
            print(f"[YA ] {item['id']}: original existente, no se sobrescribe")
            continue
        try:
            raw, status, final_url, modified = fetch(item["url"])
            if status != 200 or not raw:
                raise ValueError(f"HTTP {status}, {len(raw)} bytes")
            extra = item["check"](raw)
        except Exception as exc:  # se informa y se continua con el resto
            failures += 1
            print(f"[ERR] {item['id']}: {exc}")
            continue
        meta = {
            "id": item["id"], "grupo": "pensiones y diagnosticos", "tipo": item["tipo"],
            "organismo": item["organismo"], "fichero": dest.relative_to(ROOT).as_posix(),
            "url_peticion": item["url"], "url_final": final_url, "http_status": status,
            "http_last_modified": modified,
            "fecha_descarga_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tamano_bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "motivo": item["motivo"],
            **extra,
        }
        dest.write_bytes(raw)
        dest.with_name(dest.name + ".meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        print(f"[OK ] {item['id']}: {len(raw)} bytes")

    sidecars = sorted(BASE.glob("*/*.meta.json"))
    manifest = {"grupo": "pensiones y diagnosticos", "script": "scripts/pensiones_descarga.py",
                "descargas": [json.loads(p.read_text(encoding="utf-8")) for p in sidecars]}
    (BASE / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
