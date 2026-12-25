"""Inventario cerrado de reformas pasadas para medir el error de la calculadora (METODO_E5.md §4)."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOE = ROOT / "data" / "raw" / "fiscal_v1" / "boe"
SALIDA = ROOT / "data" / "processed" / "fiscal_v1" / "inventario_reformas.json"
#: ley -> fichero archivado y articulos de las categorias calculables
LEYES = {"irpf": ("boe_lirpf.html", r"(68|80|81)"), "iva": ("boe_liva.html", r"(90|91)"), "is": ("boe_lis.html", r"29")}
ANIOS = range(2011, 2026)  # publicadas entre 2011 y 2025, para un primer efecto en 2012-2025
URL = "https://www.boe.es/diario_boe/txt.php?id="
OTRAS_MATERIAS = "condicion 2: su objeto incluye cambios fuera de las categorias (juzgado por el objeto de la norma)"
#: (ley, referencia) -> motivo, para las que tocan esos articulos
MOTIVOS = {
    ("iva", "BOE-A-2012-3811"): "condicion 2: aprovechamiento por turno de inmuebles, no es una categoria de consumo",
    ("iva", "BOE-A-2012-9111"): "condicion 2: aprovechamiento por turno de inmuebles, no es una categoria de consumo",
    ("iva", "BOE-A-2012-9364"): "condicion 2: cambia los tipos general y reducido (iva_tipo retirada)",
    ("iva", "BOE-A-2014-747"): "condicion 2: objetos de arte, sin categoria de consumo propia",
    ("iva", "BOE-A-2017-7387"): "condicion 2: espectaculos culturales sin el cine y equipos medicos, categorias parciales",
    ("iva", "BOE-A-2018-9268"): "condicion 2: cine (parte de una categoria) y servicios a personas con discapacidad",
    ("iva", "BOE-A-2018-17990"): "condicion 2: servicios de artistas a productores, no es consumo de hogares",
    ("iva", "BOE-A-2020-4554"): "condicion 2: libros electronicos, parte de una categoria",
    ("iva", "BOE-A-2020-17339"): "condicion 2: bebidas azucaradas, parte de una categoria",
    ("iva", "BOE-A-2022-5809"): "condicion 2: entregas en concepto de donativo",
    ("iva", "BOE-A-2024-12944"): "PENDIENTE condicion 3: aceite de oliva (categoria completa); no se ha localizado la "
                                 "estimacion de la memoria de impacto del RDL 4/2024",
    ("iva", "BOE-A-2024-26694"): "condicion 2: incluye cambios del articulo 19 y del anexo",
    ("irpf", "BOE-A-2011-20638"): "condicion 2: gravamen complementario sobre la escala",
    ("irpf", "BOE-A-2014-12327"): "condicion 2: reforma completa, con escalas",
    ("irpf", "BOE-A-2015-2109"): "condicion 2: deducciones nuevas",
    ("irpf", "BOE-A-2015-8469"): "condicion 2: deducciones nuevas",
    ("irpf", "BOE-A-2018-9268"): "condicion 2: nuevas cuantias y requisitos de deducciones",
    ("irpf", "BOE-A-2022-21739"): "condicion 2: cambia a la vez el porcentaje y la base maxima de la deduccion",
    ("is", "BOE-A-2021-11473"): "condicion 2: requisitos de las sociedades de inversion, no un tipo",
    ("is", "BOE-A-2022-22128"): "PENDIENTE condicion 3: tipo del 23 % por cifra de negocios; la unica cifra localizada es "
                                "una presentacion de Hacienda (292 M), fuente no admitida; AIReF sin consultar "
                                "(corta la conexion)",
    ("is", "BOE-A-2024-26694"): "condicion 2: tipos por tramo de base, sin datos por tramo",
}


def referencias(fichero: str) -> list[tuple[str, str]]:
    texto = (BOE / fichero).read_text(encoding="utf-8")
    inicio = texto.index("Referencias posteriores")
    fin = texto.find("Referencias anteriores", inicio)
    salida = {}
    for item in re.findall(r"<li[^>]*>(.*?)</li>", texto[inicio:fin if fin > inicio else len(texto)], re.S):
        limpio = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", item))).strip()
        encontrado = re.search(r"Ref\. (BOE-A-(\d{4})-\d+)", limpio)
        if encontrado and int(encontrado[2]) in ANIOS:
            salida.setdefault(encontrado[1], limpio)
    return sorted(salida.items())


def construir() -> dict:
    candidatas = []
    for ley, (fichero, articulos) in LEYES.items():
        for referencia, texto in referencias(fichero):
            cambios = re.split(r",? por (?:Ley|Real|Resoluci|la )", texto)[0]
            toca = bool(re.search(r"\barts?\b", cambios) and re.search(rf"\b{articulos}(\.|\b)", cambios))
            motivo = MOTIVOS.get((ley, referencia))
            if motivo is None:
                if toca:
                    raise ValueError(f"{ley} {referencia}: toca los articulos y no tiene motivo: {texto}")
                motivo = (OTRAS_MATERIAS if "determinados preceptos" in texto
                          else "condicion 2: no toca los articulos de las categorias calculables")
            candidatas.append({"impuesto": ley, "referencia": referencia, "url": URL + referencia,
                               "entra": False, "motivo": motivo, "descripcion_boe": texto})
    return {"id": "inventario_reformas_v1", "fecha_corte": "2026-12-24", "candidatas": candidatas,
            "reformas_que_cumplen": {ley: [] for ley in LEYES},
            "pendientes": [c["referencia"] for c in candidatas if c["motivo"].startswith("PENDIENTE")]}


def main() -> int:
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(construir(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
