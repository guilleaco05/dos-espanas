"""Construye las fichas perfil_v2 a partir de los PDF archivados y de la codificacion.

Entradas: politicas/extraccion_v1/{psoe,pp}.codigos y anotaciones.json.
Salidas: politicas/perfiles/*.json, politicas/extraccion_v1/{inventario.csv,referencias.json}.

La cita de cada ficha se corta del PDF; aqui no se transcribe texto de los
programas. Falla si un punto numerado queda sin destino. No simula nada.
Uso: python -B scripts/extraccion_construye.py [--comprobar] [--conservar-citas]

--conservar-citas reutiliza la cita, pagina y apartado de las fichas ya guardadas
y solo corta del PDF las nuevas. Hace falta con poppler 26.09.0, que no
reconstruye las originales; CitasReales comprueba que sigan en su pagina.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from comparacion import perfiles, programas  # noqa: E402
from comparacion.citas import normalise, pdf_pages  # noqa: E402
from comparacion.segmentos import (LAYOUTS, body, clean_pages, page_of_quote, quote_spans, segment,  # noqa: E402
                                   split_points)
from nucleo_contable.schema import ValidationError  # noqa: E402

EXTRACTION = ROOT / "politicas" / "extraccion_v1"
DATE = "2026-11-29"
AUTHOR = "Claude Code (sesión del proyecto)"
DOCUMENTS = {"psoe": "psoe_programa_29n2026", "pp": "pp_programa_2026"}
NAMES = {"psoe": "PSOE", "pp": "PP"}
#: Modo de pdftotext para cortar y localizar con --conservar-citas.
CITATION_MODES = {"psoe": "-raw", "pp": "-layout"}
REVIEWER = "Claude Code (segunda revisión propia, no independiente)"
REVIEW_DATE = "2026-12-24"

AREAS = {"iva": "iva", "irpf": "irpf", "soc": "sociedades", "cot": "cotizaciones", "inv": "inversion_publica",
         "gas": "gasto_publico", "pen": "pensiones", "smi": "salario_minimo", "emp": "empleo", "viv": "vivienda",
         "ene": "energia", "def": "defensa", "oim": "otros_impuestos", "san": "sanidad", "edu": "educacion",
         "pro": "proteccion_social", "fam": "demografia_familia"}
TAX_AREAS = ("iva", "irpf", "sociedades", "cotizaciones", "otros_impuestos")
CONCRETENESS = {"e": "specific_commitment", "d": "directional_commitment", "a": "aspiration"}

#: Codigo -> (instrumento del motor, descripcion). Todos "excluida_sin_cifra".
LEVERS = {
    "g": ("g", "Consumo público"),
    "ig": ("ig", "Inversión pública (formación bruta de capital)"),
    "iva": ("iva", "IVA"),
    "irpf": ("irpf", "IRPF"),
    "is": ("is", "Impuesto sobre Sociedades"),
    "mix": ("ninguno", "Gasto público sin desglose entre consumo, inversión y transferencias"),
    "fis": ("ninguno", "Cambio o beneficio fiscal sin impuesto identificado"),
}
#: Codigo -> descripcion de la palanca que falta. Todos "excluida_motor".
GAPS = {
    "tra": "Transferencias, prestaciones y subvenciones por país",
    "pen": "Reglas de pensiones por país",
    "cot": "Cotizaciones sociales por país",
    "lab": "Regulación laboral y mercado de trabajo",
    "sal": "Salario mínimo y fijación de salarios",
    "viv": "Bloque de vivienda (oferta, suelo, precios y alquiler)",
    "ene": "Bloque de energía (sistema eléctrico, tecnologías y regulación)",
    "fin": "Operaciones financieras públicas (préstamos, avales, fondos de capital y deuda)",
    "imp": "Impuestos distintos de IVA, IRPF y Sociedades",
    "ter": "Financiación entre administraciones",
    "reg": "Regulación sin variable presupuestaria (servicios, derechos y procedimientos)",
    "mar": "Marco y reglas fiscales sin instrumento",
    "int": "Actuación europea o internacional sin instrumento nacional",
}
MECHANISMS = {
    "g": "Instrumento g del motor 0.8.3: consumo público como demanda; sin efecto de oferta ni de calidad.",
    "ig": "Instrumento ig del motor 0.8.3: inversión pública, con efecto de demanda y sobre el potencial.",
    "iva": "Instrumento iva del motor 0.8.3: cuña sobre precios con traslado parcial.",
    "irpf": "Instrumento irpf del motor 0.8.3: renta disponible y oferta de trabajo.",
    "is": "Instrumento is del motor 0.8.3: beneficio retenido e inversión.",
}
CHANGE_OF_LAW = re.compile(r"\b(Aprob\w+|Reform\w+|Derog\w+|Tipific\w+|Blindar\w*|Modific\w+|Sustitu\w+ la Ley"
                           r"|nueva [Ll]ey|[Pp]or ley|rango de ley|Constitu\w+)")


def parse_codes(path: Path) -> dict:
    result = {"fichas": [], "fuera": {}, "repetidas": {}, "no_publicadas": [], "prosa": [], "ref_prosa": []}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("|")
        where = f"{path.name}:{number}"
        if parts[0] == "X":
            for item in parts[2].split(","):
                low, _, high = item.partition("-")
                for point in range(int(low), int(high or low) + 1):
                    if point in result["fuera"]:
                        raise ValidationError(f"{where}: punto {point} repetido")
                    result["fuera"][point] = parts[1]
        elif parts[0] == "R":
            source, target = parts[1].split(">")
            result["repetidas"][int(source)] = int(target)
        elif parts[0] == "N":
            result["no_publicadas"] = [int(x) for x in parts[1].split(",")]
        elif parts[0] == "P":
            result["prosa"].append({"id": parts[1], "area": parts[2], "conc": parts[3], "code": parts[4],
                                    "page": int(parts[5]), "anchors": parts[6]})
        elif parts[0] == "S":
            result["ref_prosa"].append({"punto": int(parts[1]), "page": int(parts[2]), "anchors": parts[3]})
        else:
            if len(parts) not in (4, 5):
                raise ValidationError(f"{where}: columnas incorrectas")
            match = re.fullmatch(r"(\d+)([a-z]?)", parts[0])
            if not match:
                raise ValidationError(f"{where}: identificador {parts[0]!r}")
            result["fichas"].append({"id": parts[0], "number": int(match.group(1)), "area": parts[1],
                                     "conc": parts[2], "code": parts[3],
                                     "anchors": parts[4] if len(parts) == 5 else None})
    return result


def _anchors(text: str | None) -> tuple[str | None, str | None]:
    if text is None:
        return None, None
    start, end = text.strip()[1:-1].split("::")
    return start or None, end or None


def _check_coverage(codes: dict, total: int, party: str) -> None:
    groups = {"ficha": {f["number"] for f in codes["fichas"]}, "fuera": set(codes["fuera"]),
              "repetida": set(codes["repetidas"]), "no_publicada": set(codes["no_publicadas"])}
    seen: dict[int, str] = {}
    for name, numbers in groups.items():
        for point in numbers:
            if point in seen:
                raise ValidationError(f"{party}: punto {point} como {seen[point]} y como {name}")
            seen[point] = name
    missing = sorted(set(range(1, total + 1)) - set(seen))
    surplus = sorted(set(seen) - set(range(1, total + 1)))
    if missing or surplus:
        raise ValidationError(f"{party}: sin destino {missing}; inexistentes {surplus}")
    for source, target in codes["repetidas"].items():
        if seen.get(target) not in ("ficha", "fuera"):
            raise ValidationError(f"{party}: {source} repite un punto sin ficha ni inventario ({target})")


def _printed_page(page_text: str, party: str) -> int | None:
    lines = [x.strip() for x in page_text.replace("\r\n", "\n").split("\n") if x.strip()]
    if not lines:
        return None
    candidate = lines[0] if party == "pp" else lines[-1]
    return int(candidate) if candidate.isdigit() else None


def _title(quote: str) -> str:
    first = re.split(r"(?<=[.:])\s*(?=[A-ZÁÉÍÓÚÑ])", quote, maxsplit=1)[0].strip().rstrip(".:")
    return first if len(first) <= 120 else first[:117].rsplit(" ", 1)[0] + "…"


def _measure(item: dict, policy_id: str, group: str | None, quote: str, page: int, printed: int | None,
             section: str, party: str, entry: dict, notes: dict) -> dict:
    conc = CONCRETENESS[item["conc"]]
    aspiration = conc == "aspiration"
    code = item["code"]
    area = AREAS[item["area"]]
    reasons: dict[str, str] = {
        "fuente.fecha_documento": "El programa no declara fecha de publicación.",
        "retardo.inicio_aplicacion": "El texto no fija el año de inicio de la aplicación.",
        "retardo.retardo_anios": "El texto no declara ningún retardo.",
    }

    if aspiration:
        if code != "-":
            raise ValidationError(f"{policy_id}: una aspiración no se codifica con palanca")
        representability = {"nivel": None, "estado_protocolo": None}
        instrument, exclusion, mechanism, effects = None, None, None, None
        for key in ("representabilidad.nivel", "representabilidad.estado_protocolo", "instrumento", "mecanismo",
                    "efectos_no_representados"):
            reasons[key] = "Declaración general sin instrumento: no se evalúa (clase C4)."
    else:
        if code in LEVERS:
            engine, description = LEVERS[code]
            state = "excluida_sin_cifra"
            if code in MECHANISMS:
                mechanism = MECHANISMS[code]
                exclusion = ("Hay palanca, pero el programa no da una cifra utilizable como efecto estático "
                             "incremental; no se han buscado estimaciones E1-E3.")
            else:
                mechanism = "no modelado"
                exclusion = (f"{description}: no puede asignarse a una palanca y no hay cifra utilizable; "
                             "no se han buscado estimaciones E1-E3.")
        elif code in GAPS:
            engine, description, state = "ninguno", GAPS[code], "excluida_motor"
            mechanism = "no modelado"
            exclusion = f"El motor 0.8.3 no tiene esta palanca por país: {description.lower()}."
        else:
            raise ValidationError(f"{policy_id}: código desconocido {code!r}")
        representability = {"nivel": "no_representable", "estado_protocolo": state}
        instrument = {"motor": engine, "descripcion": description}
        effects = ["Efecto no evaluado: la medida completa queda fuera de la simulación. No equivale a efecto cero."]

    magnitude = None
    if "mag" in notes:
        value, unit, text = notes["mag"]
        if normalise(text) not in normalise(quote):
            raise ValidationError(f"{policy_id}: el texto de la magnitud no está en la cita: {text!r}")
        magnitude = {"valor": value, "unidad": unit, "texto_original": text}
    else:
        reasons["magnitud"] = "No se registra una cuantía de la medida en el texto citado."

    costs = []
    for amount, unit, effect, base in notes.get("cost", []):
        index = len(costs)
        costs.append({"nivel": "E4", "importe": amount, "unidad": unit, "efecto_saldo": effect, "anio": None,
                      "base_precios": None, "naturaleza": "no_declarado", "base_comparacion": base,
                      "fuente": {"organismo": f"{NAMES[party]} (programa electoral)", "url": entry["url_documento"],
                                 "pagina_o_tabla": f"PDF, página {page}"}})
        reasons[f"costes.{index}.anio"] = "El programa no asigna la cifra a un año concreto."
        reasons[f"costes.{index}.base_precios"] = "El programa no declara la base de precios."
    if not costs:
        reasons["costes"] = ("El programa no presenta un coste o impacto fiscal utilizable de la medida; no se han "
                             "buscado estimaciones E1-E3.")
        reasons["evidencia.coste"] = "No hay ningún coste registrado."

    if mechanism in MECHANISMS.values():
        evidence_mechanism = "hipotesis"
    else:
        evidence_mechanism = None
        reasons["evidencia.mecanismo"] = "No hay mecanismo modelado para esta medida."

    if "fin" in notes:
        state, detail, text, amount = notes["fin"]
        if normalise(text) not in normalise(quote):
            raise ValidationError(f"{policy_id}: el texto de financiación no está en la cita: {text!r}")
        financing = {"estado": state, "estado_protocolo": detail, "texto": text, "importe_meur": amount}
    else:
        financing = {"estado": "sin_identificar", "estado_protocolo": "no_especificada", "texto": None,
                     "importe_meur": None}

    duration = {"tipo": None, "persistencia": "no_determinada", "inicio": None, "fin": None, "calendario": None}
    if conc == "specific_commitment" and (area in TAX_AREAS or CHANGE_OF_LAW.search(quote)):
        duration.update(tipo="permanente", persistencia="permanente")
    if "dur" in notes:
        duration.update(notes["dur"])
        text = notes["dur"].get("calendario")
        if text and normalise(text) not in normalise(quote):
            raise ValidationError(f"{policy_id}: el calendario no está en la cita: {text!r}")
    if duration["tipo"] is None:
        reasons["duracion.tipo"] = "El texto no permite saber si la medida es temporal o permanente."
    if duration["inicio"] is None:
        reasons["duracion.inicio"] = "El texto no fija el año de inicio."
    if duration["tipo"] == "temporal" and duration["fin"] is None:
        reasons["duracion.fin"] = "El texto la presenta como temporal sin fecha de fin."

    measure = {
        "policy_id": policy_id, "grupo_id": group, "titulo": _title(quote),
        "estado": "declaracion" if aspiration else "propuesta", "tipo_evidencia": "programa", "concrecion": conc,
        "fuente": {"documento_id": entry["documento_id"], "documento_sha256": entry["sha256"],
                   "url": entry["url_documento"], "fecha_documento": None, "pagina_pdf": page,
                   "pagina_impresa": printed, "apartado": section, "texto_literal": quote},
        "gobierno_responsable": None, "vigencia": None,
        "representabilidad": representability, "instrumento": instrument, "magnitud": magnitude,
        "evidencia": {"propuesta": "partido", "coste": "partido" if costs else None,
                      "mecanismo": evidence_mechanism},
        "costes": costs, "financiacion": financing, "duracion": duration,
        "retardo": {"inicio_aplicacion": None, "retardo_anios": None, "descripcion": None},
        "mecanismo": mechanism, "efectos_no_representados": effects, "motivo_exclusion": exclusion,
        "cuantificacion": None,
        "revision": {"extraida_por": AUTHOR, "fecha_extraccion": DATE, "verificada_por": REVIEWER,
                     "fecha_verificacion": REVIEW_DATE},
        "motivos_null": reasons,
    }
    return measure


def _stored(party: str) -> tuple[dict, dict, dict]:
    """Fichas, filas del inventario y referencias ya guardadas de un partido."""
    profile = json.loads((ROOT / "politicas" / "perfiles" / f"{party}.json").read_text(encoding="utf-8"))
    measures = {m["policy_id"]: m["fuente"] for a in profile["areas"].values() for m in a["medidas"]}
    with (EXTRACTION / "inventario.csv").open(encoding="utf-8", newline="") as handle:
        pages = {r["punto"]: r["paginas_pdf"] for r in csv.DictReader(handle) if r["partido"] == party}
    references = json.loads((EXTRACTION / "referencias.json").read_text(encoding="utf-8"))
    return measures, pages, {(r["punto"], r["referencia"]): r for r in references if r["partido"] == party}


def build_party(party: str, annotations: dict,
                keep: bool = False) -> tuple[dict, list[dict], list[dict], list[str]]:
    document = DOCUMENTS[party]
    entry = programas.load_registry()[document]
    layout = LAYOUTS[document]
    path = ROOT / entry["fichero"]
    pages = pdf_pages(path)
    if keep:
        stored, stored_pages, stored_references = _stored(party)
        mode_pages = pdf_pages(path, CITATION_MODES[party])
        clean = [body(page) for page in mode_pages]
        points = split_points(mode_pages, document, artefactos=False)
    else:
        stored, stored_pages, stored_references = {}, {}, {}
        clean = clean_pages(pages, layout)
        points = split_points(pages, document)
    codes = parse_codes(EXTRACTION / f"{party}.codigos")
    _check_coverage(codes, layout.total, party)
    if sorted(codes["no_publicadas"]) != sorted(layout.unpublished):
        raise ValidationError(f"{party}: la lista de no publicadas no coincide con la maquetación")

    split = {n for n in (f["number"] for f in codes["fichas"])
             if sum(f["number"] == n for f in codes["fichas"]) > 1}
    built: list[tuple[str, dict]] = []
    used: set[str] = set()

    def add(item: dict, key: str, policy_id: str, group, quote: str, page: int, section: str) -> None:
        if not quote_spans(clean, page, quote):
            raise ValidationError(f"{policy_id}: la cita no está en la página {page}")
        notes = annotations.get(party, {}).get(key, {})
        used.add(key)
        printed = stored[policy_id]["pagina_impresa"] if policy_id in stored else _printed_page(pages[page - 1], party)
        measure = _measure(item, policy_id, group, quote, page, printed, section, party, entry, notes)
        built.append((AREAS[item["area"]], measure))

    for item in codes["fichas"]:
        suffix = item["id"][len(str(item["number"])):]
        policy_id = f"{party}-{item['number']:03d}{suffix}"
        if policy_id in stored:
            source = stored[policy_id]
            quote, page, section = source["texto_literal"], source["pagina_pdf"], source["apartado"]
            start, end = _anchors(item["anchors"])
            if (start and not quote.startswith(normalise(start))) or (end and not quote.endswith(normalise(end))):
                raise ValidationError(f"{policy_id}: la cita guardada no responde al recorte; quítela de la ficha")
        else:
            point = points[item["number"]]
            quote = segment(point, *_anchors(item["anchors"]))
            page = page_of_quote(clean, point.pages, quote)
            heading = re.split(r" \d+\. ", point.heading)[0].rstrip(":")
            section = f"{heading} · punto {item['number']}"
            if len(point.pages) > 1:
                section += f" (el punto ocupa las páginas {point.pages[0]}-{point.pages[-1]})"
        group = f"{party}-{item['number']:03d}" if item["number"] in split else None
        add(item, item["id"], policy_id, group, quote, page, section)

    def prose_quote(page: int, anchors: str) -> str:
        text = normalise(clean[page - 1] + ("\n" + clean[page] if page < len(clean) else ""))
        start, end = _anchors(anchors)
        first = text.find(normalise(start))
        if first < 0:
            raise ValidationError(f"{party}: prosa no encontrada en la página {page}: {start!r}")
        if end is None:  # hasta el final de la frase
            last = first + len(normalise(start))
            if not normalise(start).endswith("."):
                last = text.find(".", last) + 1
        else:
            last = text.find(normalise(end), first) + len(normalise(end))
        return text[first:last].strip()

    for item in codes["prosa"]:
        identifier = item["id"] if not item["id"].startswith("p") else f"p{int(item['id'][1:]):03d}"
        policy_id = f"{party}-{identifier}"
        quote = stored[policy_id]["texto_literal"] if policy_id in stored else prose_quote(item["page"], item["anchors"])
        add(item, item["id"], policy_id, None, quote, item["page"],
            f"Anuncio fuera de los puntos numerados (página {item['page']} del PDF)")

    unused = sorted(set(annotations.get(party, {})) - used)
    if unused:
        raise ValidationError(f"{party}: anotaciones sin ficha: {unused}")

    areas = {}
    for area in perfiles.catalog_areas():
        measures = [m for a, m in built if a == area]
        reviewed = "Segunda revisión el 24-12-2026, no independiente."
        note = (f"Programa completo leído el 29-11-2026. {reviewed}"
                if measures else "Programa completo leído el 29-11-2026: no_especificado en esta área. "
                                 f"No implica oposición. {reviewed}")
        areas[area] = {"estado": "revisada", "nota_de_revision": note, "medidas": measures}
    profile = {"schema": perfiles.SCHEMA, "partido_id": party, "nombre": NAMES[party],
               "estado": "extraido_con_segunda_revision_no_independiente", "areas": areas}
    perfiles.validate_profile(profile, perfiles.catalog_areas(), perfiles.load_documents(),
                              programas.load_registry())

    inventory = []
    for number in range(1, layout.total + 1):
        point = points.get(number)
        ids = [m["policy_id"] for _, m in built
               if re.fullmatch(rf"{party}-{number:03d}[a-z]?", m["policy_id"])
               and not any(m["policy_id"] == f"{party}-{p['id']}" for p in codes["prosa"])]
        if number in codes["no_publicadas"]:
            row = ("no_publicada", "El programa solo anuncia que la dará a conocer en la campaña.")
        elif number in codes["fuera"]:
            row = ("fuera_de_areas", codes["fuera"][number])
        elif number in codes["repetidas"]:
            row = ("repetida", f"punto {codes['repetidas'][number]}")
        else:
            row = ("ficha", " ".join(ids))
        inventory.append({"partido": party, "punto": str(number),
                          "paginas_pdf": stored_pages.get(str(number),
                                                          " ".join(map(str, point.pages)) if point else ""),
                          "destino": row[0], "detalle": row[1]})
    for item in codes["prosa"]:
        inventory.append({"partido": party, "punto": item["id"], "paginas_pdf": str(item["page"]),
                          "destino": "ficha", "detalle": "anuncio fuera de los puntos numerados"})

    references = []
    for source, target in sorted(codes["repetidas"].items()):
        reference = f"punto {source}"
        references.append(stored_references.get((target, reference)) or
                          {"partido": party, "punto": target, "referencia": reference,
                           "pagina_pdf": points[source].pages[0], "texto_literal": points[source].text})
    for item in codes["ref_prosa"]:
        if (item["punto"], "prosa") in stored_references:
            references.append(stored_references[(item["punto"], "prosa")])
            continue
        quote = prose_quote(item["page"], item["anchors"])
        if not quote_spans(clean, item["page"], quote):
            raise ValidationError(f"{party}: referencia en prosa fuera de la página {item['page']}")
        references.append({"partido": party, "punto": item["punto"], "referencia": "prosa",
                           "pagina_pdf": item["page"], "texto_literal": quote})

    # Aviso de revisión: citas con cifras para las que no se registra magnitud.
    unreviewed = [m["policy_id"] for _, m in built if m["magnitud"] is None
                  and re.search(r"\d", re.sub(r"^\d+", "", m["fuente"]["texto_literal"]))]
    return profile, inventory, references, unreviewed


def dump(data) -> str:
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def outputs(keep: bool = False) -> tuple[dict[Path, str], dict[str, list[str]]]:
    annotations = json.loads((EXTRACTION / "anotaciones.json").read_text(encoding="utf-8"))
    programas.require_both_archived(programas.load_registry())
    programas.verify_files(programas.load_registry())
    files, inventory, references, warnings = {}, [], [], {}
    for party in ("psoe", "pp"):
        profile, rows, refs, unreviewed = build_party(party, annotations, keep)
        files[ROOT / "politicas" / "perfiles" / f"{party}.json"] = dump(profile)
        inventory += rows
        references += refs
        warnings[party] = unreviewed
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(inventory[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(inventory)
    files[EXTRACTION / "inventario.csv"] = buffer.getvalue()
    files[EXTRACTION / "referencias.json"] = dump(references)
    return files, warnings


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comprobar", action="store_true", help="no escribe: exige que las salidas coincidan")
    parser.add_argument("--conservar-citas", action="store_true", help="solo corta del PDF las fichas nuevas")
    arguments = parser.parse_args()
    files, warnings = outputs(arguments.conservar_citas)
    for path, content in files.items():
        if arguments.comprobar:
            if path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"desactualizado: {path.relative_to(ROOT)}")
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    for party, identifiers in warnings.items():
        print(f"{party}: citas con cifras sin magnitud ({len(identifiers)}): {' '.join(identifiers)}")
    print("comprobado" if arguments.comprobar else "construido")


if __name__ == "__main__":
    main()
