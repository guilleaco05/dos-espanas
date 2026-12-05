"""Ejecuta los escenarios de pensiones y los contrasta con las proyecciones oficiales.

Escribe en resultados/motor_0.8.0/pensiones/:
  <escenario>/             trayectoria completa con pensiones.csv y laboral.csv
  escenarios.csv           cada supuesto, con parametros de referencia y experimentales
  demografia.csv           caso central con cada proyeccion de poblacion y demanda exterior
  referencia_oficial.csv   modelo frente a Ageing Report 2024 y AIReF 2025 (sin ajustar nada)
  descomposicion.csv       por que difiere el gasto/PIB de la referencia europea

Son comparaciones de SUPUESTOS, no de politicas ni previsiones.

Uso (desde la raiz):  python scripts/pensiones_compara.py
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
from motor.demography import POPULATION_SCENARIOS  # noqa: E402
from motor.inputs import EXPERIMENTAL_PARAMETERS, PolicyInputs, apply_blocks  # noqa: E402
from motor.outputs import write_trajectory  # noqa: E402
from motor.pensions import load_pension_data, pension_table  # noqa: E402

SCENARIOS = ROOT / "escenarios"
OUTPUT = ROOT / "resultados" / "motor_0.8.0" / "pensiones"
NAMES = ("pensiones_central_v1", "pensiones_demanda_coherente_v1", "composicion_observada_v1",
         "composicion_nula_v1", "revalorizacion_mas_v1", "revalorizacion_menos_v1", "jubilacion_mas1_v1",
         "jubilacion_menos1_v1", "cobertura_mas_v1", "cobertura_menos_v1")
WITHOUT = ("laboral_central_v1", "central_demanda_coherente_v1")
YEARS = ("2030", "2035", "2040", "2046")
ENGINE = ("gdp_real_meur_2025", "output_gap_pct", "unemployment_pct", "inflation_cpi_pct", "balance_gdp_pct",
          "primary_balance_gdp_pct", "interest_gdp_pct", "debt_gdp_pct")
PENSION = ("pensiones_contributivas_ss", "pensionistas_contributivos", "gasto_pensiones_meur",
           "gasto_pensiones_pct_pib", "pension_media_real_vs_2025", "pension_media_sobre_remuneracion_media",
           "saldo_cotizaciones_menos_contributivas_pct_pib")
HEADER = ["caso", "poblacion", "demanda_exterior", "parametros", "periodo", *ENGINE, *PENSION, "avisos", "estado"]


def case_rows(label, exogenous, parameters, initial):
    trajectory = simulate(initial, parameters, exogenous, PolicyInputs())  # comprueba las identidades
    pensions = ({} if exogenous.pensions is None
                else {r["periodo"]: r for r in pension_table(trajectory, exogenous.pensions)})
    a = exogenous.labour
    demand = "0,6 % fijo" if a.foreign_demand_efficiency_growth is None else "acompania a la oferta"
    return [[label, a.population_scenario, demand, parameters.set_id, year,
             *(format(trajectory.record(year).values[k], ".8g") for k in ENGINE),
             *("" if not pensions else format(pensions[year][k], ".8g") for k in PENSION),
             len(trajectory.warnings), trajectory.status] for year in YEARS]


def write(name, header, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    (OUTPUT / name).write_text(buffer.getvalue(), encoding="utf-8", newline="\n")


def reference_tables(initial, parameters):
    exogenous = load_exogenous(SCENARIOS / "pensiones" / "pensiones_central_v1.json")
    trajectory = simulate(initial, parameters, exogenous, PolicyInputs())
    model = {int(r["periodo"]): r for r in pension_table(trajectory, exogenous.pensions)}
    data = load_pension_data()
    official, decomposition = [], []
    for year in (2025, 2030, 2035, 2040, 2046):
        row = model[year]
        official.append(["gasto_publico_pensiones_pct_pib", year, format(row["gasto_pensiones_pct_pib"], ".6g"),
                         format(data.ageing_report["gasto_publico_pensiones_pct_pib", year], ".6g"),
                         "Ageing Report 2024"])
        official.append(["pensionistas_o_pensiones_miles", year,
                         format(row["pensionistas_contributivos"] / 1000, ".6g"),
                         format(data.ageing_report["pensionistas_miles", year], ".6g"),
                         "Ageing Report 2024 (definicion de pensionista distinta: no comparar niveles)"])
    for (name, year), value in sorted(data.airef.items()):
        if year in model:
            official.append([name, year, format(model[year]["gasto_pensiones_pct_pib"], ".6g"), value,
                             "AIReF Opinion 2/25"])

    # ln(gasto/PIB) = ln(pensiones/ocupados) + ln(pension media/remuneracion media) + ln(masa salarial/PIB)
    def parts(year):
        state = trajectory.initial_state if year == 2025 else trajectory.record(year).state
        row = model[year]
        count = sum(row[k] for k in ("pensiones_contributivas_ss", "pensiones_clases_pasivas",
                                     "pensiones_no_contributivas"))
        pay = state.compensation / state.employment_ths
        return (row["gasto_pensiones_pct_pib"], count / state.employment_ths,
                row["gasto_pensiones_meur"] / count / pay, state.compensation / state.nominal_gdp, count)

    first = parts(2025)
    for year in (2030, 2035, 2046):
        now = parts(year)
        total, per_job, benefit, share, count = (math.log(b / a) for a, b in zip(first, now))
        assert abs(total - per_job - benefit - share) < 1e-6
        ar = {k: math.log(data.ageing_report[k, year] / data.ageing_report[k, 2025]) for k in (
            "gasto_publico_pensiones_pct_pib", "pensionistas_miles", "ratio_prestacion_pct")}
        decomposition.append([year, *(format(v, ".5g") for v in (
            total, count, per_job, benefit, share, ar["gasto_publico_pensiones_pct_pib"], ar["pensionistas_miles"],
            ar["ratio_prestacion_pct"]))])
    return official, decomposition


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    initial, reference = load_initial_state(), load_parameters()
    for name in NAMES:
        exogenous = load_exogenous(SCENARIOS / "pensiones" / f"{name}.json")
        write_trajectory(OUTPUT / name, simulate(initial, reference, exogenous, PolicyInputs()), exogenous,
                         PolicyInputs())

    rows = []
    for parameters in (reference, load_parameters(EXPERIMENTAL_PARAMETERS)):
        for name in WITHOUT:
            rows += case_rows(f"SIN MODULO: {name}", load_exogenous(SCENARIOS / "laboral" / f"{name}.json"),
                              parameters, initial)
        for name in NAMES:
            rows += case_rows(name, load_exogenous(SCENARIOS / "pensiones" / f"{name}.json"), parameters, initial)
    write("escenarios.csv", HEADER, rows)

    central = load_exogenous(SCENARIOS / "pensiones" / "pensiones_central_v1.json")
    demography = []
    for population in POPULATION_SCENARIOS:
        for efficiency in (None, 0.006):
            labour = replace(central.labour, population_scenario=population,
                             foreign_demand_efficiency_growth=efficiency)
            demography += case_rows("pensiones_central", apply_blocks(central, labour, central.pensions.assumptions),
                                    reference, initial)
    write("demografia.csv", HEADER, demography)

    official, decomposition = reference_tables(initial, reference)
    write("referencia_oficial.csv", ["indicador", "anio", "modelo", "oficial", "fuente"], official)
    write("descomposicion.csv", [
        "anio", "modelo_ln_gasto_pib", "modelo_ln_pensiones", "modelo_ln_pensiones_por_ocupado",
        "modelo_ln_pension_media_sobre_remuneracion", "modelo_ln_masa_salarial_pib", "ar_ln_gasto_pib",
        "ar_ln_pensionistas", "ar_ln_ratio_prestacion"], decomposition)

    index = {name: k for k, name in enumerate(HEADER)}
    keys = ("gasto_pensiones_pct_pib", "saldo_cotizaciones_menos_contributivas_pct_pib", "balance_gdp_pct",
            "debt_gdp_pct", "inflation_cpi_pct", "avisos")
    print("Valores de 2046. Comparacion de SUPUESTOS.\n")
    for title, table in (("escenarios", rows), ("demografia", demography)):
        print(title)
        print(f"{'caso':<46}{'poblacion':<28}{'demanda':<23}{'param':<22}" + "".join(f"{k[:13]:>15}" for k in keys))
        for row in table:
            if row[index["periodo"]] != "2046":
                continue
            cells = "".join(f"{float(row[index[k]]):>15.2f}" if row[index[k]] != "" else f"{'-':>15}"
                            for k in keys)
            print(f"{row[0]:<46}{row[1]:<28}{row[2]:<23}{row[3]:<22}{cells}")
        print()
    for row in official:
        print(row)
    for row in decomposition:
        print(row)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
