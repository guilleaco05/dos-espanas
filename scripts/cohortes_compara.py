"""Compara el modelo de pension media agregada con el modelo por cohortes.

Escribe en resultados/motor_0.8.2/cohortes/:
  <escenario>/          trayectorias completas (cohortes.csv, pensiones.csv, ...)
  comparacion.csv       gasto, ingresos, deficit y deuda por modelo, 2025-2046
  validacion.csv        flujos del primer anio simulado frente a lo observado (no se ajusta con ello,
                        salvo las bajas por clase y la pension de las altas de 2025)
  diferencia.csv        gasto frente al modelo anterior: efecto numero y efecto pension media
  ingresos_pendientes.csv  coste como empleadoras y derechos por el tope, uno a uno
  sensibilidades.csv    hipotesis de cohortes, escenarios de pensiones, demografia y parametros

Son comparaciones de SUPUESTOS. Ninguna variante se elige por la deuda que produce.

Uso (desde la raiz):  python scripts/cohortes_compara.py
"""

from __future__ import annotations

import csv
import io
import math
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from motor import load_exogenous, load_initial_state, load_parameters, simulate  # noqa: E402
from motor.cohorts import CLASSES, cell, cohort_rows, load_cohort_data  # noqa: E402
from motor.contributions import build_contribution_plan  # noqa: E402
from motor.demography import POPULATION_SCENARIOS  # noqa: E402
from motor.inputs import EXPERIMENTAL_PARAMETERS, PolicyInputs, apply_blocks  # noqa: E402
from motor.outputs import write_trajectory  # noqa: E402
from motor.pensions import pension_table  # noqa: E402

SCENARIOS = ROOT / "escenarios"
OUTPUT = ROOT / "resultados" / "motor_0.8.2" / "cohortes"
MODELS = ("anterior_agregado_v1", "cohortes_moderada_v1", "cohortes_salarios_v1", "cohortes_contenida_v1")
YEARS = ("2026", "2030", "2035", "2040", "2046")
ENGINE = ("revenue_gdp_pct", "expenditure_gdp_pct", "balance_gdp_pct", "primary_balance_gdp_pct", "debt_gdp_pct",
          "gdp_real_meur_2025", "inflation_cpi_pct")
PENSION = ("pensiones_contributivas_ss", "gasto_pensiones_meur", "gasto_pensiones_pct_pib",
           "pension_media_contributiva_eur_anio", "pension_media_real_vs_2025",
           "pension_media_sobre_remuneracion_media", "efecto_composicion_pct",
           "saldo_cotizaciones_menos_contributivas_pct_pib")
SHORT = ("gasto_pensiones_pct_pib", "pension_media_sobre_remuneracion_media",
         "saldo_cotizaciones_menos_contributivas_pct_pib", "balance_gdp_pct", "debt_gdp_pct")


def run(exogenous, parameters=None):
    return simulate(load_initial_state(), parameters or load_parameters(), exogenous, PolicyInputs())


def values(trajectory, exogenous) -> dict[str, dict]:
    pensions = {r["periodo"]: r for r in pension_table(trajectory, exogenous.pensions)}
    result = {}
    for record in trajectory.records:
        result[record.period] = {**{k: record.values[k] for k in ENGINE},
                                 **{k: pensions[record.period][k] for k in PENSION}}
    return result


