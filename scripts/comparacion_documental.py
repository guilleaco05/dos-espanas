"""Genera la comparacion documental a partir de los perfiles y las equivalencias.

No simula, no puntua y no ordena. Los recuentos dependen de la forma de dividir
cada programa y no miden importancia ni gasto.
Uso: python -B scripts/comparacion_documental.py [--comprobar]
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from comparacion import documental, perfiles  # noqa: E402

OUTPUT = ROOT / "politicas" / "comparacion_documental_v1"
PARTIES = ("psoe", "pp")
NAMES = {"psoe": "PSOE", "pp": "PP"}
LEVER_ORDER = ("iva", "irpf", "is", "g", "ig")


def representability_group(measure: dict) -> str:
    """Cuatro grupos de lectura sobre los estados del protocolo."""
    state = measure["representabilidad"]["estado_protocolo"]
    if state is None:
        return "declaracion"
    if state == "excluida_motor":
        return "requiere_ampliar_motor"
    if state == "excluida_sin_cifra":
        return "palanca_sin_cifra" if measure["instrumento"]["motor"] != "ninguno" else "palanca_indeterminada"
    return state


def _table(header: list[str], rows: list[list]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return lines + ["| " + " | ".join(str(x) for x in row) + " |" for row in rows]


def build() -> dict[str, str]:
    profiles = perfiles.load_profiles()
    equivalences = json.loads((ROOT / "politicas" / "equivalencias_v1.json").read_text(encoding="utf-8"))
    rows = documental.table(profiles, equivalences)
    catalog = json.loads(perfiles.CATALOG.read_text(encoding="utf-8"))
    area_names = {a["id"]: a["nombre"] for a in catalog["areas"]}
    measures = {p: [(a, m) for a, c in profiles[p]["areas"].items() for m in c["medidas"]] for p in PARTIES}
    by_id = {m["policy_id"]: m for p in PARTIES for _, m in measures[p]}
    with (ROOT / "politicas" / "extraccion_v1" / "inventario.csv").open(encoding="utf-8", newline="") as handle:
        inventory = list(csv.DictReader(handle))

    out = ["# Anexo generado: cobertura de la comparación documental", "",
           "Generado por `scripts/comparacion_documental.py`. **No editar a mano.** Sin simulaciones ni puntuaciones. "
           "Los recuentos dependen de cómo se divide cada programa y **no miden importancia, coste ni cobertura "
           "monetaria**. Segunda revisión hecha el 24-12-2026, no independiente.", ""]

    out += ["## 1. Puntos de cada programa", ""]
    destinations = ("ficha", "fuera_de_areas", "repetida", "no_publicada")
    counted = {p: Counter(r["destino"] for r in inventory if r["partido"] == p and r["punto"].isdigit())
               for p in PARTIES}
    out += _table(["Destino de los puntos numerados", *NAMES.values()],
                  [[d, *(counted[p][d] for p in PARTIES)] for d in destinations]
                  + [["Total", *(sum(counted[p].values()) for p in PARTIES)]])

    def tally(title: str, key, labels: list[str]) -> None:
        nonlocal out
        values = {p: Counter(key(a, m) for a, m in measures[p]) for p in PARTIES}
        out += ["", f"## {title}", ""]
        out += _table(["", *NAMES.values()], [[x, *(values[p][x] for p in PARTIES)] for x in labels]
                      + [["Total", *(len(measures[p]) for p in PARTIES)]])

    tally("2. Clase (protocolo, apartado 2)", lambda a, m: perfiles.protocol_class(m), ["C1", "C2", "C3", "C4"])
    tally("3. Representabilidad", lambda a, m: representability_group(m),
          ["representada", "parcial", "palanca_sin_cifra", "palanca_indeterminada", "requiere_ampliar_motor",
           "declaracion"])
    tally("4. Financiación asociada a la medida", lambda a, m: m["financiacion"]["estado_protocolo"],
          ["identificada_representada", "identificada_no_representable", "declarada_sin_cuantificar",
           "no_especificada"])
    tally("5. Coste registrado", lambda a, m: "con coste E4 (cifra del partido)" if m["costes"] else "sin coste",
          ["con coste E4 (cifra del partido)", "sin coste"])
    tally("6. Duración", lambda a, m: m["duracion"]["persistencia"],
          ["permanente", "temporal", "ligada_a_mandato", "no_determinada"])

    out += ["", "## 7. Por área", "",
            "Fichas (de ellas, con palanca del motor identificada pero sin cifra).", ""]
    area_rows = []
    for area in perfiles.catalog_areas():
        cells = []
        for party in PARTIES:
            inside = [m for a, m in measures[party] if a == area]
            lever = sum(representability_group(m) == "palanca_sin_cifra" for m in inside)
            cells.append(f"{len(inside)} ({lever})" if inside else "no_especificado")
        area_rows.append([area_names[area], *cells])
    out += _table(["Área", *NAMES.values()], area_rows)

    out += ["", "## 8. Con palanca en el motor, pendientes de una cifra utilizable", ""]
    lever_rows = []
    for lever in LEVER_ORDER:
        cells = [" ".join(m["policy_id"].split("-", 1)[1] for _, m in measures[p]
                          if representability_group(m) == "palanca_sin_cifra" and m["instrumento"]["motor"] == lever)
                 or "ninguna" for p in PARTIES]
        lever_rows.append([f"`{lever}`", *cells])
    out += _table(["Instrumento", *NAMES.values()], lever_rows)

    out += ["", "## 9. Palancas que faltan", "",
            "Una fila por bloque que habría que añadir. Añadirlo no basta: además haría falta una cifra utilizable "
            "y un mecanismo documentado.", ""]
    gaps: dict[str, dict[str, int]] = {}
    for party in PARTIES:
        for _, m in measures[party]:
            if representability_group(m) == "requiere_ampliar_motor":
                gaps.setdefault(m["instrumento"]["descripcion"], Counter())[party] += 1
    out += _table(["Bloque o palanca", *NAMES.values()],
                  [[k, *(v[p] for p in PARTIES)] for k, v in sorted(gaps.items(), key=lambda x: -sum(x[1].values()))])

    out += ["", "## 10. Cifras de coste registradas", "",
            "Todas son E4, de naturaleza no declarada, y **ninguna es utilizable** como efecto incremental. "
            "No se suman.", ""]
    cost_rows = [[m["policy_id"], f"{c['importe']} {c['unidad']}", c["base_comparacion"]]
                 for p in PARTIES for _, m in measures[p] for c in m["costes"]]
    out += _table(["Ficha", "Importe", "Por qué no se cuantifica"], cost_rows)
    if not any(m["costes"] for _, m in measures["pp"]):
        out += ["", "Las fichas del PP no registran ningún coste: sus cifras en euros son importes movilizados con el "
                    "sector privado, límites individuales o umbrales (apartado 6 de los criterios)."]

    out += ["", "## 11. Medidas comunes", "",
            f"{len(equivalences['grupos'])} grupos. «Común» no implica igual diseño, magnitud ni efecto.", ""]
    out += _table(["Grupo", "PSOE", "PP", "Justificación"],
                  [[g["id"], " ".join(g["policy_ids"]["psoe"]), " ".join(g["policy_ids"]["pp"]), g["justificacion"]]
                   for g in equivalences["grupos"]])
    common = documental.counts(rows, "comparacion")
    out += ["", "Fichas en algún grupo: " + "; ".join(
        f"{NAMES[p]} {common[p].get('comun', 0)} de {len(measures[p])}" for p in PARTIES)
        + ". «Sin equivalente identificado» no significa que el otro partido se oponga."]

    gap_rows = [{**r, "palanca_que_falta": by_id[r["policy_id"]]["instrumento"]["descripcion"]}
                for r in documental.engine_gaps(rows)]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=[*documental.COLUMNS, "palanca_que_falta"], lineterminator="\n")
    writer.writeheader()
    writer.writerows(gap_rows)
    return {"tabla.csv": documental.render_csv(rows), "requieren_ampliar_motor.csv": buffer.getvalue(),
            "cobertura.md": "\n".join(out) + "\n"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comprobar", action="store_true")
    arguments = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, content in build().items():
        path = OUTPUT / name
        if arguments.comprobar:
            if path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"desactualizado: {name}")
        else:
            path.write_text(content, encoding="utf-8", newline="\n")
    print("comprobado" if arguments.comprobar else "generado")


if __name__ == "__main__":
    main()
