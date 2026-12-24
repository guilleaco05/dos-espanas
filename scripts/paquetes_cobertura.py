"""Informe de cobertura y matriz de canales de paquetes_v1 (protocolo 1.3, apartado 7). No simula.

Uso: python -B scripts/paquetes_cobertura.py [--comprobar]
"""

from __future__ import annotations

import csv
import io
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "politicas" / "paquetes_v1"
FAMILIAS = ("pib_y_demanda", "empleo_y_salarios", "precios", "cuentas_publicas", "sector_exterior")
ALL, SOME = "canal_plausible", "desconocido"

#: grupo -> (familias con canal plausible, justificación). El resto de familias queda como desconocido.
GRUPOS = {
    "palanca_sin_cifra": (FAMILIAS, "Impuesto, cotización o gasto con palanca: mueve demanda, cuentas y precios."),
    "palanca_indeterminada": (FAMILIAS, "Gasto mixto o impuesto sin identificar: mueve demanda y cuentas."),
    "transferencias": (FAMILIAS, "Transferencias y prestaciones: renta de los hogares y gasto público."),
    "laboral": (("pib_y_demanda", "empleo_y_salarios", "precios"), "Regulación laboral y salarios: coste y oferta de trabajo."),
    "vivienda_energia": (("pib_y_demanda", "precios"), "Vivienda o energía: precios e inversión."),
    "pensiones_cotizaciones": (("pib_y_demanda", "cuentas_publicas"), "Reglas de pensiones: gasto y renta."),
    "resto_sin_palanca": ((), "Regulación, marco, operaciones financieras o actuación exterior sin mecanismo identificado."),
    "declaracion": ((), "Declaración sin instrumento."),
    "base_supuesta": (("pib_y_demanda", "cuentas_publicas"),
                      "La base ya supone el IRPF deflactado en las dos economías: la propuesta no puede diferenciarlas."),
}


def measures(party: str) -> list[tuple[str, dict]]:
    profile = json.loads((ROOT / "politicas" / "perfiles" / f"{party}.json").read_text(encoding="utf-8"))
    return [(area, m) for area, block in profile["areas"].items() for m in block["medidas"]]


def blocks() -> dict[str, str]:
    """policy_id -> bloque que falta, según la tabla de la comparación documental."""
    path = ROOT / "politicas" / "comparacion_documental_v1" / "requieren_ampliar_motor.csv"
    with path.open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    return {r["policy_id"]: r["palanca_que_falta"] for r in rows}


#: Están en el área de cotizaciones pero no cambian un tipo ni una base que la palanca mueva (DISENO_COTIZACIONES §6).
SIN_PALANCA_COTIZACION = ("pp-114c", "psoe-116")


def group(area: str, measure: dict, block: str) -> str:
    if measure["policy_id"] == "pp-178":
        return "base_supuesta"
    state = measure["representabilidad"]["estado_protocolo"]
    if measure["policy_id"] in SIN_PALANCA_COTIZACION:
        return "pensiones_cotizaciones"
    if area == "cotizaciones":  # 1.3: hay palanca, falta la cifra
        return "palanca_sin_cifra"
    if state == "excluida_sin_cifra":
        return "palanca_sin_cifra" if measure["instrumento"]["motor"] != "ninguno" else "palanca_indeterminada"
    if state is None:
        return "declaracion"
    low = block.lower()
    if "transferencias" in low:
        return "transferencias"
    if "laboral" in low or "salario" in low:
        return "laboral"
    if "vivienda" in low or "energ" in low:
        return "vivienda_energia"
    if "pensiones" in low or "cotizaciones" in low:
        return "pensiones_cotizaciones"
    return "resto_sin_palanca"


def state_13(area: str, measure: dict, included: dict) -> str:
    if measure["policy_id"] in included:
        return included[measure["policy_id"]]["representabilidad"]
    if area == "cotizaciones" and measure["policy_id"] not in SIN_PALANCA_COTIZACION:
        return "excluida_sin_cifra"
    return measure["representabilidad"]["estado_protocolo"] or "declaracion"


