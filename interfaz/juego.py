"""Pantalla «Te toca gobernar»: de un presupuesto en euros a los niveles del motor, y su rango.

No calcula indicadores: reparte cada partida en consumo e inversion publica con los pesos observados (COFOG),
suma, y ejecuta el laboratorio en sus 12 variantes. Todo entra sin compensar (F0): lo que no cubren los
impuestos es dinero prestado. Diseño: docs/DISENO_JUEGO.md.
"""

from __future__ import annotations

import csv
import math
import os
from collections.abc import Mapping
from concurrent.futures import InterpreterPoolExecutor
from functools import lru_cache

from comparacion import laboratorio, ramas
from nucleo_contable.schema import ValidationError
from scripts.cofog_normaliza import CONSUMO, INVERSION, N_ANIOS, leer

ANIOS = tuple(str(y) for y in range(2015, 2025))
#: id, nombre, funciones COFOG que suman, que restan, y si se puede mover en el simulador.
GRUPOS = (
    ("vejez", "Pensiones de jubilación y viudedad", ("GF1002", "GF1003"), (), False),
    ("sanidad", "Sanidad", ("GF07",), (), True),
    ("educacion", "Educación", ("GF09",), (), True),
    ("administracion", "Administración general", ("GF01",), ("GF0107",), True),
    ("economia", "Apoyo a la economía, campo y energía", ("GF04",), ("GF0405",), True),
    ("incapacidad", "Enfermedad y discapacidad", ("GF1001",), (), False),
    ("deuda", "Intereses de la deuda", ("GF0107",), (), False),
    ("familias", "Familias, exclusión y otras ayudas", ("GF1004", "GF1006", "GF1007", "GF1008", "GF1009"), (), False),
    ("transporte", "Carreteras, trenes y transporte", ("GF0405",), (), True),
    ("seguridad", "Policía, justicia y bomberos", ("GF03",), (), True),
    ("paro", "Paro", ("GF1005",), (), False),
    ("cultura", "Cultura y deporte", ("GF08",), (), True),
    ("ambiente", "Medio ambiente", ("GF05",), (), True),
    ("defensa", "Defensa", ("GF02",), (), True),
    ("urbanismo", "Urbanismo, agua y vivienda", ("GF06",), (), True),
)
IMPUESTOS = {"irpf": ("IRPF", "gov_pit_meur"), "iva": ("IVA", "gov_vat_meur"), "is": ("Sociedades", "gov_cit_meur")}
#: Cuanto se puede subir o bajar cada linea, en % de lo que mueve hoy. Igual para todas.
TOPE_PCT = 20
EJECUTOR = InterpreterPoolExecutor
INICIO = ramas.LEGISLATURAS[0]
INDICADORES = ("gdp_real_meur_2025", "consumption_real_meur_2025", "employment_ths", "debt_gdp_pct",
               "gdp_nominal_meur", "gdp_deflator")
SALIDAS = ("produccion", "consumo", "empleo", "deuda", "deuda_pct")


@lru_cache(maxsize=1)
def _core() -> dict[tuple[str, str], float]:
    with (ramas.ROOT / "data" / "processed" / "core_v2" / "core_annual_long.csv").open(encoding="utf-8") as handle:
        return {(r["variable_id"], r["year"]): float(r["value"]) for r in csv.DictReader(handle) if r["value"]}


@lru_cache(maxsize=1)
def partidas() -> dict[str, dict]:
    """Gasto observado de cada partida y su reparto entre consumo e inversion."""
    datos = {op: leer(op) for op in ("TE", *CONSUMO, *INVERSION)}

    def suma(operaciones, mas, menos, anio: str) -> float:
        return sum(datos[op][f, anio] for op in operaciones for f in mas) - sum(
            datos[op][f, anio] for op in operaciones for f in menos)

    salida = {}
    for id, nombre, mas, menos, movil in GRUPOS:
        serie = [suma(("TE",), mas, menos, a) for a in ANIOS]
        item = {"nombre": nombre, "serie": serie, "movil": movil}
        if movil:
            g, ig = (sum(suma(ops, mas, menos, a) for a in ANIOS[-N_ANIOS:]) for ops in (CONSUMO, INVERSION))
            item.update(s_ig=ig / (g + ig), tope=_redondo(serie[-1]))
        salida[id] = item
    return salida


def _redondo(importe: float) -> int:
    """Tope en millones, multiplo de 100."""
    return round(importe * TOPE_PCT / 100 / 100) * 100


def impuestos() -> dict[str, dict]:
    core = _core()
    return {id: {"nombre": nombre, "hoy": core[variable, "2024"], "tope": _redondo(core[variable, "2024"])}
            for id, (nombre, variable) in IMPUESTOS.items()}


def config() -> dict:
    core = _core()
    ingresos = {n: core[v, "2024"] for n, v in (("Cotizaciones sociales", "gov_social_contributions_meur"),
                                                *IMPUESTOS.values())}
    ingresos["Otros impuestos e ingresos"] = core["gov_revenue_meur", "2024"] - sum(ingresos.values())
    ingresos["Dinero prestado"] = -core["gov_net_lending_meur", "2024"]
    return {"anios": ANIOS, "partidas": partidas(), "impuestos": impuestos(), "ingresos": ingresos,
            "tope_pct": TOPE_PCT, "poblacion": {a: core["population_jan", a] for a in ("2024", "2025")},
            "deflactor": [core["gdp_deflator_index_2020", a] for a in ANIOS],
            "deuda_pct_2025": core["gov_debt_gdp_pct", "2025"], "inicio": INICIO, "variantes": len(casos())}


