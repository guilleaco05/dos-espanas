"""Divide cada programa archivado en sus puntos numerados.

Las citas de las fichas se cortan de estos puntos: no se transcriben a mano. La
division es especifica de la maquetacion de cada PDF; las reglas de extraccion y
clasificacion son las mismas para los dos (politicas/extraccion_v1/CRITERIOS.md).

Falla si un numero esperado no aparece: asi ningun punto puede perderse sin aviso.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from nucleo_contable.schema import ValidationError

from .citas import normalise


@dataclass(frozen=True)
class Point:
    number: int
    text: str  # normalizado, sin el numero inicial
    pages: tuple[int, ...]  # paginas del PDF que ocupa
    heading: str


@dataclass(frozen=True)
class Layout:
    total: int
    unpublished: tuple[int, ...]
    #: Lineas que cierran un punto (titulos de apartado): exactas o por prefijo.
    exact_headings: tuple[str, ...]
    prefix_headings: tuple[str, ...]
    heading_pattern: str | None
    #: Cadenas que pdftotext intercala sin ser texto del programa, por pagina.
    artefacts: Mapping[int, tuple[str, ...]]
    #: Puntos cuyo numero la maquetacion descoloca: se localizan por su inicio.
    anchors: Mapping[int, str]


PSOE = Layout(
    total=500,
    unpublished=(),
    exact_headings=(
        "Pensiones", "Trabajo digno", "Fiscalidad justa", "Formación Profesional", "Universidad",
        "Infancia, adolescencia y familias", "Derechos de las personas con discapacidad", "Economía verde",
        "Resiliencia climática", "Movilidad sostenible", "Liderazgo climático", "Juventud",
    ),
    prefix_headings=(
        "Compromisos", "Hacia una transformación del modelo productivo", "Ciencia e innovación para mejorar", "Una IA y una digitalización al servicio",
        "Hacia unas infraestructuras", "Hacia un consumo justo", "Una política ambiciosa",
        "Recursos públicos históricos", "Consolidar CASA 47 como", "Tercer sector social",
        "Modernización del sector de la construcción", "Construcción y rehabilitación al servicio",
        "Más ayudas, estabilidad", "Freno a la especulación", "En la compra de vivienda",
        "Según los usos de la vivienda", "Incentivar el uso residencial de la vivienda frente",
        "Revertir las zonas declaradas", "Transparencia y mejora de la información", "Escudo social que proteja",
        "Un país que protege", "Coste de vida y poder", "Un Estado de bienestar fuerte",
        "Senda y responsabilidad fiscal", "La sanidad pública, la gran", "La educación pública:",
        "Deporte, fuente de bienestar", "Un Estado de bienestar para todos", "Sistema de dependencia, cuidados",
        "Nueva longevidad", "Financiación territorial justa", "Un país que combate",
        "Economía circular para reducir", "Agua garantizada en cantidad", "Territorio vivo y sostenible",
        "Un mundo rural conectado", "Proteger la biodiversidad, cuidar", "Protección y bienestar animal",
        "La fuerza de la gente", "Mismo trabajo, mismo salario", "Más corresponsabilidad y más tiempo",
        "Más salud, más libertad", "El negacionismo mata", "Iguales también en la red",
        "Igualdad en las instituciones", "Calidad democrática", "Reforzar la Constitución y el ordenamiento",
        "Un Estado autonómico que funciona", "Impulsar una política migratoria regular",
        "Fomentar la diversidad, luchar", "Una tecnología al servicio",
        "Proteger a la infancia y la juventud en los entornos", "Derechos en la era", "Democracia frente a los",
        "Seguir liderando los derechos", "Proteger la memoria democrática", "Fomentar una seguridad ciudadana",
        "Impulsar una justicia de calidad", "Alcanzar una administración", "Ampliar la democracia, transparencia",
        "Impulsar la cultura, un bien", "España en Europa y en el mundo",
        "Defender el multilateralismo y la reforma", "Defender la paz, la seguridad", "Ampliar nuestras alianzas",
        "Avanzar hacia una Unión Europea más", "España, potencia cultural", "Garantizar la igualdad de derechos de los",
        "Una defensa moderna",
    ),
    heading_pattern=None,
    artefacts={49: ("11336 . 11337 .", "138."), 59: ("22117 .", "218. 219.")},
    anchors={
        136: "Acabar con las listas de espera", 137: "Desplegar el Plan Sonríe",
        138: "Limitar la privatización de la sanidad", 217: "Impulsar un Pacto de Estado por los derechos de las",
        218: "Desplegar una Estrategia Nacional para la Nueva Longevidad",
        219: "Promover la autonomía y la permanencia digna en el hogar",
    },
)

PP = Layout(
    total=249,
    unpublished=(83, 109, 132, 164, 167, 173, 200, 210),
    exact_headings=(
        "Permanezca", "Reconstruiremos el pacto territorial", "Reconstruiremos el pacto entre generaciones",
        "Fortaleceremos el pacto entre personas", "EL CAMBIO NECESARIO",
    ),
    prefix_headings=(),
    heading_pattern=r"^(\d\.\d{1,2} [A-ZÁÉÍÓÚÑ¿]|0\d [A-ZÁÉÍÓÚÑ])",
    artefacts={},
    anchors={},
)

LAYOUTS = {"psoe_programa_29n2026": PSOE, "pp_programa_2026": PP}


def body(page_text: str, artefacts: Sequence[str] = ()) -> str:
    """Texto de la pagina sin las lineas que solo llevan el numero de pagina."""
    lines = page_text.replace("\r\n", "\n").strip().split("\n")
    while lines and (not lines[0].strip() or lines[0].strip().isdigit()):
        lines.pop(0)
    while lines and (not lines[-1].strip() or lines[-1].strip().isdigit()):
        lines.pop()
    text = "\n".join(lines)
    for item in artefacts:
        if item not in text:
            raise ValidationError(f"artefacto no encontrado: {item!r}")
        text = text.replace(item, "", 1)
    return text


def clean_pages(pages: Sequence[str], layout: Layout) -> list[str]:
    return [body(page, layout.artefacts.get(number, ())) for number, page in enumerate(pages, 1)]


def quote_spans(clean: Sequence[str], page: int, quote: str) -> bool:
    """La cita empieza en `page` y esta entera en ella o continua en la siguiente."""
    wanted = normalise(quote)
    first = normalise(clean[page - 1])
    if not wanted:
        return False
    if wanted in first:
        return True
    if page >= len(clean):
        return False
    position = normalise(clean[page - 1] + "\n" + clean[page]).find(wanted)
    return 0 <= position < len(first)


def _is_heading(line: str, layout: Layout) -> bool:
    stripped = line.strip()
    return (stripped in layout.exact_headings
            or any(stripped.startswith(h) for h in layout.prefix_headings)
            or bool(layout.heading_pattern and re.match(layout.heading_pattern, stripped)))


def _decorated(token: str, number: int) -> bool:
    """El PSOE superpone el numero grande y el pequeno: 130 sale como '11300'."""
    wanted = str(number)
    if token == wanted:
        return True
    if len(token) <= len(wanted) or set(token) - set(wanted):
        return False
    position = 0
    for digit in token:
        if position < len(wanted) and digit == wanted[position]:
            position += 1
    return position == len(wanted)


def _find_start(text: str, number: int, after: int, layout: Layout, document: str) -> tuple[int, int]:
    """(inicio del marcador, inicio del contenido) del punto `number`."""
    if number in layout.anchors:
        position = text.find(layout.anchors[number], after)
        if position < 0:
            raise ValidationError(f"{document}: no se encuentra el punto {number}")
        return position, position
    if layout is PSOE:
        pattern = re.compile(r"(?<![\w,.])(\d(?:[\d ]{0,6}\d)?) ?\.[ \t\n]*(?=[A-ZÁÉÍÓÚÑ¿«“])")
        for match in pattern.finditer(text, after):
            if _decorated(match.group(1).replace(" ", ""), number):
                return match.start(), match.end()
    else:
        pattern = re.compile(rf"(?m)^{number}(?=[ \t\n])[ \t\n]*(?=[A-ZÁÉÍÓÚÑ¿«]{{1,}}[ A-ZÁÉÍÓÚÑ,.:¿?«»\-])")
        match = pattern.search(text, after)
        if match:
            return match.start(), match.end()
    raise ValidationError(f"{document}: no se encuentra el punto {number}")


def split_points(pages: Sequence[str], document: str, artefactos: bool = True) -> dict[int, Point]:
    layout = LAYOUTS[document]
    clean = clean_pages(pages, layout) if artefactos else [body(page) for page in pages]
    offsets, chunks, length = [], [], 0
    for page in clean:
        offsets.append(length)
        chunks.append(page + "\n")
        length += len(page) + 1
    text = "".join(chunks)

    headings, position = [], 0
    first_body = offsets[11] if layout is PP else offsets[13]
    for line in text.split("\n"):
        if position >= first_body - 1 and _is_heading(line, layout) and not line.startswith(("Compromisos", "Permanezca")):
            headings.append((position, line.strip()))
        position += len(line) + 1

    # La portadilla y el indice repiten numeros de apartado: se empieza tras ellos.
    cursor = first_body
    starts: list[tuple[int, int, int]] = []
    for number in range(1, layout.total + 1):
        if number in layout.unpublished:
            continue
        marker, content = _find_start(text, number, cursor, layout, document)
        starts.append((number, marker, content))
        cursor = content + 1

    def page_of(offset: int) -> int:
        return max(i for i, start in enumerate(offsets, 1) if start <= offset)

    unpublished_lines = {str(n) for n in layout.unpublished}
    points = {}
    for index, (number, _, content) in enumerate(starts):
        limit = starts[index + 1][1] if index + 1 < len(starts) else len(text)
        end, position = limit, content
        for line_number, line in enumerate(text[content:limit].split("\n")):
            if line_number and (_is_heading(line, layout) or line.strip() in unpublished_lines):
                end = position
                break
            position += len(line) + 1
        raw = text[content:end].rstrip()
        # Titulos de portadilla que quedan entre apartados.
        heading = next((h for at, h in reversed(headings) if at < content), "")
        points[number] = Point(number, normalise(raw),
                               tuple(range(page_of(content), page_of(content + len(raw) - 1) + 1)), heading)
    return points


def segment(point: Point, start: str | None, end: str | None) -> str:
    """Fragmento literal de un punto compuesto, delimitado por su principio y su final."""
    text = point.text
    first = 0
    if start:
        first = text.find(normalise(start))
        if first < 0:
            raise ValidationError(f"punto {point.number}: no contiene el inicio {start!r}")
    last = len(text)
    if end:
        position = text.find(normalise(end), first)
        if position < 0:
            raise ValidationError(f"punto {point.number}: no contiene el final {end!r}")
        last = position + len(normalise(end))
    return text[first:last].strip()


def page_of_quote(clean: Sequence[str], candidates: Sequence[int], quote: str) -> int:
    for page in candidates:
        if quote_spans(clean, page, quote):
            return page
    raise ValidationError(f"cita no localizada en las paginas {list(candidates)}: {quote[:70]!r}")
