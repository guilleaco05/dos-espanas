"""Genera docs/CATALOGO_POLITICAS.md desde politicas/catalogo_v1.json.

Uso (desde la raiz): python scripts/catalogo_documenta.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "politicas" / "catalogo_v1.json"
TARGET = ROOT / "docs" / "CATALOGO_POLITICAS.md"
LABELS = {"simulable": "Simulable", "parcial": "Parcial", "requiere_desarrollo": "Requiere desarrollo"}
FIELDS = (
    ("variable", "Variable"), ("unidad", "Unidad"), ("valor_referencia", "Referencia"),
    ("rango_permitido", "Rango permitido"), ("mecanismo", "Mecanismo"), ("coste_fiscal", "Coste fiscal"),
    ("retardo", "Retardo"), ("efectos_secundarios", "Efectos secundarios modelados"),
    ("nivel_evidencia", "Evidencia"), ("no_modelado", "No modelado"),
)


def text(key: str, value) -> str:
    if value is None:
        return "No definido"
    if key == "rango_permitido" and all(isinstance(v, (int, float)) for v in value):
        return f"{value[0]:g} a {value[1]:g}".replace(".", ",")
    if isinstance(value, list):
        return "; ".join(value) if value else "Ninguno en el modelo"
    return str(value)


def render(catalog: dict) -> str:
    areas = {a["id"]: a["nombre"] for a in catalog["areas"]}
    lines = [
        "# Catálogo de políticas", "",
        f"Generado desde `politicas/catalogo_v1.json` (motor {catalog['version_motor']}, "
        f"{catalog['parametros_citados']}). No editar a mano.", "",
        "Los coeficientes citados son hipótesis salvo que se indique otra cosa. «No definido» no significa cero. "
        "Ningún valor pertenece a un partido.", "",
        "## Disponibilidad", "",
        "- **Simulable:** instrumento del motor, distinto por país y por año (2027–2046).",
        "- **Parcial:** el motor responde, pero no como palanca por país y año.",
        "- **Requiere desarrollo:** no hay mecanismo de política.", "",
        "| Área | Medida | Disponibilidad | Por país y año |", "|---|---|---|---|",
    ]
    lines += [f"| {areas[m['area']]} | {m['nombre']} | {LABELS[m['disponibilidad']]} | "
              f"{'Sí' if m['por_pais_y_anio'] else 'No'} |" for m in catalog["medidas"]]
    lines += ["", "## Fichas"]
    for measure in catalog["medidas"]:
        lines += ["", f"### {measure['nombre']}", "",
                  f"{areas[measure['area']]} · **{LABELS[measure['disponibilidad']]}** · `{measure['id']}`", ""]
        lines += [f"- **{title}:** {text(key, measure[key])}" for key, title in FIELDS]
    return "\n".join(lines) + "\n"


def main() -> None:
    TARGET.write_text(render(json.loads(SOURCE.read_text(encoding="utf-8"))), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