def niveles(presupuesto: object) -> dict[str, float]:
    """Cambios en millones al año -> puntos de PIB por instrumento del motor."""
    ramas._keys(presupuesto, ("gasto", "impuestos"), "presupuesto")
    pp = dict.fromkeys(("g", "ig", *IMPUESTOS), 0.0)
    for bloque, lineas in (("gasto", partidas()), ("impuestos", impuestos())):
        if not isinstance(presupuesto[bloque], Mapping):
            raise ValidationError(f"presupuesto.{bloque}: se esperaba un objeto")
        for id, valor in presupuesto[bloque].items():
            linea = lineas.get(id)
            if linea is None or "tope" not in linea:
                raise ValidationError(f"presupuesto.{bloque}: {id!r} no se puede cambiar")
            if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
                raise ValidationError(f"presupuesto.{bloque}.{id}: se esperaba un número")
            if abs(valor) > linea["tope"]:
                raise ValidationError(f"presupuesto.{bloque}.{id}: el máximo es {linea['tope']} millones")
            puntos = 100 * valor / _core()["gdp_nominal_meur", "2025"]
            if bloque == "gasto":
                pp["ig"] += puntos * linea["s_ig"]
                pp["g"] += puntos * (1 - linea["s_ig"])
            else:
                pp[id] += puntos
    return {k: v for k, v in pp.items() if abs(v) > 1e-9}


def casos() -> list[tuple]:
    """Las variantes del rango de referencia, con la inversion publica en sus dos extremos."""
    return [(v, p, theta) for v in ramas.variantes() if not v.endswith("demanda_coherente_v2")
            for p in ramas.PARAMETROS for theta in (1.0, 0.0)]


def correr(caso: tuple, pp: tuple[tuple[str, float], ...]) -> dict:
    """Una economia en una variante. La base es la misma llamada sin niveles."""
    variante, parametros, theta = caso
    decisiones = tuple(ramas.Decision(f"d-{n}", n, v, INICIO, None, "F0") for n, v in pp)
    item = laboratorio.resolver_financiacion(
        laboratorio.entorno(variante, parametros, theta), lambda rho: ramas.niveles(decisiones, rho), False)
    if item.estado != "ejecutable":
        return {"estado": item.estado, "extrapola": False, "series": None}
    pib, consumo, empleo, deuda_pct, nominal, precios = map(item.world[laboratorio.PAIS].series, INDICADORES)
    return {"estado": item.estado, "extrapola": bool(item.extrapolacion), "series": {
        "produccion": pib, "consumo": consumo, "empleo": empleo, "deuda_pct": deuda_pct,
        # En euros de 2025: el porcentaje solo puede bajar aunque se deba mas.
        "deuda": tuple(d / 100 * y / p for d, y, p in zip(deuda_pct, nominal, precios))}}


@lru_cache(maxsize=1)
def _grupo():
    return EJECUTOR(max_workers=min(6, os.cpu_count() or 1))


@lru_cache(maxsize=64)
def pruebas(pp: tuple[tuple[str, float], ...]) -> tuple[dict, ...]:
    """Todas las variantes de un mismo conjunto de niveles."""
    lista = casos()
    return tuple(_grupo().map(correr, lista, [pp] * len(lista)))


def _limites(sendas: list[list[float]]) -> list[list[float]]:
    return [[min(c), max(c)] for c in zip(*sendas)]


def _resta(a: dict, b: dict) -> dict[str, list[float]]:
    return {n: [x - y for x, y in zip(a[n], b[n])] for n in SALIDAS}


def presupuesto(peticion: object) -> dict:
    ramas._keys(peticion, ramas.ECONOMIAS, "peticion")
    politicas = {e: niveles(peticion[e]) for e in ramas.ECONOMIAS}
    base = [p["series"] for p in pruebas(())]
    resultados = {e: pruebas(tuple(sorted(pp.items()))) for e, pp in politicas.items()}

    def rango(series: list[dict]) -> dict:
        return {n: _limites([s[n] for s in series]) for n in SALIDAS}

    def cambio(antes: list[dict], despues: list[dict]) -> dict:
        return rango([_resta(b, a) for a, b in zip(antes, despues)])

    salida = {"estado": "experimental_no_validado", "periodos": [int(p) for p in laboratorio.PERIODS],
              "base": rango(base), "paises": {}, "diferencia": None}
    for e, lista in resultados.items():
        viable = all(p["estado"] == "ejecutable" for p in lista)
        salida["paises"][e] = {
            "viable": viable, "extrapola": any(p["extrapola"] for p in lista), "niveles_pp": politicas[e],
            "cambio": cambio(base, [p["series"] for p in lista]) if viable else None}
    if all(p["viable"] for p in salida["paises"].values()):
        salida["diferencia"] = cambio(*([p["series"] for p in resultados[e]] for e in ramas.ECONOMIAS))
    return salida
