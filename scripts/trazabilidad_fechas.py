"""Registro de fechas de publicacion, separado de los originales y del panel.

Lee data/raw/ y data/processed/core_v2/ y escribe SOLO
data/trazabilidad/fechas_publicacion.json. No descarga nada.

Tres cosas distintas que no deben confundirse:
  - difusion_conjunto: cuando Eurostat difundio la version del conjunto
    descargado. Sale del propio original (DISSEMINATION_TIMESTAMP_DATA). No es
    la primera publicacion de cada observacion.
  - fecha_publicacion de una observacion: solo se asigna con un comunicado
    oficial que cite la misma operacion, periodo y cifra.
  - fecha_descarga: cuando se obtuvo el fichero.
Lo que no consta queda en null con estado "desconocida".

Uso (desde la raiz):  python scripts/trazabilidad_fechas.py
"""

from __future__ import annotations

import csv
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "trazabilidad" / "fechas_publicacion.json"
GROUPS = ("pilot", "core", "core_ext")

VERIFIED = "verificada"
RELATED = "comunicado_relacionado"
UNVERIFIED = "no_verificada"

CONSULTED = "2026-11-28"
METHOD = "lectura automatizada de la pagina oficial; la pagina no se ha archivado"

#: Comunicados leidos. `fecha_publicacion` es la fecha impresa en la pagina.
EVIDENCE: dict[str, dict[str, Any]] = {
    "ine_ecp_3t26": {
        "organismo": "INE",
        "url": "https://www.ine.es/dyngs/Prensa/es/ECP3T26.htm",
        "fecha_publicacion": "2026-11-12",
        "texto_de_la_fecha": "12 de noviembre de 2026",
        "observacion_del_comunicado": "Datos provisionales a 1 de octubre de 2026",
    },
    "ine_ipva_2024": {
        "organismo": "INE",
        "url": "https://www.ine.es/dyngs/Prensa/IPVA2024.htm",
        "fecha_publicacion": "2026-05-11",
        "texto_de_la_fecha": "11 de mayo de 2026",
        "observacion_del_comunicado": "Estadistica experimental; variacion anual 2024: 3,5%",
    },
    "ine_cna_2025": {
        "organismo": "INE",
        "url": "https://www.ine.es/dyngs/Prensa/CNA2025.htm",
        "fecha_publicacion": "2026-09-18",
        "texto_de_la_fecha": "18 de septiembre de 2026",
        "observacion_del_comunicado": "PIB 2025 de 1.690.012 M EUR, estimacion avance",
    },
}

#: (serie, fichero original, periodo, cifra esperada en el original, estado, comunicado, motivo)
OBSERVATION_LINKS: list[dict[str, Any]] = [
    {"serie": "ECP355533", "fichero": "data/raw/core/ine/ine_ECP355533_hogares_trimestral.json",
     "periodo": "2026-10-01", "valor": 19953529, "estado": VERIFIED, "comunicado": "ine_ecp_3t26",
     "motivo": "mismo organismo, operacion, fecha de referencia y cifra"},
    {"serie": "ECP320", "fichero": "data/raw/core/ine/ine_ECP320_poblacion_trimestral.json",
     "periodo": "2026-10-01", "valor": 49935642, "estado": VERIFIED, "comunicado": "ine_ecp_3t26",
     "motivo": "mismo organismo, operacion, fecha de referencia y cifra"},
    {"serie": "IPVA5016", "fichero": "data/raw/core/ine/ine_IPVA5016_variacion_anual_alquiler.json",
     "periodo": "2024", "valor": 3.5, "estado": VERIFIED, "comunicado": "ine_ipva_2024",
     "motivo": "mismo organismo, operacion, anio y cifra"},
    {"serie": "IPVA4962", "fichero": "data/raw/core/ine/ine_IPVA4962_indice_alquiler.json",
     "periodo": "2024", "valor": 122.92, "estado": RELATED, "comunicado": "ine_ipva_2024",
     "motivo": "el comunicado cita la variacion anual, no el nivel del indice"},
    {"serie": "core_v2:gdp_nominal_meur", "fichero": "data/raw/core/eurostat/eurostat_nama_10_gdp_ES_CP_MEUR.json",
     "periodo": "2025", "valor": 1690012, "estado": RELATED, "comunicado": "ine_cna_2025",
     "motivo": "misma cifra publicada por el INE; la observacion usada procede de Eurostat, otro canal"},
]

#: Fechas que figuran en el baseline pero no se han podido comprobar.
UNVERIFIED_CANDIDATES: list[dict[str, Any]] = [
    {"serie": "DTNPDE2010_P00000_PS_APU", "periodo": "2026-Q2", "estado": UNVERIFIED, "fecha_publicacion": None,
     "fecha_candidata": "2026-09-30",
     "url": "https://www.bde.es/wbe/es/noticias-eventos/actualidad-banco-espana/deuda-aapp-2026t2.html",
     "motivo": "la fecha solo aparecio en un resumen automatico, no en el texto literal; "
               "la cifra exacta 1.762.936 no figura (el resumen cita 1.763 miles de millones)"},
]


def read_json(path: Path) -> Any:
    raw = path.read_bytes()
    try:
        return json.loads(raw.decode("utf-8-sig"))
    except UnicodeDecodeError:
        return json.loads(raw.decode("latin-1"))


