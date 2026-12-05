"""Diagnosticos del arranque del paro y de la diferencia de horas totales.

No cambia el motor ni ajusta parametros. Escribe en resultados/motor_0.8.0/diagnosticos/:
  paro_descomposicion.csv   cambio anual del paro por termino de la ecuacion (suma exacta)
  paro_demanda.csv          crecimiento de la demanda y aportacion de cada componente
  paro_contrafactuales.csv  un supuesto cada vez; los efectos NO se suman
  horas.csv                 conciliacion de las horas totales, 2000-2025

Uso (desde la raiz):  python scripts/diagnostico_laboral.py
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
from motor.demography import load_demography  # noqa: E402
from motor.inputs import PolicyInputs  # noqa: E402
from motor.pensions import DATASET as PENSION_DATA  # noqa: E402
from nucleo_contable.init_state import load_panel  # noqa: E402

OUTPUT = ROOT / "resultados" / "motor_0.8.0" / "diagnosticos"
CASES = {"tecnico_constante": "tecnico_constante_v1", "laboral_central": "laboral/laboral_central_v1",
         "pensiones_central": "pensiones/pensiones_central_v1"}
YEARS = ("2026", "2027", "2028", "2029")


def run(name, parameters=None, initial=None, exogenous=None):
    return simulate(initial or load_initial_state(), parameters or load_parameters(),
                    exogenous or load_exogenous(ROOT / "escenarios" / f"{name}.json"), PolicyInputs())


def write(name, header, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows([[format(v, ".8g") if isinstance(v, float) else v for v in row] for row in rows])
    (OUTPUT / name).write_text(buffer.getvalue(), encoding="utf-8", newline="\n")
    print(f"\n== {name}")
    print(" | ".join(header))
    for row in rows:
        print(" | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in row))


def unemployment_terms(trajectory):
    p = trajectory.parameters
    previous = trajectory.initial_state
    for record in trajectory.records:
        if record.period not in YEARS:
            break
        s = record.state
        growth = 100 * math.log(s.gdp / previous.gdp)
        potential = 100 * math.log(s.potential / previous.potential)
        okun = -p["beta_u"] * (growth - potential)
        reversion = -p["kappa"] * (previous.unemployment_pct - p["u_n"])
        wages = p["eps_uw"] * previous.real_wage_gap_pp
        change = s.unemployment_pct - previous.unemployment_pct
        assert abs(okun + reversion + wages - change) < 1e-9
        yield [record.period, growth, potential, okun, reversion, wages, change, s.unemployment_pct]
        previous = s


def demand_rows(trajectory):
    before = None
    initial_weights = trajectory.calibration.import_weights
    previous = trajectory.initial_state
    for record in trajectory.records:
        if record.period not in YEARS:
            break
        volumes = record.volumes
        if before is None:  # componentes observados 2025
            demand = load_initial_state().accounts.demand
            before = {n: getattr(demand, n) for n in (*initial_weights, "imports")}
        now = {n: getattr(volumes, n) for n in before}
        yield [record.period, *(100 * (now[n] - before[n]) / previous.gdp for n in before)]
        before, previous = now, record.state


def counterfactuals():
    initial, p = load_initial_state(), load_parameters()
    base_exo = load_exogenous(ROOT / "escenarios" / "laboral" / "laboral_central_v1.json")
    coherent = load_exogenous(ROOT / "escenarios" / "laboral" / "central_demanda_coherente_v1.json")
    u0 = initial.unemployment_pct
    cases = [
        ("base (laboral central)", {}),
        ("activos constantes (escenario tecnico)",
         {"exogenous": load_exogenous(ROOT / "escenarios" / "tecnico_constante_v1.json")}),
        ("paro estructural = paro observado 2025", {"parameters": p.with_values(u_n=min(u0, 14.0))}),
        ("sin retorno del paro a u_n (kappa = 0)", {"parameters": p.with_values(kappa=0.0)}),
        ("sin efecto del coste salarial sobre el empleo", {"parameters": p.with_values(eps_uw=0.0)}),
        ("sin cambio de competitividad heredado de 2025",
         {"initial": replace(initial, previous_relative_price=1.0)}),
        ("demanda exterior que acompania a la oferta", {"exogenous": coherent}),
        ("inversion sin canal de tipo real", {"parameters": p.with_values(iota_r=0.0)}),
        ("sin correccion del indicador de ahorro", {"parameters": p.with_values(c_s=0.0)}),
        ("brecha inicial -1 % (hueco de capacidad en 2025)", {"parameters": p.with_values(x_initial=-0.01)}),
        ("brecha inicial +1 %", {"parameters": p.with_values(x_initial=0.01)}),
        ("Okun bajo (beta_u = 0,28)", {"parameters": p.with_values(beta_u=0.28)}),
        ("parametros experimentales v3",
         {"parameters": load_parameters(ROOT / "parametros" / "motor_parametros_v3.json")}),
    ]
    for label, changes in cases:
        trajectory = simulate(changes.get("initial", initial), changes.get("parameters", p),
                              changes.get("exogenous", base_exo), PolicyInputs())
        yield [label, *(trajectory.record(y).values["unemployment_pct"] for y in YEARS),
               trajectory.record("2026").values["gdp_real_growth_pct"]]


def observed_context():
    panel, survey = load_panel(ROOT), load_demography().survey
    rows = []
    for year in range(2021, 2026):
        def value(name, y=year):
            return panel.observation(name, y).value
        lf = float(survey[year, "T", "Y15-74"]["activos_miles"])
        before = float(survey[year - 1, "T", "Y15-74"]["activos_miles"])
        employed = float(survey[year, "T", "Y15-74"]["ocupados_miles"])
        employed_before = float(survey[year - 1, "T", "Y15-74"]["ocupados_miles"])
        rows.append([year, 100 * (value("gdp_real_meur_clv20") / value("gdp_real_meur_clv20", year - 1) - 1),
                     100 * (lf / before - 1), 100 * (employed / employed_before - 1),
                     value("unemployment_rate_pct")])
    return rows


def hours_rows():
    demography = load_demography()
    text = (ROOT / PENSION_DATA / "employment_concepts.csv").read_text(encoding="utf-8")
    concepts = {int(r["anio"]): r for r in csv.DictReader(io.StringIO(text))}
    for year in (2005, 2010, 2015, 2019, 2020, 2022, 2023, 2024, 2025):
        model_lfs = float(demography.survey[year, "T", "Y15-74"]["ocupados_miles"])
        all_lfs = float(demography.survey[year, "T", "Y_GE15"]["ocupados_miles"])
        national = float(concepts[year]["ocupados_nacional_miles"])
        domestic = float(concepts[year]["ocupados_interior_miles"])
        accounts = demography.hours[year]
        if abs(float(accounts["ocupados_cn_miles"]) - domestic) > 1:
            raise ValueError("ocupados de Contabilidad Nacional distintos en dos fuentes")
        per_worker = float(accounts["horas_por_ocupado"])
        total = float(accounts["horas_totales_miles"]) / 1000
        model = model_lfs * per_worker / 1000
        parts = [100 * math.log(model_lfs / all_lfs), 100 * math.log(all_lfs / national),
                 100 * math.log(national / domestic)]
        assert abs(sum(parts) - 100 * math.log(model / total)) < 1e-6
        yield [year, total, model, 100 * (model / total - 1), *parts, per_worker, total * 1000 / model_lfs]


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    terms, demand = [], []
    for label, name in CASES.items():
        trajectory = run(name)
        terms += [[label, *row] for row in unemployment_terms(trajectory)]
        demand += [[label, *row] for row in demand_rows(trajectory)]
    write("paro_descomposicion.csv", ["caso", "anio", "crec_pib_log", "crec_potencial_log", "termino_okun_pp",
                                      "retorno_a_un_pp", "coste_salarial_pp", "cambio_paro_pp", "paro_pct"], terms)
    names = [*run("tecnico_constante_v1").calibration.import_weights, "importaciones"]
    write("paro_demanda.csv", ["caso", "anio", *(f"var_{n}_pct_pib" for n in names)], demand)
    write("paro_contrafactuales.csv", ["supuesto", *(f"paro_{y}" for y in YEARS), "crec_pib_2026"],
          list(counterfactuals()))
    write("observado_2021_2025.csv", ["anio", "crec_pib_real_pct", "crec_activos_pct", "crec_ocupados_pct",
                                      "paro_pct"], observed_context())
    write("horas.csv", ["anio", "horas_cn_millones", "horas_modelo_millones", "diferencia_pct",
                        "cobertura_edad_epa_log", "epa_frente_a_cn_residentes_log", "nacional_frente_a_interior_log",
                        "horas_por_ocupado_cn", "horas_cn_por_ocupado_epa"], list(hours_rows()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
