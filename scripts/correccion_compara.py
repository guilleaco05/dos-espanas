"""Compara la version 0.8.2 (escenarios v1) con la correccion 0.8.3 (escenarios v2).

Escribe en resultados/motor_0.8.3/:
  <escenario_v2>/        trayectorias completas
  viudedad.csv           plantilla, altas, bajas y gasto de viudedad, antes y despues
  viudedad_edad.csv      lo mismo por sexo y grupo de edad (2026 y 2046)
  viudedad_contraste.csv enero-septiembre de 2026 frente a los mismos meses de 2025
  descomposicion.csv     crecimiento del gasto contributivo, observado y simulado
  enero.csv              subida de enero de la pension media frente a la revalorizacion general
  comparacion.csv        gasto, deficit y deuda de todas las variantes, 2025-2046
  pasos.csv              cuanto aporta cada correccion por separado
  jubilacion.csv         retraso o adelanto de la edad efectiva, con efecto en la pension inicial
  sensibilidades.csv     hipotesis de viudedad, resto, escenarios y parametros

Ningun dato de 2026 se usa para estimar ningun parametro: 2026 solo sirve de contraste.

Uso (desde la raiz):  python scripts/correccion_compara.py
"""

from __future__ import annotations

import csv
import io
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from cohortes_compara import load, rebuild, run, values  # noqa: E402
from motor import load_exogenous, load_parameters  # noqa: E402
from motor import cohorts as coh  # noqa: E402
from motor.demography import POPULATION_SCENARIOS, SEXES, RetirementShift  # noqa: E402
from motor.inputs import EXPERIMENTAL_PARAMETERS, PolicyInputs  # noqa: E402
from motor.outputs import write_trajectory  # noqa: E402
from motor.pensions import PROFILE_GROUPS, _ages, load_pension_data  # noqa: E402
from motor.widowhood import load_correction_data  # noqa: E402

OUTPUT = ROOT / "resultados" / "motor_0.8.3"
VARIANTS = ("cohortes_moderada", "cohortes_salarios", "cohortes_contenida")
YEARS = ("2026", "2030", "2035", "2040", "2046")
KEYS = ("gasto_pensiones_pct_pib", "pensiones_contributivas_ss", "pension_media_sobre_remuneracion_media",
        "saldo_cotizaciones_menos_contributivas_pct_pib", "balance_gdp_pct", "debt_gdp_pct")
#: Puntos de pension inicial por anio de retraso. Los parametros son legales (LGSS art. 210);
#: que parte de las nuevas pensiones se beneficia de cada uno NO se conoce: es un rango.
DELAY_EFFECTS = (
    ("sin efecto en la pension inicial", 0.0),
    ("un anio mas cotizado (art. 210.1)", coh.LEGAL_ACCRUAL_POINTS_PER_YEAR),
    ("complemento por demora (art. 210.2)", coh.LEGAL_DELAY_BONUS_PCT),
    ("ambos a la vez (cota superior)", coh.LEGAL_ACCRUAL_POINTS_PER_YEAR + coh.LEGAL_DELAY_BONUS_PCT))
CORRECTION = load_correction_data()


