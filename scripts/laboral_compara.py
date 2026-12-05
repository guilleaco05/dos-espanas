"""Ejecuta y compara los escenarios del bloque demografico y laboral.

Escribe en resultados/motor_0.7.0/laboral/:
  <escenario>/         trayectoria completa con laboral.csv (parametros de referencia)
  comparacion.csv      actividad y horas x demanda exterior x parametros
  poblacion.csv        caso central con cada proyeccion de poblacion y base de actividad

Son comparaciones de SUPUESTOS, no de politicas ni previsiones.

Uso (desde la raiz):  python scripts/laboral_compara.py
"""

from __future__ import annotations

import csv
import io
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from motor import load_exogenous, load_initial_state, load_parameters, simulate  # noqa: E402
from motor.demography import (  # noqa: E402
    POPULATION_SCENARIOS,
    build_labour_path,
    exogenous_series_items,
    labour_table,
)
from motor.inputs import EXPERIMENTAL_PARAMETERS, PolicyInputs, series_from_dict  # noqa: E402
from motor.outputs import write_trajectory  # noqa: E402

SCENARIOS = ROOT / "escenarios" / "laboral"
OUTPUT = ROOT / "resultados" / "motor_0.7.0" / "laboral"
EFFICIENCY = 0.006  # el mismo de central_demanda_coherente_v1
NAMES = ("laboral_central_v1", "actividad_alta_v1", "actividad_baja_v1", "horas_mas_v1", "horas_menos_v1",
         "horas_tendencia_v1")
FROM_LABOUR = ("poblacion_total_miles", "poblacion_15_64_miles", "dependencia_mayores_pct", "activos_miles",
               "ocupados_miles", "horas_por_ocupado", "horas_totales_base_cn_millones",
               "pib_por_habitante_eur_2025")
FROM_ENGINE = ("gdp_real_meur_2025", "potential_gdp_meur_2025", "output_gap_pct", "unemployment_pct",
               "inflation_cpi_pct", "balance_gdp_pct", "debt_gdp_pct")
HEADER = ["escenario", "poblacion", "base_actividad", "demanda_exterior", "parametros", "periodo",
          *FROM_ENGINE, *FROM_LABOUR, "avisos", "estado"]


def with_assumptions(exogenous, assumptions):
    """Reconstruye las series del bloque a partir de otros supuestos."""
    items = exogenous_series_items(build_labour_path(assumptions))
    return replace(exogenous.with_series(*(series_from_dict(n, i) for n, i in items.items())),
                   labour=assumptions)


def rows_for(case, exogenous, parameters, initial, periods):
    trajectory = simulate(initial, parameters, exogenous, PolicyInputs())  # comprueba las identidades
    path = build_labour_path(exogenous.labour)
    table = {r["periodo"]: r for r in labour_table(trajectory, path)}
    a = exogenous.labour
    demand = "0,6 % fijo" if a.foreign_demand_efficiency_growth is None else "acompania a la oferta"
    return [[case, a.population_scenario, "-".join(map(str, a.base_years)), demand, parameters.set_id, period,
             *(format(trajectory.record(period).values[k], ".8g") for k in FROM_ENGINE),
             *(format(table[period][k], ".8g") for k in FROM_LABOUR),
             len(trajectory.warnings), trajectory.status] for period in periods]


def write(name, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(rows)
    (OUTPUT / name).write_text(buffer.getvalue(), encoding="utf-8", newline="\n")


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    initial = load_initial_state()
    reference = load_parameters()
    for name in (*NAMES, "central_demanda_coherente_v1"):
        exogenous = load_exogenous(SCENARIOS / f"{name}.json")
        write_trajectory(OUTPUT / name, simulate(initial, reference, exogenous, PolicyInputs()), exogenous,
                         PolicyInputs())

    comparison = []
    for parameters in (reference, load_parameters(EXPERIMENTAL_PARAMETERS)):
        for name in NAMES:
            exogenous = load_exogenous(SCENARIOS / f"{name}.json")
            for efficiency in (None, EFFICIENCY):
                variant = exogenous if efficiency is None else with_assumptions(
                    exogenous, replace(exogenous.labour, foreign_demand_efficiency_growth=efficiency))
                comparison += rows_for(name, variant, parameters, initial, ("2030", "2035", "2040", "2046"))
    write("comparacion.csv", comparison)

    central = load_exogenous(SCENARIOS / "laboral_central_v1.json")
    population = []
    for scenario in POPULATION_SCENARIOS:
        for efficiency in (None, EFFICIENCY):
            population += rows_for("poblacion", with_assumptions(central, replace(
                central.labour, population_scenario=scenario, foreign_demand_efficiency_growth=efficiency)),
                reference, initial, ("2035", "2046"))
    population += rows_for("base_actividad", with_assumptions(
        central, replace(central.labour, base_years=(2023, 2024, 2025))), reference, initial, ("2035", "2046"))
    write("poblacion.csv", population)

    print("Valores de 2046, parametros de referencia. Comparacion de SUPUESTOS.\n")
    keys = ("gdp_real_meur_2025", "unemployment_pct", "output_gap_pct", "inflation_cpi_pct", "debt_gdp_pct",
            "activos_miles", "horas_totales_base_cn_millones", "pib_por_habitante_eur_2025")
    for table in (comparison, population):
        print(f"{'caso':<22}{'poblacion':<28}{'demanda':<23}" + "".join(f"{k[:13]:>15}" for k in keys))
        for row in table:
            record = dict(zip(HEADER, row))
            if record["periodo"] == "2046" and record["parametros"] == reference.set_id:
                print(f"{record['escenario']:<22}{record['poblacion'] + ' ' + record['base_actividad']:<28}"
                      f"{record['demanda_exterior']:<23}" + "".join(f"{float(record[k]):>15,.2f}" for k in keys))
        print()
    print(f"Escrito en {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
