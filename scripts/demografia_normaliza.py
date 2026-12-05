"""Normaliza el bloque demografico y laboral en data/processed/demografia_v1/.

Lee solo originales de data/raw/demografia/ (verificando su SHA-256), no estima
nada y no rellena huecos. Comprueba que los grupos de edad de las fuentes
historicas y proyectadas son compatibles y deja el resultado en
compatibility.json.

Uso (desde la raiz):  python scripts/demografia_normaliza.py
Solo biblioteca estandar.
"""

from __future__ import annotations

import csv
import hashlib
import io
import itertools
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "demografia"
OUT = ROOT / "data" / "processed" / "demografia_v1"

OPEN_AGE = 100  # 100 = "100 y mas"
HISTORY_FIRST, PROJECTION_FIRST, PROJECTION_LAST = 2000, 2026, 2048
SEXES = ("M", "F")  # M = hombres, F = mujeres (codigos Eurostat)
INE_SEXES = {"Hombres": "M", "Mujeres": "F", "Total": "T"}
INE_SCENARIOS = {
    "Central": "central", "Fecundidad alta": "fecundidad_alta", "Fecundidad baja": "fecundidad_baja",
    "Saldo migratorio alto": "migracion_alta", "Saldo migratorio bajo": "migracion_baja",
    "Saldo migratorio nulo": "migracion_nula", "Fecundidad y saldo migratorio altos": "fecundidad_migracion_altas",
    "Fecundidad y saldo migratorio bajos": "fecundidad_migracion_bajas",
}
LFS_GROUPS = tuple(f"Y{a}-{a + 4}" for a in range(15, 75, 5))
LFS_EXTRA = ("Y15-64", "Y15-74", "Y_GE15", "Y_GE75")


def sidecars() -> dict[str, dict]:
    found = {}
    for path in sorted(RAW.glob("*/*.meta.json")):
        meta = json.loads(path.read_text(encoding="utf-8"))
        if hashlib.sha256((ROOT / meta["fichero"]).read_bytes()).hexdigest() != meta["sha256"]:
            raise ValueError(f"{meta['fichero']}: no coincide con su SHA-256")
        found[meta["id"]] = meta
    return found


def raw_bytes(meta: dict) -> bytes:
    return (ROOT / meta["fichero"]).read_bytes()


def cube_rows(meta: dict):
    """(dict dimension->codigo, valor, marca) para cada celda con valor."""
    cube = json.loads(raw_bytes(meta).decode("utf-8"))
    ids = cube["id"]
    codes = [sorted(cube["dimension"][d]["category"]["index"], key=cube["dimension"][d]["category"]["index"].get)
             for d in ids]
    status = cube.get("status", {})
    for position, combo in enumerate(itertools.product(*codes)):
        value = cube["value"].get(str(position))
        if value is not None:
            yield dict(zip(ids, combo)), value, status.get(str(position), "")


# --- poblacion --------------------------------------------------------------------
def eurostat_age(code: str) -> int | None:
    if code == "Y_LT1":
        return 0
    if code in ("Y_OPEN", f"Y_GE{OPEN_AGE}"):
        return OPEN_AGE
    match = re.fullmatch(r"Y(\d+)", code)
    return int(match.group(1)) if match else None  # grupos, TOTAL y UNK


def eurostat_population(meta: dict, first: int, last: int):
    people, totals = {}, {}
    for dims, value, _ in cube_rows(meta):
        year, sex, code = int(dims["time"]), dims["sex"], dims["age"]
        if not first <= year <= last:
            continue
        if code == "TOTAL":
            totals[year, sex] = value
        age = eurostat_age(code)
        if age is not None and sex in SEXES:
            if (year, sex, age) in people:
                raise ValueError(f"edad duplicada: {year} {sex} {code}")
            people[year, sex, age] = float(value)
    return people, totals


def ine_age(label: str) -> int | None:
    if label == "Todas las edades":
        return None
    match = re.fullmatch(r"(\d+) (?:año|años|y más años)", label)
    if not match:
        raise ValueError(f"edad INE no reconocida: {label!r}")
    return int(match.group(1))


