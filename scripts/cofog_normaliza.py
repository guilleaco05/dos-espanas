"""Peso de consumo e inversion publica de cada partida de gasto (docs/DATOS_COFOG.md)."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "cofog_v1" / "eurostat"
SALIDA = ROOT / "data" / "processed" / "cofog_v1" / "composicion.json"
CONSUMO, INVERSION = ("D1", "P2", "D632"), ("P5",)
I_MAS_D = ("GF0104", "GF0105", "GF0204", "GF0305", "GF0408", "GF0505", "GF0605", "GF0705", "GF0805",
           "GF0907", "GF1008")
#: partida -> funciones que suman y que restan
PARTIDAS = {
    "defensa": (("GF02",), ("GF0204",)),
    "sanidad": (("GF07",), ("GF0705",)),
    "educacion": (("GF09",), ("GF0907",)),
    "i_mas_d": (I_MAS_D, ()),
}
#: `otras` es el total menos las cuatro anteriores.
N_ANIOS = 3


def fichero(operacion: str) -> Path:
    return RAW / f"eurostat_gov_10a_exp_ES_S13_{operacion}_MIO_EUR.json"


def leer(operacion: str) -> dict[tuple[str, str], float]:
    """(funcion, anio) -> millones. Un hueco no aparece: nunca vale 0."""
    data = json.loads(fichero(operacion).read_text(encoding="utf-8"))
    ids, size = data["id"], data["size"]
    funciones = data["dimension"]["cofog99"]["category"]["index"]
    anios = data["dimension"]["time"]["category"]["index"]
    salida = {}
    for funcion, i in funciones.items():
        for anio, j in anios.items():
            posicion = 0
            for dimension, largo in zip(ids, size):
                posicion = posicion * largo + {"cofog99": i, "time": j}.get(dimension, 0)
            valor = data["value"].get(str(posicion))
            if valor is not None:
                salida[funcion, anio] = float(valor)
    return salida


def pib() -> dict[str, float]:
    with (ROOT / "data" / "processed" / "core_v2" / "core_annual_wide.csv").open(encoding="utf-8") as handle:
        return {r["year"]: float(r["gdp_nominal_meur"]) for r in csv.DictReader(handle) if r["gdp_nominal_meur"]}


def construir() -> dict:
    datos = {op: leer(op) for op in ("TE", *CONSUMO, *INVERSION)}
    anios = sorted(a for f, a in datos["TE"] if f == "TOTAL")[-N_ANIOS:]

    def suma(operacion: str, mas, menos, anio: str) -> float:
        return (sum(datos[operacion][f, anio] for f in mas)
                - sum(datos[operacion][f, anio] for f in menos))

    def bloque(mas, menos, operaciones, anio) -> float:
        return sum(suma(op, mas, menos, anio) for op in operaciones)

    cifras = {nombre: {a: {"g": bloque(mas, menos, CONSUMO, a), "ig": bloque(mas, menos, INVERSION, a),
                           "te": suma("TE", mas, menos, a)} for a in anios}
              for nombre, (mas, menos) in PARTIDAS.items()}
    total = {a: {"g": bloque(("TOTAL",), (), CONSUMO, a), "ig": bloque(("TOTAL",), (), INVERSION, a),
                 "te": suma("TE", ("TOTAL",), (), a)} for a in anios}
    cifras["otras"] = {a: {k: total[a][k] - sum(cifras[n][a][k] for n in PARTIDAS) for k in ("g", "ig", "te")}
                       for a in anios}
    gdp = pib()
    partidas = {}
    for nombre, por_anio in cifras.items():
        g, ig = (sum(v[k] for v in por_anio.values()) / N_ANIOS for k in ("g", "ig"))
        if g < 0 or ig < 0 or g + ig <= 0:
            raise ValueError(f"{nombre}: consumo {g} e inversion {ig} no admiten un reparto")
        ultimo = por_anio[anios[-1]]
        partidas[nombre] = {
            "s_g": g / (g + ig), "s_ig": ig / (g + ig),
            "gasto_bienes_servicios_inversion_pct_pib": 100 * (ultimo["g"] + ultimo["ig"]) / gdp[anios[-1]],
            "gasto_total_pct_pib": 100 * ultimo["te"] / gdp[anios[-1]],
            "por_anio_meur": por_anio}
    return {
        "id": "cofog_v1", "unidad": "millones EUR corrientes", "anios": anios, "anio_nivel": anios[-1],
        "consumo": list(CONSUMO), "inversion": list(INVERSION), "codigos_i_mas_d": list(I_MAS_D),
        "originales_sha256": {fichero(op).relative_to(ROOT).as_posix():
                              hashlib.sha256(fichero(op).read_bytes()).hexdigest() for op in datos},
        "total_por_anio_meur": total, "partidas": partidas}


def main() -> int:
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(construir(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
