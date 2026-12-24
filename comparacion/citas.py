"""Comprueba que cada cita literal esta en la pagina indicada del PDF archivado.

Usa `pdftotext` (poppler). La normalizacion solo deshace efectos de maquetacion:
ligaduras, guiones de corte de linea y espacios. No ignora palabras ni cifras.
Una cita que falla debe revisarse contra el PDF; no se relaja la comparacion.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import unicodedata
from collections.abc import Mapping, Sequence
from pathlib import Path

from nucleo_contable.schema import MissingValueError, ValidationError

ROOT = Path(__file__).resolve().parents[1]


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).replace("­", "")
    # Palabra cortada al final de linea: "inver-\nsion" -> "inversion".
    text = re.sub(r"(?<=[^\W\d_])-[ \t]*(?:\r?\n[ \t]*)+(?=[a-záéíóúüñ])", "", text)
    # Lo mismo en titulares en mayusculas: "ESPA-\nÑA" -> "ESPAÑA".
    text = re.sub(r"(?<=[A-ZÁÉÍÓÚÜÑ])-[ \t]*\r?\n[ \t]*(?=[A-ZÁÉÍÓÚÜÑ])", "", text)
    return " ".join(text.split())


def quote_on_page(page_text: str, quote: str) -> bool:
    wanted = normalise(quote)
    return bool(wanted) and wanted in normalise(page_text)


def pdf_pages(path: Path, *opciones: str) -> list[str]:
    tool = shutil.which("pdftotext")
    if tool is None:
        raise MissingValueError("pdftotext no esta disponible: las citas quedan sin verificar")
    raw = subprocess.run([tool, "-enc", "UTF-8", *opciones, str(path), "-"], capture_output=True, check=True).stdout
    pages = raw.decode("utf-8").split("\f")
    return pages[:-1] if pages and not pages[-1].strip() else pages


def failed_quotes(measures: Sequence[Mapping], pages_by_document: Mapping[str, Sequence[str]]) -> list[str]:
    """policy_id de las medidas de programa cuya cita no esta en su pagina."""
    failures = []
    for measure in measures:
        if measure["tipo_evidencia"] != "programa":
            continue
        source = measure["fuente"]
        pages = pages_by_document.get(source["documento_id"])
        if pages is None:
            raise ValidationError(f"sin texto del documento {source['documento_id']!r}")
        number = source["pagina_pdf"]
        if not 1 <= number <= len(pages) or not quote_on_page(pages[number - 1], source["texto_literal"]):
            failures.append(measure["policy_id"])
    return failures
