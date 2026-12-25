"""Ejecucion de una rama del laboratorio sobre el motor (docs/DISENO_FASE_1.md §5-§8).

Uso (desde la raiz):
  python -m comparacion.laboratorio --economia A --instrumento irpf --valor 1 --desde 2028 --financiacion F0
  python -m comparacion.laboratorio --economia A --partida defensa --valor 0.5 --desde 2028 --financiacion F0
  python -m comparacion.laboratorio --rama ejemplo-irpf-2028 [--salida carpeta]

Si la rama mueve la inversion publica y no se fija --theta-ig, se muestran los dos extremos (1 y 0).
Lo mismo con la cuota empresarial (cot_emp) y --rho-emp.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType

from motor import load_exogenous, load_initial_state, load_parameters
from motor.demography import LABOUR_COLUMNS, build_labour_path, labour_table
from motor.engine import NoSolutionError
from motor.inputs import INSTRUMENTS, effective_path
from motor.outputs import DISCLAIMER, UNITS, manifest, write_trajectory
from motor.pensions import PENSION_COLUMNS, pension_table
from motor.sensitivity import classify_error, viability
from nucleo_contable.schema import AccountingError, ValidationError

from .escenarios import PERIODS, Environment, World, differences, policy_from_path, run_world
from .partidas import PARTIDAS
from .ramas import (
    ECONOMIAS,
    FINANCIACIONES,
    IMPUESTOS,
    LEGISLATURAS,
    PARAMETROS,
    PROHIBIDAS,
    ROOT,
    Decision,
    Gobierno,
    Rama,
    cargar,
    decisiones_partida,
    derivar,
    neutral,
    niveles,
    rama_a_dict,
    rama_desde_dict,
    variantes,
    vigentes,
)

PAIS = "pais"
TOLERANCIA_PP = 1e-6
MAX_PASADAS = 50
MAX_CACHE = 64
_CACHE: dict[tuple[str, float, float], Mapping] = {}

_LABORALES = ("horas_por_ocupado", "horas_totales_modelo_millones")
_PENSIONES = ("gasto_pensiones_pct_pib",)
INDICADORES = (
    "gdp_real_meur_2025", "gdp_nominal_meur", "gdp_real_growth_pct", "gdp_per_capita_eur_2025",
    "consumption_real_meur_2025", "private_investment_real_meur_2025", "government_investment_real_meur_2025",
    "government_consumption_real_meur_2025", "productivity_per_hour_eur_2025", "employment_ths",
    "unemployment_pct", "labour_force_ths", "wage_nominal_eur", "wage_real_eur_2025", "inflation_cpi_pct",
    "price_level_consumption", "gdp_deflator", "exports_real_meur_2025", "imports_real_meur_2025",
    "relative_price_domestic_foreign", "revenue_gdp_pct", "expenditure_gdp_pct", "balance_gdp_pct",
    "primary_balance_gdp_pct", "interest_gdp_pct", "debt_gdp_pct", *_LABORALES, *_PENSIONES)


@dataclass(frozen=True)
class ResultadoEconomia:
    estado: str  # ejecutable | fuera_de_rango | no_convergente | fuera_de_dominio
    detalle: str
    anio: int | None = None
    fuera_de_rango: tuple[tuple[str, int, float, float], ...] = ()  # instrumento, anio, nivel, limite
    world: World | None = None
    viabilidad: str | None = None
    financiacion: tuple[Mapping, ...] = ()
    pasadas: int = 0
    #: Niveles fuera de la zona validada y dentro de la guarda. No entra en conclusiones.
    extrapolacion: tuple[tuple[str, int, float, float], ...] = ()


@dataclass(frozen=True)
class Resultado:
    rama: Rama
    huella: str
    entorno_sha256: str
    economias: Mapping[str, ResultadoEconomia]
    segundos: float
    theta_ig: float = 1.0
    rho_emp: float = 1.0
    avisos: tuple[str, ...] = ()

    @property
    def comparable(self) -> bool:
        return all(e.estado == "ejecutable" for e in self.economias.values())


@lru_cache(maxsize=None)
def entorno(variante_pensiones: str, parametros: str, theta_ig: float | None = None,
            rho_emp: float | None = None) -> Environment:
    values = load_parameters(ROOT / "parametros" / f"{parametros}.json")
    chosen = {name: value for name, value in (("theta_ig", theta_ig), ("rho_emp", rho_emp)) if value is not None}
    if chosen:
        values = values.with_values(**chosen)
    return Environment(load_initial_state(), values, load_exogenous(ROOT / variantes()[variante_pensiones]))


def _simular(env: Environment, path: Mapping) -> World:
    label = "laboratorio" if any(any(v) for v in path.values()) else "neutral"
    # Cada economia va en su propio mundo: la inviabilidad de una no impide ver la otra.
    return run_world(env, {PAIS: policy_from_path(path, label, extrapolate=True)})


def _fuera(path: Mapping, extrapolate: bool = True) -> tuple[tuple[str, int, float, float], ...]:
    """Niveles fuera de la guarda (extrapolate=True) o de la zona validada (False)."""
    rows = []
    for name, levels in path.items():
        low, high = INSTRUMENTS[name].limits(extrapolate)
        for period, level in zip(PERIODS, levels):
            if level > high:
                rows.append((name, int(period), level, high))
            elif level < low:
                rows.append((name, int(period), level, low))
    return tuple(rows)


def _acotar(path: Mapping) -> dict:
    """Solo para pasos intermedios de la iteracion: nunca se publica una senda acotada."""
    return {name: tuple(min(max(v, INSTRUMENTS[name].guard_minimum), INSTRUMENTS[name].guard_maximum)
                        for v in levels) for name, levels in path.items()}


def _rango(rows, passes: int) -> ResultadoEconomia:
    name, year, level, limit = rows[0]
    return ResultadoEconomia(
        "fuera_de_rango", f"{name} {year}: {level:.4f} pp supera el limite {limit:g}", year, rows, pasadas=passes)


def resolver_financiacion(env: Environment, niveles_de: Callable, financiada: bool) -> ResultadoEconomia:
    """Punto fijo sobre rho = PIB_d / potencial nominal = 1 + brecha/100 (§5.4)."""
    rho = (1.0,) * len(PERIODS)
    previous = world = None
    passes = 0
    while True:
        path = niveles_de(rho)
        if not financiada:
            if rows := _fuera(path):
                return _rango(rows, 0)
        elif previous is not None and max(
                abs(a - b) for n in path for a, b in zip(path[n], previous[n])) <= TOLERANCIA_PP:
            break
        if passes == MAX_PASADAS:
            return ResultadoEconomia(
                "no_convergente", f"la financiacion no converge en {MAX_PASADAS} pasadas", pasadas=passes)
        try:
            world = _simular(env, _acotar(path))
        except AccountingError as error:
            found = re.match(r"(\d{4}):", str(error))
            state = "no_convergente" if isinstance(error, NoSolutionError) else "fuera_de_dominio"
            return ResultadoEconomia(state, f"{classify_error(error)}: {error}",
                                     None if found is None else int(found[1]), pasadas=passes + 1)
        passes += 1
        if not financiada:
            break
        previous = path
        rho = tuple(1.0 + gap / 100.0 for gap in world[PAIS].series("output_gap_pct"))
    if rows := _fuera(path):
        return _rango(rows, passes)
    trajectory = world[PAIS]
    return ResultadoEconomia("ejecutable", viability(trajectory), world=world,
                             viabilidad=viability(trajectory), pasadas=passes,
                             extrapolacion=_fuera(path, extrapolate=False))


def saldo_ex_ante(record, levels: Mapping[str, float]) -> float:
    """M€ de unos niveles por instrumento; positivo mejora el saldo. Impuestos sobre el PIB, gasto sobre el potencial."""
    return record.state.pd / 100.0 * sum(
        levels[n] * record.state.gdp if n in IMPUESTOS else -levels[n] * record.state.potential
        for n in INSTRUMENTS)


def _balance_financiacion(world: World, decisions: Sequence[Decision]) -> tuple[Mapping, ...]:
    """Euros ex ante de las decisiones compensadas. El neto efectivo es el desfase de los retardos."""
    financed = [d for d in decisions if d.financiacion != "F0"]
    if not financed:
        return ()
    records = world[PAIS].records
    rho = tuple(r.state.gdp / r.state.potential for r in records)
    total = niveles(financed, rho)
    own = niveles([Decision(d.id, d.instrumento, d.valor_pp, d.inicio, d.fin, "F0") for d in financed], rho)
    lagged = effective_path(total)
    rows = []
    for k, record in enumerate(records):
        decided = saldo_ex_ante(record, {n: own[n][k] for n in INSTRUMENTS})
        net = saldo_ex_ante(record, {n: total[n][k] for n in INSTRUMENTS})
        rows.append(MappingProxyType({
            "periodo": record.period, "saldo_decisiones_meur": decided,
            "compensacion_meur": net - decided, "desfase_retardos_meur": saldo_ex_ante(record, lagged[k])}))
    return tuple(rows)


def _economia(env: Environment, decisions: Sequence[Decision]) -> ResultadoEconomia:
    financed = any(d.financiacion != "F0" for d in decisions)
    result = resolver_financiacion(env, lambda rho: niveles(decisions, rho), financed)
    if result.estado != "ejecutable":
        return result
    return ResultadoEconomia(**{**vars(result), "financiacion": _balance_financiacion(result.world, decisions)})


def _avisos(rama: Rama, theta_ig: float, rho_emp: float) -> tuple[str, ...]:
    avisos = []
    for name in ECONOMIAS:
        for d in vigentes(rama, name):
            if d.instrumento == "g" and d.financiacion == "F1":
                avisos.append(f"{name}: {d.id} ({d.partida}) se financia con consumo publico: su parte de consumo "
                              "se anula con la compensacion porque el motor no distingue partidas dentro de g")
            if d.instrumento == "cot_emp" and d.financiacion == "F2":
                avisos.append(f"{name}: {d.id} se compensa con IRPF: con rho_emp = 1 la medida se anula")
    if theta_ig == 1.0 and mueve(rama, "ig"):
        avisos.append("inversion publica decidida: este resultado supone que toda suma capital (theta_ig = 1); "
                      "el otro extremo del rango es theta_ig = 0")
    if rho_emp == 1.0 and mueve(rama, "cot_emp"):
        avisos.append("cuota empresarial decidida: este resultado supone que la soporta entera el trabajador "
                      "(rho_emp = 1); el otro extremo es rho_emp = 0. No es un caso central")
    return tuple(avisos)


def mueve(rama: Rama, instrumento: str) -> bool:
    return any(d.instrumento == instrumento for name in ECONOMIAS for d in vigentes(rama, name))


def extremos(rama: Rama, theta_ig: float | None = None, rho_emp: float | None = None) -> list[tuple]:
    """(theta_ig, rho_emp) con los que hay que presentar la rama; el primero es el de por defecto."""
    thetas = (theta_ig,) if theta_ig is not None or not mueve(rama, "ig") else (1.0, 0.0)
    rhos = (rho_emp,) if rho_emp is not None or not mueve(rama, "cot_emp") else (1.0, 0.0)
    return [(theta, rho) for theta in thetas for rho in rhos]


def ejecutar_escenario(rama: Rama, theta_ig: float | None = None, rho_emp: float | None = None) -> Resultado:
    """Entrada unica del laboratorio. La cache va por huella: los nombres no cambian el resultado."""
    start = time.perf_counter()
    rama = rama_desde_dict(rama_a_dict(rama))
    env = entorno(rama.variante_pensiones, rama.parametros, theta_ig, rho_emp)
    theta, rho = env.parameters["theta_ig"], env.parameters["rho_emp"]
    key = (rama.huella, theta, rho)
    if key not in _CACHE:
        if len(_CACHE) >= MAX_CACHE:
            del _CACHE[next(iter(_CACHE))]
        _CACHE[key] = MappingProxyType({name: _economia(env, vigentes(rama, name)) for name in ECONOMIAS})
    economies = _CACHE[key]
    world = next((e.world for e in economies.values() if e.world is not None), None)
    if world is None:
        world = _simular(env, niveles((), (1.0,) * len(PERIODS)))
    return Resultado(rama, rama.huella, world.environment_sha256, economies, time.perf_counter() - start,
                     theta, rho, _avisos(rama, theta, rho))


def _tabla(world: World, name: str) -> tuple[dict, str]:
    """Indicador que no esta en results.csv: periodo -> valor, y su unidad."""
    trajectory, exogenous = world[PAIS], world.environment.exogenous
    if name in _LABORALES:
        rows = labour_table(trajectory, build_labour_path(exogenous.labour))
        columns = LABOUR_COLUMNS
    else:
        rows = pension_table(trajectory, exogenous.pensions)
        columns = PENSION_COLUMNS
    unit = next(u for n, u, _ in columns if n == name)
    return {row["periodo"]: row[name] for row in rows}, unit


def comparar(base: Resultado, economia_base: str, otro: Resultado, economia: str,
             variables: Sequence[str] = INDICADORES) -> list[dict]:
    """Filas `alternativa - base`. Sirve para A/B, frente al neutral y frente al origen."""
    left, right = base.economias[economia_base], otro.economias[economia]
    if left.world is None or right.world is None:
        raise ValidationError("comparacion inviable: " + "; ".join(
            f"{e.estado} ({e.detalle})" for e in (left, right) if e.world is None))
    rows = differences(left.world, PAIS, right.world, PAIS, [v for v in variables if v in UNITS])
    periods = left.world[PAIS].periods
    for name in (v for v in variables if v not in UNITS):
        a, unit = _tabla(left.world, name)
        b, _ = _tabla(right.world, name)
        rows += [{"periodo": p, "variable": name, "base": a[p], "alternativa": b[p], "diferencia": b[p] - a[p],
                  "unidad_nivel": unit, "tipo": "simulado", "estado": left.world[PAIS].status}
                 for p in periods]
    for row in rows:
        percent = row["unidad_nivel"].startswith("%") or row["diferencia"] is None or not row["base"]
        row["diferencia_pct"] = None if percent else 100.0 * (row["alternativa"] / row["base"] - 1.0)
    return rows


def rango(rama: Rama, financiaciones: Sequence[str | None] = (None,)) -> dict:
    """Minimo y maximo de la diferencia frente al neutral de cada entorno: 3 variantes x v1 y v3.

    Con `financiaciones` se repite cambiando la de todas las decisiones (None: la que tengan). Si la rama mueve
    la inversion publica o la cuota empresarial, cada entorno se repite en sus extremos.
    """
    valores: dict[str, dict] = {n: {} for n in ECONOMIAS}
    excluidas, ejecutadas, extrapoladas = [], 0, 0
    cases = extremos(rama)
    for variante in variantes():
        if variante.endswith("demanda_coherente_v2"):
            continue  # sensibilidad, no forma parte del rango de referencia
        for parametros, financing, (theta, rho) in (
                (p, f, c) for p in PARAMETROS for f in financiaciones for c in cases):
            other = replace(rama, variante_pensiones=variante, parametros=parametros)
            where = {"variante": variante, "parametros": parametros, "theta_ig": theta, "rho_emp": rho}
            if financing:
                where["financiacion"] = financing
                if any(d.partida is None and (d.instrumento, financing) in PROHIBIDAS
                       for name in ECONOMIAS for d in vigentes(other, name)):
                    excluidas.append({**where, "economia": "A y B", "estado": "combinacion_prohibida",
                                      "detalle": "la compensacion seria el propio instrumento"})
                    continue
                other = replace(other, economias=MappingProxyType({
                    name: tuple(replace(g, decisiones=tuple(replace(d, financiacion=financing) for d in g.decisiones))
                                for g in governments) for name, governments in other.economias.items()}))
            result = ejecutar_escenario(other, theta, rho)
            base = ejecutar_escenario(neutral("neutral", "Neutral", variante, parametros), theta, rho)
            for name in ECONOMIAS:
                item = result.economias[name]
                if item.estado != "ejecutable" or base.economias["A"].estado != "ejecutable":
                    excluidas.append({**where, "economia": name, "estado": item.estado, "detalle": item.detalle})
                    continue
                ejecutadas += 1
                extrapoladas += bool(item.extrapolacion)
                paths: dict[str, list] = {}
                for row in comparar(base, "A", result, name):
                    value = row["diferencia"] if row["diferencia_pct"] is None else row["diferencia_pct"]
                    paths.setdefault(row["variable"], []).append(value)
                for variable, values in paths.items():
                    valores[name].setdefault(variable, []).append(values)

    def limits(paths: list[list]) -> dict:
        columns = [[v for v in year if v is not None] for year in zip(*paths)]
        return {"min": [min(c) if c else None for c in columns], "max": [max(c) if c else None for c in columns]}

    return {"economias": {n: {v: limits(p) for v, p in table.items()} for n, table in valores.items()},
            "ejecutadas": ejecutadas, "extrapoladas": extrapoladas,
            "theta_ig": sorted({t for t, _ in cases if t is not None}, reverse=True),
            "rho_emp": sorted({r for _, r in cases if r is not None}, reverse=True), "excluidas": excluidas}


def _write_csv(path: Path, rows: Sequence[Mapping]) -> None:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows({k: format(v, ".10g") if isinstance(v, float) else v for k, v in row.items()}
                     for row in rows)
    path.write_text(buffer.getvalue(), encoding="utf-8", newline="\n")


def _write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def exportar(resultado: Resultado, carpeta: Path) -> None:
    carpeta = Path(carpeta)
    if carpeta.exists() and any(carpeta.iterdir()):
        raise ValidationError(f"la carpeta {carpeta} no esta vacia: no se sobrescribe")
    carpeta.mkdir(parents=True, exist_ok=True)
    env = entorno(resultado.rama.variante_pensiones, resultado.rama.parametros, resultado.theta_ig,
                  resultado.rho_emp)
    summary, financing = {}, []
    for name, item in resultado.economias.items():
        entry = {"estado": item.estado, "detalle": item.detalle, "anio": item.anio, "pasadas": item.pasadas,
                 "fuera_de_rango": [dict(zip(("instrumento", "anio", "nivel", "limite"), row))
                                    for row in item.fuera_de_rango],
                 "extrapolacion": [dict(zip(("instrumento", "anio", "nivel", "limite"), row))
                                   for row in item.extrapolacion]}
        if item.world is not None:
            trajectory, policy = item.world[PAIS], item.world.policies[PAIS]
            write_trajectory(carpeta / name, trajectory, env.exogenous, policy)
            entry["definicion_sha256"] = manifest(trajectory, env.exogenous, policy)["definicion_sha256"]
            entry["avisos"] = len(trajectory.warnings)
        summary[name] = entry
        financing += [{"economia": name, **row} for row in item.financiacion]
    disclosure = None
    if resultado.rama.procedencia:
        from . import plantillas  # aqui para no importar en circulo

        disclosure = plantillas.divulgacion(resultado.rama)
        _write_json(carpeta / "divulgacion.json", disclosure)
        for name in ("informe_cobertura.md", "matriz_canales.csv"):
            (carpeta / name).write_bytes((plantillas.CARPETA / name).read_bytes())
    _write_json(carpeta / "rama.json", rama_a_dict(resultado.rama))
    _write_json(carpeta / "resultado.json", {
        "rotulos": [] if disclosure is None else disclosure["rotulos"],
        "huella": resultado.huella, "entorno_sha256": resultado.entorno_sha256, "estado": "experimental_no_validado",
        "aviso": DISCLAIMER, "comparable": resultado.comparable, "segundos": round(resultado.segundos, 3),
        "theta_ig": resultado.theta_ig, "rho_emp": resultado.rho_emp, "avisos": list(resultado.avisos),
        "economias": summary})
    if financing:
        _write_csv(carpeta / "financiacion.csv", financing)
    if resultado.comparable:
        rows = comparar(resultado, "A", resultado, "B")
        for row in rows:
            if disclosure and row["variable"] in disclosure["sin_canal"]:
                row["diferencia"] = row["diferencia_pct"] = "efecto no evaluado"
        _write_csv(carpeta / "diferencias.csv", rows)


def _print_differences(title: str, rows: Sequence[Mapping]) -> None:
    years = ("2030", "2036", "2046")
    table: dict[str, dict] = {}
    for row in rows:
        relative = row["diferencia_pct"] is not None
        value = row["diferencia_pct"] if relative else row["diferencia"]
        unit = "%" if relative else "pp" if row["unidad_nivel"].startswith("%") else row["unidad_nivel"]
        table.setdefault(row["variable"], {"unit": unit})[row["periodo"]] = value
    print(f"\n{title}\n{'indicador':<40}{'en':<6}" + "".join(f"{y:>10}" for y in years))
    for name, cells in table.items():
        values = "".join(f"{'n/d':>10}" if cells[y] is None else f"{cells[y]:>+10.3f}" for y in years)
        print(f"{name:<40}{cells['unit']:<6}{values}")


def _informar(branch: Rama, result: Resultado) -> None:
    base = ejecutar_escenario(neutral("neutral", "Neutral", branch.variante_pensiones, branch.parametros),
                              result.theta_ig, result.rho_emp)
    for aviso in result.avisos:
        print(f"Aviso: {aviso}")
    for name, item in result.economias.items():
        print(f"Economia {name}: {item.estado} · {item.detalle}")
        for instrument in sorted({row[0] for row in item.extrapolacion}):
            rows = [row for row in item.extrapolacion if row[0] == instrument]
            print(f"  EXTRAPOLACION {instrument}: {rows[0][1]}-{rows[-1][1]}, fuera de la zona validada; "
                  "no sirve para conclusiones")
    changed = [n for n in ECONOMIAS if vigentes(branch, n)]
    for name in changed:
        if result.economias[name].world is not None:
            _print_differences(f"{name} frente al neutral", comparar(base, name, result, name))
    if len(changed) == 2 and result.comparable:
        _print_differences("B menos A", comparar(result, "A", result, "B"))


def _consulta(args) -> Rama:
    """Rama de una sola decision escrita en la linea de comandos."""
    base = neutral("neutral", "Neutral", args.variante or "cohortes_moderada_v2",
                   args.parametros or "motor_parametros_v1")
    start = max((y for y in LEGISLATURAS if y <= args.desde), default=LEGISLATURAS[0])
    if args.partida:
        decisions = decisiones_partida("d1", args.partida, args.valor, args.desde, args.hasta, args.financiacion)
    else:
        decisions = (Decision("d1", args.instrumento, args.valor, args.desde, args.hasta, args.financiacion),)
    return derivar(base, "consulta", "Consulta", args.economia, Gobierno(start, "usuario", None, decisions))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m comparacion.laboratorio", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rama", help="id de una rama guardada en ramas/")
    parser.add_argument("--economia", choices=ECONOMIAS)
    lever = parser.add_mutually_exclusive_group()
    lever.add_argument("--instrumento", choices=tuple(INSTRUMENTS))
    lever.add_argument("--partida", help=f"partida de gasto en lugar de instrumento: {', '.join(PARTIDAS)}")
    parser.add_argument("--theta-ig", type=float, help="fraccion de la inversion decidida que suma capital (0 a 1)")
    parser.add_argument("--valor", type=float, help="pp; positivo = recaudar o gastar mas")
    parser.add_argument("--desde", type=int)
    parser.add_argument("--hasta", type=int, help="ultimo anio vigente, incluido")
    parser.add_argument("--financiacion", choices=FINANCIACIONES)
    parser.add_argument("--rho-emp", type=float,
                        help="parte de la cuota empresarial decidida que soporta el trabajador (0 a 1)")
    parser.add_argument("--variante", choices=tuple(variantes()))
    parser.add_argument("--parametros", choices=PARAMETROS)
    parser.add_argument("--salida", type=Path, help="carpeta vacia donde escribir los resultados")
    args = parser.parse_args(argv)

    single = (args.economia, args.instrumento or args.partida, args.valor, args.desde, args.financiacion)
    if args.rama and any(v is not None for v in (*single, args.hasta, args.variante, args.parametros)):
        parser.error("--rama no admite opciones de decision ni de entorno")
    if not args.rama and any(v is None for v in single):
        parser.error("hace falta --rama, o --economia --instrumento|--partida --valor --desde --financiacion")
    try:
        branch = cargar(args.rama) if args.rama else _consulta(args)
        if branch.procedencia:
            parser.error("una rama con plantilla de programa solo se abre en la interfaz, que muestra su divulgacion")
        cases = extremos(branch, args.theta_ig, args.rho_emp)
        result = ejecutar_escenario(branch, *cases[0])
        print(f"{DISCLAIMER}\n\nRama {branch.id} · parametros {branch.parametros}")
        print(f"Variante de pensiones: {branch.variante_pensiones} (una de tres; no es la central)")
        _informar(branch, result)
        for theta, rho in cases[1:]:
            other = ejecutar_escenario(branch, theta, rho)
            print(f"\n--- Otro extremo: theta_ig = {other.theta_ig:g}, rho_emp = {other.rho_emp:g} ---")
            _informar(branch, other)
        print(f"\nTiempo: {result.segundos:.2f} s")
        if args.salida:
            exportar(result, args.salida)
            print(f"Escrito en {args.salida}")
    except ValidationError as error:
        parser.error(str(error))
    return 0 if result.comparable else 1


if __name__ == "__main__":
    raise SystemExit(main())