def write(name, header, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows([[format(v, ".9g") if isinstance(v, float) else v for v in row] for row in rows])
    (OUTPUT / name).write_text(buffer.getvalue(), encoding="utf-8", newline="\n")


def load(name):
    return load_exogenous(SCENARIOS / "cohortes" / f"{name}.json")


def rebuild(exogenous, *, cohorts=None, contributions=None, labour=None, pensions=None):
    """Copia del escenario con cambios en las hipotesis de cohortes, ingresos, demografia o pensiones."""
    assumptions = pensions or exogenous.pensions.assumptions
    if cohorts:
        assumptions = replace(assumptions, cohorts=replace(assumptions.cohorts, **cohorts))
    result = apply_blocks(exogenous, labour or exogenous.labour, assumptions)
    if contributions:
        result = replace(result, contributions=build_contribution_plan(
            replace(exogenous.contributions.assumptions, **contributions)))
    return result


def validation(exogenous, trajectory):
    """Primer anio simulado (2026) frente a 2025 observado."""
    data = load_cohort_data()
    rows = {r["clase"]: r for r in cohort_rows(trajectory) if r["periodo"] == "2026"}
    result = []
    for name in (*CLASSES, "total"):
        item = rows[name]
        mean = item["pension_media_eur_anio"]
        exits = item["bajas_fallecimiento"] + item["bajas_otras"]
        observed_in, observed_out = data.movements[2025, "alta", name], data.movements[2025, "baja", name]
        stock_mean = data.stock[2025, name][1]
        result += [
            [name, "altas", item["altas"], observed_in[0]],
            [name, "bajas", exits, observed_out[0]],
            [name, "pension_alta_sobre_media", item["pension_media_altas_eur_anio"] / mean,
             observed_in[1] / stock_mean],
            [name, "pension_baja_sobre_media", item["pension_media_bajas_eur_anio"] / mean,
             observed_out[1] / stock_mean],
            [name, "crecimiento_numero_pct", 100 * (item["pensiones"] / item["pensiones_anio_anterior"] - 1),
             100 * (data.stock[2025, name][0] / data.stock[2024, name][0] - 1)]]
    flows = exogenous.pensions.cohorts.flows[2026]
    ages = [flows.entries[cell(0, 0, a)] + flows.entries[cell(0, 1, a)] for a in range(101)]
    result.append(["jubilacion", "edad_media_de_las_altas", sum(a * n for a, n in enumerate(ages)) / sum(ages),
                   65.33])
    composition = trajectory.record("2026").pensions.composition_pct
    result.append(["total", "crecimiento_extra_pension_media_pct", composition,
                   float(data.decomposition[-1]["crecimiento_extra_observado_pct"])])
    result.append(["total", "de_ello_resto_supuesto_pct", exogenous.pensions.cohorts.residual_pct(2026),
                   data.estimated_residual_pct])
    return result


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    pure = load_exogenous(SCENARIOS / "ingresos" / "ingresos_legislados_v1.json")
    runs = {"anterior_0_8_1_sin_coste_empleadoras": (pure, run(pure))}
    for name in (*MODELS, "cohortes_moderada_demanda_coherente_v1"):
        exogenous = load(name)
        trajectory = run(exogenous)
        runs[name] = (exogenous, trajectory)
        write_trajectory(OUTPUT / name, trajectory, exogenous, PolicyInputs())
    paths = {name: values(t, e) for name, (e, t) in runs.items()}
    write("comparacion.csv", ["modelo", "periodo", *ENGINE, *PENSION, "avisos"],
          [[name, year, *(path[year][k] for k in (*ENGINE, *PENSION)), len(runs[name][1].warnings)]
           for name, path in paths.items() for year in path])

    moderate, moderate_run = runs["cohortes_moderada_v1"]
    write("validacion.csv", ["clase", "indicador", "modelo_2026", "observado_2025"],
          validation(moderate, moderate_run))

    old = paths["anterior_agregado_v1"]
    rows = []
    for name in MODELS[1:]:
        for year in YEARS:
            new = paths[name][year]
            count = math.log(new["pensiones_contributivas_ss"] / old[year]["pensiones_contributivas_ss"])
            mean = math.log(new["pension_media_contributiva_eur_anio"]
                            / old[year]["pension_media_contributiva_eur_anio"])
            rows.append([name, year, 100 * count, 100 * mean,
                         new["gasto_pensiones_pct_pib"] - old[year]["gasto_pensiones_pct_pib"],
                         new["debt_gdp_pct"] - old[year]["debt_gdp_pct"]])
    write("diferencia.csv", ["modelo", "periodo", "numero_log_pct", "pension_media_nominal_log_pct",
                             "dif_gasto_pib_pp", "dif_deuda_pib_pp"], rows)

    # Efectos pendientes de las cotizaciones, uno a uno sobre la variante moderada.
    pending = []
    for label, cohorts, contributions in (
            ("completo (coste como empleadoras y derechos al 100 %)", None, None),
            ("sin coste como empleadoras", None, {"public_employer_cost": False}),
            ("sin derechos por la base adicional del tope", {"rights_pass_through": 0.0}, None),
            ("derechos al 50 %", {"rights_pass_through": 0.5}, None),
            ("sin ninguno de los dos", {"rights_pass_through": 0.0}, {"public_employer_cost": False})):
        exogenous = rebuild(moderate, cohorts=cohorts, contributions=contributions)
        trajectory = run(exogenous)
        path = values(trajectory, exogenous)
        for year in YEARS:
            record = trajectory.record(year)
            gdp = record.state.nominal_gdp
            m = record.contribution_measures
            pending.append([label, year, 100 * m.total_meur / gdp, 100 * m.public_employer_meur / gdp,
                            (record.pensions.cohort.rights_factor - 1) * 100,
                            *(path[year][k] for k in SHORT)])
    write("ingresos_pendientes.csv", ["caso", "periodo", "cuotas_pib_pct", "coste_empleadoras_pib_pct",
                                      "pension_inicial_por_derechos_pct", *SHORT], pending)

    cases = [(name, runs[name][0], None) for name in MODELS]
    # Sensibilidad: cuanto resto haria falta para que 2026 igualara el 1,17 % del modelo anterior.
    matched = (moderate.pensions.cohorts.residual_start_pct
               + runs["anterior_agregado_v1"][0].pensions.composition_start_pct
               - moderate_run.records[0].pensions.composition_pct)
    for label, changes in (
            ("resto no explicado = 0", {"residual_start_pct": 0.0}),
            ("resto no explicado persistente", {"residual_long_run_pct": load_cohort_data().estimated_residual_pct}),
            ("carreras +0,45 % anual (ventana 2021-2025)", {"career_effect_pct": 0.45}),
            ("carreras -0,37 % anual (ventana 2022-2025)", {"career_effect_pct": -0.37}),
            ("pension inicial constante en terminos reales (estres)", {"initial_pension": "precios"}),
            ("bajas sin calibrar (tabla INE tal cual)", {"calibrate_exits": False}),
            ("resto que iguala el crecimiento extra de 2026 al 1,17 %", {"residual_start_pct": matched})):
        cases.append((f"moderada: {label}", rebuild(moderate, cohorts=changes), None))
    cases.append(("moderada: demanda exterior coherente", runs["cohortes_moderada_demanda_coherente_v1"][0], None))
    for name in MODELS:
        cases.append((f"{name} | parametros v3", runs[name][0], load_parameters(EXPERIMENTAL_PARAMETERS)))
    for scenario in ("revalorizacion_mas_v1", "revalorizacion_menos_v1", "jubilacion_mas1_v1",
                     "jubilacion_menos1_v1", "cobertura_mas_v1", "cobertura_menos_v1"):
        other = load_exogenous(SCENARIOS / "pensiones" / f"{scenario}.json").pensions.assumptions
        assumptions = replace(other, cohorts=moderate.pensions.assumptions.cohorts, basis="sensibilidad")
        cases.append((f"moderada: {scenario}", rebuild(moderate, pensions=assumptions), None))
    for population in POPULATION_SCENARIOS:
        if population == moderate.labour.population_scenario:
            continue
        for name in ("anterior_agregado_v1", "cohortes_moderada_v1"):
            base = runs[name][0]
            cases.append((f"{name} | poblacion {population}",
                          rebuild(base, labour=replace(base.labour, population_scenario=population)), None))
    rows = []
    for label, exogenous, parameters in cases:
        trajectory = run(exogenous, parameters)
        path = values(trajectory, exogenous)
        rows += [[label, year, *(path[year][k] for k in SHORT), len(trajectory.warnings)] for year in YEARS]
    write("sensibilidades.csv", ["caso", "periodo", *SHORT, "avisos"], rows)

    for file in ("comparacion.csv", "validacion.csv", "diferencia.csv", "ingresos_pendientes.csv",
                 "sensibilidades.csv"):
        report(file)
    return 0


def report(name: str) -> None:
    rows = list(csv.reader(io.StringIO((OUTPUT / name).read_text(encoding="utf-8"))))
    header, body = rows[0], rows[1:]
    if name == "comparacion.csv":
        body = [r for r in body if r[1] in YEARS]
    if name in ("ingresos_pendientes.csv", "diferencia.csv"):
        body = [r for r in body if r[1] in ("2030", "2046")]
    if name == "sensibilidades.csv":
        body = [r for r in body if r[1] == "2046"]
    print(f"\n== {name}\n" + " | ".join(header))
    for row in body:
        cells = []
        for item in row:
            try:
                number = float(item)
                cells.append(item if number == int(number) else f"{number:,.2f}")
            except ValueError:
                cells.append(item)
        print(" | ".join(cells))


if __name__ == "__main__":
    raise SystemExit(main())