def build() -> dict[str, str]:
    packages = json.loads((FOLDER / "paquetes.json").read_text(encoding="utf-8"))["paquetes"]
    missing = blocks()
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["partido", "policy_id", "area", "estado_1_3", "grupo", "canal", *FAMILIAS, "justificacion"])
    report = ["# Informe de cobertura de paquetes_v1", "",
              "Generado por `scripts/paquetes_cobertura.py`. **No editar a mano.** Sin simulaciones. Los recuentos no",
              "miden importancia. «Parcial» solo cuenta en el paquete de sensibilidad: **el paquete central no representa",
              "ninguna medida de ninguno de los dos**."]
    tables, silent = {}, {}
    for party in ("psoe", "pp"):
        included = {c["ficha"]: c for c in packages[party]["sensibilidad"]}
        counts, costless = Counter(), Counter()
        for area, m in measures(party):
            state = state_13(area, m, included)
            counts[area, state] += 1
            if not m["costes"] and m["policy_id"] not in included:
                costless[area] += 1
            kind = "parcial_resto" if m["policy_id"] in included else group(area, m, missing.get(m["policy_id"], ""))
            if kind == "parcial_resto":
                plausible, reason = FAMILIAS, "Parte excluida de una medida parcial."
            else:
                plausible, reason = GRUPOS[kind]
            marks = [ALL if f in plausible else SOME for f in FAMILIAS]
            writer.writerow([party, m["policy_id"], area, state, kind, ALL if plausible else SOME, *marks, reason])
        tables[party], silent[party] = counts, costless

    states = sorted({s for counts in tables.values() for _, s in counts})
    areas = sorted({a for counts in tables.values() for a, _ in counts})
    report += ["", "## 1. Fichas por estado", "", "| Estado | PSOE | PP |", "|---|---|---|"]
    for state in states:
        report.append(f"| {state} | " + " | ".join(
            str(sum(n for (_, s), n in tables[p].items() if s == state)) for p in ("psoe", "pp")) + " |")
    report += ["", "## 2. Por área: fichas (de ellas, sin coste registrado)", "", "| Área | PSOE | PP |", "|---|---|---|"]
    for area in areas:
        report.append(f"| {area} | " + " | ".join(
            f"{sum(n for (a, _), n in tables[p].items() if a == area)} ({silent[p][area]})" for p in ("psoe", "pp")) + " |")
    report += [
        "", "## 3. Balance de financiación (paquete de sensibilidad)", "",
        "| | PSOE | PP |", "|---|---|---|",
        "| Coste representado | 1.629 millones de gasto, 2027-2031 (`psoe-032`) | 1.703 millones al año de ingreso menos (`pp-180`) |",
        "| Financiación representada | 0 | 0 |",
        "| Saldo representado sin financiación identificada | el coste entero | el coste entero |",
        "| Importes E4 registrados y excluidos | 7 fichas (no se suman: ver la comparación documental) | ninguno |",
        "| Medidas resueltas con E5 | 0 | 0 |", "",
        "El paquete central no tiene coste ni financiación representados. Este saldo **no es** el saldo de ningún programa.",
        "", "## 4. Anexo de promesas fuera de la ventana de B1", "",
        "Ninguna promesa representada queda fuera: `psoe-032` promete 1.629 millones en cuatro años. El calendario del",
        "plan ministerial, que es el que se ejecuta, pone 205 de ellos en 2031, y B1 no los ejecuta; la batería repite",
        "con los 1.629 repartidos en 2027-2030.",
        "", "`pp-180` no tiene fecha final: en B1 se ejecuta hasta 2030 (lectura temporal) o sigue (permanente).",
        "", "## 5. Matriz de canales", "",
        "Detalle por medida en `matriz_canales.csv`. Toda ficha no representada, y la parte excluida de las parciales,",
        "tiene canal `canal_plausible` o `desconocido` hacia algún indicador. Ninguna se marca `sin_canal_identificado`:",
        "en caso de duda el protocolo manda `desconocido`. **Consecuencia:** ningún indicador puede pasar de",
        "«No concluyente por cobertura».", ""]
    return {"matriz_canales.csv": out.getvalue(), "informe_cobertura.md": "\n".join(report)}


def main() -> int:
    check = "--comprobar" in sys.argv[1:]
    for name, content in build().items():
        path = FOLDER / name
        if check:
            if path.read_text(encoding="utf-8") != content:
                print(f"difiere: {name}")
                return 1
        else:
            path.write_text(content, encoding="utf-8")
    print("comprobado" if check else "generado")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
