"""Comparacion DOCUMENTAL de los dos perfiles. No simula, no puntua y no ordena partidos.

Solo se genera cuando los dos programas estan extraidos por completo: con uno a
medias, todo lo del otro apareceria como "diferente".

"Sin evaluar" no es "sin coste", "sin financiacion" ni "no representable".
Que una medida sea comun es un juicio documental que se registra con su
justificacion en politicas/equivalencias_v1.json; no se deduce del texto.
"""

from __future__ import annotations

import csv
import io
from collections import Counter
from collections.abc import Mapping

from nucleo_contable.schema import MissingValueError, ValidationError

from .perfiles import protocol_class

PARTIES = ("pp", "psoe")
NOT_EVALUATED = "sin_evaluar"
EQUIVALENCE_KEYS = ("id", "policy_ids", "justificacion")
COLUMNS = ("partido", "area", "policy_id", "titulo", "pagina_pdf", "apartado", "clase", "comparacion",
           "grupo_comun", "cuantificada", "coste", "financiacion", "representabilidad",
           "requiere_ampliar_motor")


def require_complete(profiles: Mapping[str, Mapping]) -> None:
    if set(profiles) != set(PARTIES):
        raise MissingValueError("hacen falta exactamente los dos perfiles")
    pending = sorted(f"{party}.{area}" for party, profile in profiles.items()
                     for area, content in profile["areas"].items() if content["estado"] != "revisada")
    if pending:
        raise MissingValueError(f"extraccion incompleta ({len(pending)} areas sin revisar): {pending[:4]}")


def _common_groups(equivalences: Mapping, owners: Mapping[str, str]) -> dict[str, str]:
    if equivalences.get("estado") != "revisada":
        raise MissingValueError("las equivalencias no estan revisadas: no se puede decir que algo es diferente")
    result: dict[str, str] = {}
    for group in equivalences["grupos"]:
        if set(group) != set(EQUIVALENCE_KEYS) or not str(group["justificacion"]).strip():
            raise ValidationError(f"grupo {group.get('id')!r}: claves o justificacion incorrectas")
        if set(group["policy_ids"]) != set(PARTIES) or not all(group["policy_ids"].values()):
            raise ValidationError(f"grupo {group['id']!r}: una medida comun necesita a los dos partidos")
        for party, identifiers in group["policy_ids"].items():
            for identifier in identifiers:
                if owners.get(identifier) != party or identifier in result:
                    raise ValidationError(f"grupo {group['id']!r}: {identifier!r} no es de {party} o esta repetida")
                result[identifier] = group["id"]
    return result


def table(profiles: Mapping[str, Mapping], equivalences: Mapping) -> list[dict]:
    require_complete(profiles)
    measures = [(party, area, m) for party in PARTIES for area, content in profiles[party]["areas"].items()
                for m in content["medidas"]]
    owners = {m["policy_id"]: party for party, _, m in measures}
    if len(owners) != len(measures):
        raise ValidationError("policy_id repetido entre areas o partidos")
    groups = _common_groups(equivalences, owners)
    rows = []
    for party, area, measure in measures:
        quantification = measure["cuantificacion"]
        level = measure["representabilidad"]["nivel"]
        state = measure["financiacion"]["estado"]
        group = groups.get(measure["policy_id"])
        rows.append({
            "partido": party, "area": area, "policy_id": measure["policy_id"], "titulo": measure["titulo"],
            "pagina_pdf": measure["fuente"]["pagina_pdf"], "apartado": measure["fuente"]["apartado"],
            "clase": protocol_class(measure), "comparacion": "comun" if group else "sin_equivalente_identificado",
            "grupo_comun": group or "",
            "cuantificada": "no" if quantification is None else quantification["uso"],
            "coste": "con_coste" if measure["costes"] else "sin_coste_registrado",
            "financiacion": NOT_EVALUATED if state is None else state,
            "representabilidad": NOT_EVALUATED if level is None else level,
            "requiere_ampliar_motor": "si" if measure["representabilidad"]["estado_protocolo"] == "excluida_motor"
                                      else NOT_EVALUATED if level is None else "no"})
    return rows


def engine_gaps(rows: list[dict]) -> list[dict]:
    """Medidas sin palanca. Incluye las parciales: parte de ellas queda fuera."""
    return [r for r in rows if r["requiere_ampliar_motor"] == "si" or r["representabilidad"] == "parcial"]


def counts(rows: list[dict], column: str) -> dict[str, dict[str, int]]:
    """Recuentos por partido. No miden importancia ni cobertura monetaria."""
    if column not in COLUMNS:
        raise ValidationError(f"columna desconocida: {column!r}")
    return {party: dict(sorted(Counter(r[column] for r in rows if r["partido"] == party).items()))
            for party in PARTIES}


def render_csv(rows: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(COLUMNS), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()