def eurostat_dissemination(cube: dict[str, Any]) -> str | None:
    """Marca DISSEMINATION_TIMESTAMP_DATA del propio original, si es unica."""
    stamps = [a.get("date") for a in cube.get("extension", {}).get("annotation", [])
              if a.get("type") == "DISSEMINATION_TIMESTAMP_DATA"]
    return stamps[0] if len(stamps) == 1 else None


def ine_value(series: Any, period: str) -> float:
    """Valor INE por anio ('2024') o por fecha de referencia ('2026-10-01')."""
    series = series[0] if isinstance(series, list) else series
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    matches = []
    for obs in series["Data"]:
        # La marca es medianoche en Espana; +3 h situa la fecha en su dia.
        day = (epoch + timedelta(milliseconds=obs["Fecha"], hours=3)).date().isoformat()
        if (len(period) == 4 and str(obs.get("Anyo")) == period) or day == period:
            matches.append(obs["Valor"])
    if len(matches) != 1:
        raise ValueError(f"periodo {period}: {len(matches)} coincidencias")
    return float(matches[0])


def raw_value(link: dict[str, Any]) -> float:
    cube = read_json(ROOT / link["fichero"])
    if "/eurostat/" in link["fichero"]:
        ids, size = cube["id"], cube["size"]
        flat = 0
        for dim, n in zip(ids, size):
            categories = cube["dimension"][dim]["category"]["index"]
            code = link["periodo"] if dim == "time" else "B1GQ" if dim == "na_item" else next(iter(categories))
            flat = flat * n + categories[code]
        return float(cube["value"][str(flat)])
    return ine_value(cube, link["periodo"])


def build() -> dict[str, Any]:
    sources = []
    for group in GROUPS:
        for item in read_json(ROOT / "data" / "raw" / group / "manifest.json")["descargas"]:
            relative = item["fichero"]
            meta = read_json(ROOT / f"{relative}.meta.json")
            stamp = declared = None
            if "/eurostat/" in relative:
                cube = read_json(ROOT / relative)
                stamp, declared = eurostat_dissemination(cube), cube.get("updated")
            sources.append({
                "fichero": relative,
                "organismo": meta.get("organismo"),
                "sha256": item["sha256"],
                "fecha_descarga_utc": meta.get("fecha_descarga_utc"),
                "difusion_conjunto": stamp,
                "estado_difusion_conjunto": VERIFIED if stamp else "desconocida",
                "evidencia_difusion_conjunto": "extension.annotation DISSEMINATION_TIMESTAMP_DATA del original" if stamp else None,
                "campo_updated": declared,
                "updated_difiere_de_la_difusion": bool(stamp and declared != stamp),
            })

    links = []
    for link in OBSERVATION_LINKS:
        found = raw_value(link)
        if abs(found - link["valor"]) > 1e-9:
            raise ValueError(f"{link['serie']} {link['periodo']}: original {found} != comunicado {link['valor']}")
        evidence = EVIDENCE[link["comunicado"]]
        links.append({
            "serie": link["serie"], "fichero": link["fichero"], "periodo": link["periodo"],
            "valor_comprobado_en_original": found, "estado": link["estado"],
            "fecha_publicacion": evidence["fecha_publicacion"] if link["estado"] == VERIFIED else None,
            "fecha_del_comunicado": evidence["fecha_publicacion"],
            "comunicado": link["comunicado"], "motivo": link["motivo"],
        })

    catalog = read_json(ROOT / "data" / "processed" / "core_v2" / "core_catalog.json")
    with (ROOT / "data" / "processed" / "core_v2" / "core_annual_wide.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    by_file = {s["fichero"]: s for s in sources}
    panel = {}
    for variable, entry in catalog.items():
        if entry["origen"] != "observado":
            continue
        source = by_file[entry["procedencia"]["fichero"]]
        panel[variable] = {
            "observaciones": sum(1 for r in rows if r[variable].strip()),
            "fichero": source["fichero"],
            "fecha_publicacion_por_observacion": None,
            "estado_fecha_publicacion": "desconocida",
            "difusion_conjunto": source["difusion_conjunto"],
            "comunicados_relacionados": [
                {"periodo": x["periodo"], "comunicado": x["comunicado"], "fecha_del_comunicado": x["fecha_del_comunicado"]}
                for x in links if x["serie"] == f"core_v2:{variable}"
                or (variable == "rent_index_ipva" and x["serie"] == "IPVA4962")],
        }

    return {
        "descripcion": "Fechas de publicacion verificables y desconocidas. No sustituye ni modifica originales ni panel.",
        "generado_por": "scripts/trazabilidad_fechas.py",
        "comunicados": {k: {**v, "consultado": CONSULTED, "metodo": METHOD} for k, v in EVIDENCE.items()},
        "observaciones_con_comunicado": links,
        "candidatas_no_verificadas": UNVERIFIED_CANDIDATES,
        "resumen": {
            "ficheros_originales": len(sources),
            "con_difusion_de_conjunto_verificada": sum(s["estado_difusion_conjunto"] == VERIFIED for s in sources),
            "observaciones_con_fecha_publicacion_verificada": sum(x["estado"] == VERIFIED for x in links),
            "series_observadas_core_v2": len(panel),
            "observaciones_core_v2": sum(p["observaciones"] for p in panel.values()),
            "observaciones_core_v2_con_fecha_publicacion_verificada": 0,
        },
        "originales": sources,
        "core_v2": panel,
    }


def main() -> int:
    registry = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(registry["resumen"], ensure_ascii=False, indent=2))
    print("updated distinto de la difusion:",
          [s["fichero"] for s in registry["originales"] if s["updated_difiere_de_la_difusion"]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