def spanish_number(text: str) -> float:
    return float(text.replace(".", "").replace(",", "."))


def ine_population(meta: dict, *, with_scenario: bool):
    people, totals = defaultdict(dict), defaultdict(dict)
    rows = csv.DictReader(io.StringIO(raw_bytes(meta).decode("utf-8-sig")), delimiter=";")
    for row in rows:
        year = int(row["Periodo"])
        if year > PROJECTION_LAST:
            continue
        scenario = INE_SCENARIOS[row["Escenario"]] if with_scenario else "central"
        sex, age = INE_SEXES[row["Sexo"]], ine_age(row["Edad"])
        if age is None:
            totals[scenario][year, sex] = spanish_number(row["Total"])
        elif sex in SEXES:
            people[scenario][year, sex, age] = spanish_number(row["Total"])
    return people, totals


def require_complete(label: str, people: dict, totals: dict, years: range, tolerance: float) -> float:
    """Todas las edades presentes y su suma igual al total publicado. Devuelve el mayor desvio."""
    worst = 0.0
    for year in years:
        for sex in SEXES:
            missing = [a for a in range(OPEN_AGE + 1) if (year, sex, a) not in people]
            if missing:
                raise ValueError(f"{label} {year} {sex}: faltan edades {missing[:5]}")
            gap = abs(sum(people[year, sex, a] for a in range(OPEN_AGE + 1)) - totals[year, sex])
            worst = max(worst, gap)
            if gap > tolerance:
                raise ValueError(f"{label} {year} {sex}: las edades no suman el total (dif. {gap:.0f})")
    return worst


def age_sum(people: dict, year: int, low: int, high: int, sexes=SEXES) -> float:
    return sum(people[year, s, a] for s in sexes for a in range(low, high + 1))


# --- salida -----------------------------------------------------------------------
def write_csv(name: str, header: list[str], rows) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    data = buffer.getvalue().encode("utf-8")
    (OUT / name).write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def write_json(name: str, content) -> None:
    (OUT / name).write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
                            newline="\n")