def write(name, header, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows([[format(v, ".9g") if isinstance(v, float) else v for v in row] for row in rows])
    (OUTPUT / name).write_text(buffer.getvalue(), encoding="utf-8", newline="\n")


# --- viudedad ----------------------------------------------------------------------
def widow_cells(plan, year, name, sex, ages):
    flows, k = plan.flows[year], coh.WIDOWHOOD
    return sum(getattr(flows, name)[coh.cell(k, sex, a)] for a in ages)


def widow_exits(plan, year, sex, ages):
    """Bajas por celda de destino (edad al final del anio), para sumar con la plantilla."""
    flows, k = plan.flows[year], coh.WIDOWHOOD
    sources = [coh.cell(k, sex, a) for a in range(coh.AGES) if min(a + 1, coh.MAX_AGE) in ages]
    return sum(flows.deaths[i] + flows.other_exits[i] for i in sources)


def widowhood_tables(runs):
    totals, by_age = [], []
    for version, name in (("0.8.2", "cohortes_moderada_v1"), ("0.8.3", "cohortes_moderada_v2")):
        exogenous, trajectory = runs[name]
        plan = exogenous.pensions.cohorts
        for record in trajectory.records:
            year, item = int(record.period), record.pensions.cohort.classes["viudedad"]
            sexes = [(widow_cells(plan, year, "counts", j, range(coh.AGES)),
                      widow_cells(plan, year, "entries", j, range(coh.AGES))) for j in range(len(SEXES))]
            totals.append([version, year, item.stock, item.entries, item.deaths + item.other_exits,
                           item.stock - item.previous, sexes[0][0], sexes[1][0], sexes[0][1], sexes[1][1],
                           item.payroll, 100 * item.payroll / record.state.nominal_gdp,
                           100 * item.stock / exogenous.pensions.year(year).pensions_count["contributivas_ss"]])
        for year in (2026, 2046):
            for j, sex in enumerate(SEXES):
                for group in PROFILE_GROUPS[3:]:
                    ages = _ages(group)
                    by_age.append([version, year, sex, group, widow_cells(plan, year, "counts", j, ages),
                                   widow_cells(plan, year, "entries", j, ages), widow_exits(plan, year, j, ages)])
    profile = load_pension_data().profile
    for sex in SEXES:
        for group in PROFILE_GROUPS[3:]:
            by_age.append(["observado (1-10-2026)", 2026, sex, group, profile["viudedad", sex, group], "", ""])
    write("viudedad.csv", ["version", "anio", "pensiones", "altas", "bajas", "variacion", "pensiones_hombres",
                           "pensiones_mujeres", "altas_hombres", "altas_mujeres", "gasto_meur", "gasto_pct_pib",
                           "peso_en_pensiones_contributivas_pct"], totals)
    write("viudedad_edad.csv", ["version", "anio", "sexo", "grupo", "pensiones", "altas", "bajas"], by_age)

    rows = []
    for movement in ("alta", "baja"):
        for kind in (*coh.CLASSES, "total"):
            for sex in ("T", *SEXES):
                before = CORRECTION.flows["2025_ene_sep", movement, sex, kind][0]
                after = CORRECTION.flows["2026_ene_sep", movement, sex, kind][0]
                model = {}
                for version, name in (("v1", "cohortes_moderada_v1"), ("v2", "cohortes_moderada_v2")):
                    exogenous, trajectory = runs[name]
                    plan = exogenous.pensions.cohorts
                    observed_2025 = CORRECTION.flows["2025", movement, "T", kind][0]
                    if sex == "T":
                        classes = trajectory.record("2026").pensions.cohort.classes
                        items = classes.values() if kind == "total" else [classes[kind]]
                        value = sum(c.entries if movement == "alta" else c.deaths + c.other_exits for c in items)
                        model[version] = 100 * (value / observed_2025 - 1)
                    elif kind == "viudedad" and movement == "alta":
                        value = widow_cells(plan, 2026, "entries", SEXES.index(sex), range(coh.AGES))
                        by_sex = CORRECTION.observed_entries(2025)
                        model[version] = 100 * (value / by_sex[sex] - 1)
                    else:
                        model[version] = ""
                rows.append([movement, kind, sex, before, after, 100 * (after / before - 1),
                             model["v1"], model["v2"]])
    write("viudedad_contraste.csv", ["movimiento", "clase", "sexo", "observado_ene_sep_2025",
                                     "observado_ene_sep_2026", "observado_variacion_pct",
                                     "modelo_0_8_2_2026_sobre_2025_pct", "modelo_0_8_3_2026_sobre_2025_pct"], rows)


# --- descomposicion del crecimiento del gasto --------------------------------------
def additive(previous, final, rate, entry_pay, exit_pay_revalued, previous_count, count):
    """Crecimiento (%) de la nomina en piezas. exit_pay_revalued: en euros del periodo final."""
    growth = final / previous - 1
    entries, exits = entry_pay / previous, -exit_pay_revalued / previous
    count_growth = count / previous_count - 1
    mean_growth = (1 + growth) / (1 + count_growth) - 1
    return {"gasto": 100 * growth, "numero": 100 * count_growth, "pension_media": 100 * mean_growth,
            "pension_media_sobre_revalorizacion": 100 * ((1 + mean_growth) / (1 + rate) - 1),
            "revalorizacion_general": 100 * rate, "altas": 100 * entries, "bajas": 100 * exits,
            "resto": 100 * (growth - rate - entries - exits)}


def flow_pay(period, movement):
    count, mean = CORRECTION.flows[period, movement, "T", "total"]
    return count * mean / 1e6


def observed_windows():
    payroll = CORRECTION.payroll
    # Diciembre 2024 -> diciembre 2025: la misma ventana anual que usa el modelo.
    (n0, p0), (n1, p1) = payroll["2024-12-31", "total"], payroll["2025-12-31", "total"]
    rate = CORRECTION.revaluation_pct[2025] / 100
    december = additive(p0, p1, rate, flow_pay("2025", "alta"), flow_pay("2025", "baja"), n0, n1)
    # 1 octubre 2025 -> 1 octubre 2026: altas y bajas de octubre 2025 a septiembre 2026.
    (n0, p0), (n1, p1) = payroll["2025-10-01", "total"], payroll["2026-10-01", "total"]
    rate = CORRECTION.revaluation_pct[2026] / 100
    pays = {}
    for movement in ("alta", "baja"):
        fourth_quarter = flow_pay("2025", movement) - flow_pay("2025_ene_sep", movement)
        pays[movement] = fourth_quarter * (1 + rate) + flow_pay("2026_ene_sep", movement)
    october = additive(p0, p1, rate, pays["alta"], pays["baja"], n0, n1)
    # Media de enero-octubre sobre la media de los mismos meses: solo numero y pension media.
    averages = {}
    for year in (2025, 2026):
        months = [payroll[f"{year}-{m:02d}-01", "total"] for m in range(1, 11)]
        averages[year] = (sum(n for n, _ in months) / 10, sum(p for _, p in months) / 10)
    (n0, p0), (n1, p1) = averages[2025], averages[2026]
    growth, count = p1 / p0 - 1, n1 / n0 - 1
    average = {"gasto": 100 * growth, "numero": 100 * count,
               "pension_media": 100 * ((1 + growth) / (1 + count) - 1),
               "pension_media_sobre_revalorizacion": 100 * ((1 + growth) / (1 + count) / (1 + rate) - 1),
               "revalorizacion_general": 100 * rate}
    return {"observado dic2024-dic2025": december, "observado 1oct2025-1oct2026": october,
            "observado media ene-oct 2026/2025": average}


def modelled(record):
    detail, accounts = record.pensions.cohort, record.pensions
    rate = accounts.revaluation_pct / 100
    return additive(detail.total("previous_payroll"), detail.payroll, rate, detail.total("entry_payroll"),
                    detail.total("exit_payroll") * (1 + rate), detail.total("previous"), detail.total("stock"))


def decomposition_tables(runs):
    columns = observed_windows()
    for label, name in (("0.8.2 moderada 2026", "cohortes_moderada_v1"),
                        ("0.8.3 moderada 2026", "cohortes_moderada_v2"),
                        ("0.8.3 salarios 2026", "cohortes_salarios_v2"),
                        ("0.8.3 contenida 2026", "cohortes_contenida_v2")):
        columns[label] = modelled(runs[name][1].record("2026"))
    for year in ("2030", "2035", "2046"):
        columns[f"0.8.3 moderada {year}"] = modelled(runs["cohortes_moderada_v2"][1].record(year))
    concepts = ("gasto", "numero", "pension_media", "revalorizacion_general", "altas", "bajas", "resto",
                "pension_media_sobre_revalorizacion")
    write("descomposicion.csv", ["concepto_pct", *columns],
          [[c, *(columns[k].get(c, "") for k in columns)] for c in concepts])

    samples = {int(r["anio"]): float(r["media_inicial_eur_mes"])
               for r in load_pension_data().composition_samples}
    rows = []
    for year in (2024, 2025, 2026):
        count, pay = CORRECTION.payroll[f"{year - 1}-12-31", "total"]
        step = 100 * (samples[year] / (pay * 1e6 / count) - 1)
        rate = CORRECTION.revaluation_pct[year]
        rows.append([year, step, rate, step - rate])
    write("enero.csv", ["anio", "pension_media_enero_sobre_diciembre_pct", "revalorizacion_general_pct",
                        "diferencia_pp"], rows)


# --- jubilacion --------------------------------------------------------------------
def retirement_cases(runs):
    rows = []
    for variant in VARIANTS:
        base = runs[f"{variant}_v2"][0]
        cases = [("sin cambio de edad", 0.0, 0.0, True)]
        for years in (1.0, -1.0):
            cases += [(label, years, pct, True) for label, pct in DELAY_EFFECTS]
        cases.append(("un anio mas tarde SIN mover la actividad, sin efecto en la pension", 1.0, 0.0, False))
        for label, years, pct, moves in cases:
            shift = RetirementShift(years, 2027, 2035) if years else None
            assumptions = replace(base.pensions.assumptions, retirement_age=shift,
                                  retirement_age_moves_activity=moves, basis="sensibilidad de la edad efectiva",
                                  cohorts=replace(base.pensions.assumptions.cohorts,
                                                  delay_pension_pct_per_year=pct))
            exogenous = rebuild(base, pensions=assumptions)
            trajectory = run(exogenous)
            path = values(trajectory, exogenous)
            for year in ("2035", "2046"):
                record = trajectory.record(year)
                detail = record.pensions.cohort
                retirement = detail.classes["jubilacion"]
                gdp = record.state.nominal_gdp
                rows.append([variant, years, label, pct, year, retirement.stock,
                             retirement.entry_payroll * 1e6 / retirement.entries,
                             100 * record.revenue.social_contributions / gdp,
                             *(path[year][k] for k in KEYS), len(trajectory.warnings)])
    write("jubilacion.csv", ["variante", "anios_de_retraso", "caso", "pct_pension_inicial_por_anio", "anio",
                             "pensiones_jubilacion", "pension_inicial_jubilacion_eur_anio",
                             "cotizaciones_pct_pib", *KEYS, "avisos"], rows)


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    runs = {}
    for name in ("anterior_agregado_v1", *(f"{v}_v1" for v in VARIANTS), *(f"{v}_v2" for v in VARIANTS),
                 "cohortes_moderada_demanda_coherente_v2"):
        exogenous = load(name)
        runs[name] = (exogenous, run(exogenous))
        if name.endswith("_v2"):
            write_trajectory(OUTPUT / name, runs[name][1], exogenous, PolicyInputs())
    paths = {name: values(t, e) for name, (e, t) in runs.items()}
    write("comparacion.csv", ["modelo", "periodo", *KEYS, "gdp_real_meur_2025", "avisos"],
          [[name, year, *(path[year][k] for k in (*KEYS, "gdp_real_meur_2025")), len(runs[name][1].warnings)]
           for name, path in paths.items() for year in path])
    widowhood_tables(runs)
    decomposition_tables(runs)

    # Cada correccion por separado (el reparto depende del orden: se dan los dos caminos).
    steps = []
    corrections = (("0.8.2", {}),
                   ("solo viudedad", {"widowhood": "fallecimiento_conyuge"}),
                   ("solo resto dic-dic", {"residual_basis": "diciembre"}),
                   ("0.8.3 (ambas)", {"widowhood": "fallecimiento_conyuge", "residual_basis": "diciembre"}))
    for variant in VARIANTS:
        for label, changes in corrections:
            base = runs[f"{variant}_v1"][0]
            exogenous = rebuild(base, cohorts=changes) if changes else base
            trajectory = run(exogenous)
            path = values(trajectory, exogenous)
            first = trajectory.record("2026").pensions.cohort
            growth = 100 * (first.payroll / first.total("previous_payroll") - 1)
            steps += [[variant, label, year, growth, *(path[year][k] for k in KEYS)] for year in YEARS]
    write("pasos.csv", ["variante", "paso", "periodo", "crecimiento_gasto_contributivo_2026_pct", *KEYS], steps)

    retirement_cases(runs)

    moderate = runs["cohortes_moderada_v2"][0]
    observed_residual = load_correction_data()
    cases = [(f"{v}_v2", runs[f"{v}_v2"][0], None) for v in VARIANTS]
    for label, changes in (
            ("viudedad: sin diferencia de edad entre conyuges", {"widow_age_gap_years": 0.0}),
            ("viudedad: diferencia de edad de 5 anios", {"widow_age_gap_years": 5.0}),
            ("viudedad: altas por fallecido casado -1 % anual (ilustrativo)", {"widow_ratio_change_pct": -1.0}),
            ("viudedad: altas por fallecido casado +1 % anual (ilustrativo)", {"widow_ratio_change_pct": 1.0}),
            ("resto estimado con 2023-2025",
             {"residual_start_pct": observed_residual.residual_pct((2023, 2024, 2025))}),
            ("resto no explicado = 0", {"residual_start_pct": 0.0}),
            ("resto no explicado persistente", {"residual_long_run_pct": observed_residual.residual_pct()}),
            ("carreras +0,45 % anual", {"career_effect_pct": 0.45}),
            ("carreras -0,37 % anual", {"career_effect_pct": -0.37}),
            ("pension inicial constante en terminos reales (estres)", {"initial_pension": "precios"}),
            ("bajas sin calibrar (tabla INE tal cual)", {"calibrate_exits": False}),
            ("sin derechos por la base adicional del tope", {"rights_pass_through": 0.0})):
        cases.append((f"moderada: {label}", rebuild(moderate, cohorts=changes), None))
    for scenario in ("revalorizacion_mas_v1", "revalorizacion_menos_v1", "cobertura_mas_v1", "cobertura_menos_v1"):
        other = load_exogenous(ROOT / "escenarios" / "pensiones" / f"{scenario}.json").pensions.assumptions
        assumptions = replace(other, cohorts=moderate.pensions.assumptions.cohorts, basis="sensibilidad")
        cases.append((f"moderada: {scenario}", rebuild(moderate, pensions=assumptions), None))
    for population in POPULATION_SCENARIOS:
        if population != moderate.labour.population_scenario:
            cases.append((f"moderada: poblacion {population}",
                          rebuild(moderate, labour=replace(moderate.labour, population_scenario=population)), None))
    cases.append(("moderada: demanda exterior coherente", runs["cohortes_moderada_demanda_coherente_v2"][0], None))
    for variant in VARIANTS:
        cases.append((f"{variant}_v2 | parametros v3", runs[f"{variant}_v2"][0],
                      load_parameters(EXPERIMENTAL_PARAMETERS)))
    rows = []
    for label, exogenous, parameters in cases:
        trajectory = run(exogenous, parameters)
        path = values(trajectory, exogenous)
        widow = trajectory.record("2046").pensions.cohort.classes["viudedad"].stock
        rows += [[label, year, *(path[year][k] for k in KEYS), widow, len(trajectory.warnings)] for year in YEARS]
    write("sensibilidades.csv", ["caso", "periodo", *KEYS, "viudedad_2046", "avisos"], rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
