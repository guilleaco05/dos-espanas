"""Batería congelada y etiquetas del protocolo 1.3 (apartados 7 y 8). La ejecuta el bloque 21.

Uso: python -m comparacion.bateria [--salida carpeta]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path

from motor.inputs import ExogenousInputs
from motor.outputs import UNITS
from motor.sensitivity import with_constants
from nucleo_contable.schema import ValidationError

from . import paquetes
from .escenarios import Environment, World
from .laboratorio import INDICADORES, _tabla, entorno
from .ramas import ROOT

PAQUETES = ROOT / "politicas" / "paquetes_v1" / "paquetes.json"
BATERIA = ROOT / "politicas" / "bateria_v1.json"
REGISTRO = ROOT / "politicas" / "paquetes_v1" / "registro.json"
SALIDA = ROOT / "resultados" / "comparacion_v1"
#: Por debajo, la diferencia se trata como cero.
CERO = 1e-6


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def verify() -> None:
    """Los ficheros congelados no han cambiado (protocolo 1.3, apartado 7)."""
    for name, digest in _read(REGISTRO)["ficheros"].items():
        if hashlib.sha256((ROOT / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() != digest:
            raise ValidationError(f"{name} cambió después de congelarse")


def environment(pensiones: str, parametros: str, alternativa: Mapping) -> Environment:
    env = entorno(pensiones, parametros)
    if "parametros" in alternativa:
        return Environment(env.initial, env.parameters.with_values(**alternativa["parametros"]), env.exogenous)
    if "serie" in alternativa:
        name, value = alternativa["serie"]
        exogenous: ExogenousInputs = with_constants(env.exogenous, **{name: value})
        return Environment(env.initial, env.parameters, exogenous)
    return env


def series(world: World) -> dict[str, dict]:
    """indicador -> {periodo: valor}, incluidos los de las tablas laboral y de pensiones."""
    trajectory = world[paquetes.PAIS]
    return {name: dict(zip(trajectory.periods, trajectory.series(name))) if name in UNITS
            else _tabla(world, name)[0] for name in INDICADORES}


def configurations(battery: Mapping) -> Iterator[dict]:
    """Cruce completo sin alternativa y con cada alternativa por separado."""
    cross = battery["cruce"]
    for alternativa in ({"id": "principal"}, *battery["alternativas"]):
        pensiones = cross["pensiones"] if "pensiones" not in alternativa else [alternativa["pensiones"]]
        for pension in pensiones:
            for parametros in cross["parametros"]:
                for modalidad in cross["modalidad"]:
                    for financiacion in cross["financiacion"]:
                        for conjunto in battery["conjuntos"]:
                            yield {"alternativa": alternativa, "pensiones": pension, "parametros": parametros,
                                   "modalidad": modalidad, "financiacion": financiacion, "conjunto": conjunto}


def components(data: Mapping, party: str, conjunto: str, alternativa: Mapping) -> list[Mapping]:
    package = data["paquetes"][party]
    reading = data["lecturas_alternativas"].get(alternativa.get("lectura_alternativa"), {})
    chosen = list(package[conjunto])
    if conjunto == "central":
        chosen += [c for c in package["sensibilidad"] if c["ficha"] in reading.get("promueve", [])]
    chosen += reading.get("anade", {}).get(party, []) + reading.get("capa_comun", [])
    amounts = alternativa.get("importes", {})
    return [{**c, "importes_meur": amounts[c["ficha"]]} if c["ficha"] in amounts else c for c in chosen]


def _anula(financiacion: str, componentes: Sequence[Mapping]) -> bool:
    """La compensación es el propio instrumento del paquete: cero por construcción."""
    own = {"F1": {"g"}, "F2": {"irpf", "cot_trab"}}.get(financiacion)
    used = {c["instrumento"] for c in componentes if "financiacion" not in c}
    return own is not None and bool(used) and used <= own


def run(data: Mapping, battery: Mapping) -> tuple[list[dict], list[dict]]:
    """(filas de A − B por indicador y horizonte, ejecuciones inviables)."""
    horizons = [str(y) for y in battery["horizontes"]]
    parties = data["correspondencia"]
    rows, failed, cache = [], [], {}
    for config in configurations(battery):
        alt, conjunto = config["alternativa"], config["conjunto"]
        key_env = (config["pensiones"], config["parametros"], alt["id"])
        results, labels = {}, {}
        ids = {"configuracion": alt["id"], "lectura": alt.get("lectura_alternativa", ""),
               "pensiones": config["pensiones"], "parametros": config["parametros"],
               "modalidad": config["modalidad"], "financiacion": config["financiacion"], "conjunto": conjunto["id"]}
        try:
            env = environment(config["pensiones"], config["parametros"], alt)
            for side, party in parties.items():
                chosen = components(data, party, conjunto["paquete"], alt)
                labels[side] = _anula(config["financiacion"], chosen)
                key = (key_env, json.dumps(chosen, sort_keys=True), config["modalidad"], conjunto["lectura"],
                       config["financiacion"], alt.get("conversion", "propio"), alt.get("inicio"))
                if key not in cache:
                    world, _ = paquetes.ejecutar(
                        env, chosen, modalidad=config["modalidad"], lectura=conjunto["lectura"],
                        financiacion=config["financiacion"], conversion=alt.get("conversion", "propio"),
                        inicio=alt.get("inicio"))
                    cache[key] = series(world)
                results[side] = cache[key]
        except paquetes.Inviable as error:
            failed.append({**ids, "detalle": str(error)})
            continue
        for name in INDICADORES:
            left, right = results["A"][name], results["B"][name]
            for year in horizons:
                if left[year] is None or right[year] is None:
                    failed.append({**ids, "indicador": name, "horizonte": year, "detalle": "sin valor"})
                    continue
                rows.append({**ids, "indicador": name, "horizonte": year, "a_menos_b": left[year] - right[year],
                             "anulada": int(any(labels.values()))})
    return rows, failed


def etiqueta(central: Sequence[float], sensibilidad: Sequence[float], *, canal: bool, excluidas: bool,
             faltan: bool) -> str:
    """Primera etiqueta del apartado 8 que corresponda. Sin cifras E5 no hay «Condicional (estimación propia)»."""
    def signo(values):
        return {0 if abs(v) <= CERO else (1 if v > 0 else -1) for v in values}

    if not canal:
        return "No evaluable"
    if excluidas:
        return "No concluyente por cobertura"
    if faltan:
        return "No concluyente por sensibilidad"
    if signo(central) == {0}:
        if signo(sensibilidad) in ({1}, {-1}):
            return "Exploratorio"
        return "No concluyente por sensibilidad"
    if signo(central) not in ({1}, {-1}) or signo(central) != signo(sensibilidad):
        return "No concluyente por sensibilidad"
    return "Condicional"


def conclusions(rows: Sequence[Mapping], failed: Sequence[Mapping], excluidas: bool,
                lectura: str = "") -> list[dict]:
    """Una fila por indicador, horizonte y modalidad, con el rango de cada conjunto.

    Sin `lectura`, la batería. Una lectura alternativa no se mezcla con ella: se informa aparte.
    """
    groups: dict[tuple, dict] = {}
    for row in rows:
        if row["lectura"] != lectura:
            continue
        group = groups.setdefault((row["indicador"], row["horizonte"], row["modalidad"]),
                                  {"central": [], "sensibilidad": []})
        if not row["anulada"]:
            group["central" if row["conjunto"] == "central" else "sensibilidad"].append(row["a_menos_b"])
    failed = [f for f in failed if f["lectura"] == lectura]
    out = []
    for (name, year, mode), group in sorted(groups.items()):
        both = group["central"] + group["sensibilidad"]
        channel = any(abs(v) > CERO for v in both)
        out.append({
            "indicador": name, "horizonte": year, "modalidad": mode,
            "etiqueta": etiqueta(group["central"], group["sensibilidad"], canal=channel, excluidas=excluidas,
                                 faltan=any(f["modalidad"] == mode and f.get("indicador", name) == name
                                            and f.get("horizonte", year) == year for f in failed)),
            "central_min": min(group["central"], default=None), "central_max": max(group["central"], default=None),
            "sensibilidad_min": min(group["sensibilidad"], default=None),
            "sensibilidad_max": max(group["sensibilidad"], default=None)})
    return out


def write(path: Path, rows: Sequence[Mapping]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def excluded_channels() -> bool:
    """¿Alguna exclusión con canal plausible o desconocido? (matriz de canales)."""
    with (PAQUETES.parent / "matriz_canales.csv").open(encoding="utf-8") as handle:
        return any(r["canal"] != "sin_canal_identificado" for r in csv.DictReader(handle))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--salida", type=Path, default=SALIDA)
    args = parser.parse_args(argv)
    verify()
    data = _read(PAQUETES)
    rows, failed = run(data, _read(BATERIA))
    args.salida.mkdir(parents=True, exist_ok=True)
    write(args.salida / "diferencias.csv", rows)
    write(args.salida / "conclusiones.csv", conclusions(rows, failed, excluded_channels()))
    for name in data["lecturas_alternativas"]:
        write(args.salida / f"conclusiones_{name}.csv", conclusions(rows, failed, excluded_channels(), name))
    (args.salida / "inviables.json").write_text(json.dumps(failed, ensure_ascii=False, indent=1) + "\n",
                                                encoding="utf-8")
    print(f"{len(rows)} diferencias, {len(failed)} ejecuciones inviables: {args.salida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