def source(meta: dict, publication: str, publication_kind: str, **extra) -> dict:
    return {"organismo": meta["organismo"], "url": meta["url_peticion"], "fichero": meta["fichero"],
            "sha256": meta["sha256"], "fecha_publicacion": publication, "tipo_de_fecha": publication_kind,
            "fecha_descarga_utc": meta["fecha_descarga_utc"], **extra}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    metas = sidecars()

    observed, observed_totals = eurostat_population(metas["eurostat_demo_pjan_sexo_edad"], HISTORY_FIRST, 2025)
    european, european_totals = eurostat_population(metas["eurostat_proj_25np"], PROJECTION_FIRST, PROJECTION_LAST)
    central, central_totals = ine_population(metas["ine_prop_36643"], with_scenario=False)
    variants, variant_totals = ine_population(metas["ine_prop_36652"], with_scenario=True)
    for key, value in variants["central"].items():
        if abs(value - central["central"][key]) > 1.0:
            raise ValueError(f"el central de la tabla 36652 no coincide con la 36643 en {key}")

    years = range(PROJECTION_FIRST, PROJECTION_LAST + 1)
    sums = {"demo_pjan": require_complete("demo_pjan", observed, observed_totals, range(HISTORY_FIRST, 2026), 1.0),
            "proj_25np": require_complete("proj_25np", european, european_totals, years, 5.0)}
    for scenario in INE_SCENARIOS.values():
        sums[f"ine_{scenario}"] = require_complete(f"INE {scenario}", variants[scenario], variant_totals[scenario],
                                                   years, 5.0)

    population_rows = []
    for series, scenario, people in (
            ("observado_demo_pjan", "", observed),
            *(("proyeccion_ine_2026", s, variants[s]) for s in INE_SCENARIOS.values()),
            ("proyeccion_eurostat_2025", "linea_base", european)):
        population_rows += [[series, scenario, y, s, a, format(v, ".10g")]
                            for (y, s, a), v in sorted(people.items())]
    population_sha = write_csv("population.csv", ["serie", "escenario", "anio_1_enero", "sexo", "edad", "personas"],
                               population_rows)

    # --- EPA ---
    lfs: dict[tuple, dict] = defaultdict(dict)
    for key, column in (("eurostat_lfsa_argan", "tasa_actividad_pct"), ("eurostat_lfsa_agan", "activos_miles"),
                        ("eurostat_lfsa_egan", "ocupados_miles"), ("eurostat_lfsa_ugan", "parados_miles")):
        for dims, value, flag in cube_rows(metas[key]):
            if dims["age"] in (*LFS_GROUPS, *LFS_EXTRA):
                cell = lfs[int(dims["time"]), dims["sex"], dims["age"]]
                cell[column], cell[column + "_marca"] = value, flag
    columns = ["tasa_actividad_pct", "activos_miles", "ocupados_miles", "parados_miles"]
    flags = [c + "_marca" for c in columns]
    lfs_sha = write_csv("labour_force_survey.csv", ["anio", "sexo", "grupo", *columns, *flags], [
        [y, s, g, *(cell.get(c, "") for c in (*columns, *flags))] for (y, s, g), cell in sorted(lfs.items())])

    # --- horas ---
    national: dict[int, dict] = defaultdict(dict)
    names = {("THS_HW", "EMP_DC"): "horas_totales_miles", ("THS_PER", "EMP_DC"): "ocupados_cn_miles",
             ("THS_HW", "SAL_DC"): "horas_asalariados_miles", ("THS_PER", "SAL_DC"): "asalariados_cn_miles"}
    for dims, value, flag in cube_rows(metas["eurostat_nama_10_a10_e"]):
        cell = national[int(dims["time"])]
        cell[names[dims["unit"], dims["na_item"]]] = value
        if flag:
            cell["marca"] = flag
    hours_columns = list(names.values())
    hours_sha = write_csv("hours_national_accounts.csv", ["anio", *hours_columns, "horas_por_ocupado", "marca"], [
        [y, *(national[y][c] for c in hours_columns),
         format(national[y]["horas_totales_miles"] / national[y]["ocupados_cn_miles"], ".10g"),
         national[y].get("marca", "")]
        for y in sorted(national)])
    weekly_sha = write_csv("weekly_hours_lfs.csv", ["anio", "sexo", "grupo", "horas_semanales", "marca"], sorted(
        [int(d["time"]), d["sex"], d["age"], v, f] for d, v, f in cube_rows(metas["eurostat_lfsa_ewhan2"])))

    # --- compatibilidad entre fuentes ---
    ine = variants["central"]
    bands = {"0-14": (0, 14), "15-64": (15, 64), "65+": (65, OPEN_AGE), "15-74": (15, 74), "total": (0, OPEN_AGE)}
    splice = {name: {"demo_pjan_2025": age_sum(observed, 2025, *b), "ine_2026": age_sum(ine, 2026, *b),
                     "variacion_pct": 100.0 * (age_sum(ine, 2026, *b) / age_sum(observed, 2025, *b) - 1.0)}
              for name, b in bands.items()}
    # Cohortes: quienes tenian a anios en 2025 tienen a+1 en 2026.
    cohort = {f"{low}-{low + 4}": 100.0 * (age_sum(ine, 2026, low + 1, low + 5)
                                           / age_sum(observed, 2025, low, low + 4) - 1.0)
              for low in range(15, 75, 5)}
    versus = {str(y): {name: 100.0 * (age_sum(ine, y, *b) / age_sum(european, y, *b) - 1.0)
                       for name, b in bands.items()} for y in (2026, 2030, 2040, 2047)}
    implied = {}
    for sex in SEXES:
        for group in LFS_GROUPS:
            low, high = (int(x) for x in group[1:].split("-"))
            cell = lfs[2024, sex, group]
            if cell.get("tasa_actividad_pct"):
                survey = 1000.0 * cell["activos_miles"] / (cell["tasa_actividad_pct"] / 100.0)
                resident = 0.5 * (age_sum(observed, 2024, low, high, (sex,))
                                  + age_sum(observed, 2025, low, high, (sex,)))
                implied[f"{sex} {group}"] = 100.0 * (survey / resident - 1.0)
    additivity = {}
    for year in range(HISTORY_FIRST, 2026):
        groups = sum(lfs[year, "T", g].get("activos_miles", 0.0) for g in LFS_GROUPS)
        additivity[str(year)] = round(groups - lfs[year, "T", "Y15-74"]["activos_miles"], 3)
    if max(abs(v) for v in additivity.values()) > 1.0:
        raise ValueError(f"los grupos EPA no suman 15-74: {additivity}")
    write_json("compatibility.json", {
        "suma_de_edades_frente_a_total_publicado_max_personas": sums,
        "grupos_epa_quinquenales_menos_15_74_miles": additivity,
        "enlace_demo_pjan_2025_con_ine_2026": splice,
        "enlace_por_cohortes_quinquenales_pct": cohort,
        "ine_central_frente_a_eurostat_2025_pct": versus,
        "poblacion_epa_implicita_frente_a_residente_2024_pct": implied,
        "nota": "La EPA cubre hogares privados y sus tasas se publican con un decimal: por eso el motor usa "
                "las tasas como indice y ancla el nivel de activos al observado en 2025.",
    })

    ine_date = "2026-06-17"
    catalogue = json.loads(raw_bytes(metas["ine_prop_catalogo"]).decode("utf-8"))
    for table in catalogue:
        if str(table["Id"]) in ("36643", "36652") and "Jun 17" not in table["Ultima_Modificacion"]:
            raise ValueError("la fecha de las tablas INE ha cambiado: revisar")

    def eurostat_source(key: str, **extra) -> dict:
        return source(metas[key], metas[key]["actualizado_fuente"],
                      "ultima actualizacion del dataset (no es la fecha de primera publicacion)", **extra)

    write_json("manifest.json", {
        "id": "demografia_v1",
        "script": "scripts/demografia_normaliza.py",
        "ficheros_sha256": {"population.csv": population_sha, "labour_force_survey.csv": lfs_sha,
                            "hours_national_accounts.csv": hours_sha, "weekly_hours_lfs.csv": weekly_sha},
        "series": {
            "population.csv": {
                "unidad": "personas residentes a 1 de enero", "edad": f"anios cumplidos; {OPEN_AGE} = {OPEN_AGE} y mas",
                "observado_demo_pjan": eurostat_source(
                    "eurostat_demo_pjan_sexo_edad", periodo="2000-2025", estado="observado",
                    metodologia="demo_pjan, poblacion a 1 de enero"),
                "proyeccion_ine_2026": [
                    source(metas[k], ine_date, "ultima modificacion de la tabla", periodo="2026-2048 (extracto)",
                           estado="proyeccion_oficial",
                           metodologia="INE, Proyecciones de Poblacion 2026-2076 (central y sensibilidad)")
                    for k in ("ine_prop_36643", "ine_prop_36652")],
                "proyeccion_eurostat_2025": eurostat_source(
                    "eurostat_proj_25np", periodo="2026-2048", estado="proyeccion_oficial",
                    metodologia="EUROPOP2025, linea base; solo contraste"),
            },
            "labour_force_survey.csv": {
                "unidad": "% de la poblacion del grupo; miles de personas", "periodo": "2000-2025",
                "estado": "observado (EPA/LFS, media anual); marca d = definicion distinta, b = ruptura",
                "fuentes": [eurostat_source(f"eurostat_lfsa_{k}") for k in ("argan", "agan", "egan", "ugan")]},
            "hours_national_accounts.csv": {
                "unidad": "miles de horas y miles de personas (concepto interior)", "periodo": "2000-2025",
                "estado": "observado; la marca p indica provisional. horas_por_ocupado es una derivada",
                "fuentes": [eurostat_source("eurostat_nama_10_a10_e")]},
            "weekly_hours_lfs.csv": {
                "unidad": "horas semanales efectivas, empleo principal", "periodo": "2008-2025",
                "estado": "observado; contexto, no la usa el motor",
                "fuentes": [eurostat_source("eurostat_lfsa_ewhan2")]},
        },
    })
    print(f"Escrito en {OUT}: {len(population_rows)} filas de poblacion, {len(lfs)} celdas EPA")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
