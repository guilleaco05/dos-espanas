"""Compara el escenario actual (reglas de 2025 congeladas) con los ingresos legislados.

Escribe en resultados/motor_0.8.1/ingresos/:
  actual/ y legislado/     trayectorias completas
  comparacion.csv          ingresos, deficit y deuda, 2026-2046, y su diferencia
  recaudacion.csv          incremento por medida y bases, 2026-2046
  efecto_directo.csv       efecto contable sin respuesta macroeconomica
  descomposicion.csv       medidas una a una y acumuladas
  sensibilidades.csv       hipotesis, parametros y escenarios de pensiones, con y sin ingresos
  contraste_airef.csv      mismas definiciones que AIReF (medida completa, no incremento sobre 2025)

Son comparaciones de SUPUESTOS, no previsiones ni politicas de ningun partido.

Uso (desde la raiz):  python scripts/ingresos_compara.py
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
from motor.contributions import (  # noqa: E402
    CONTRIBUTION_COLUMNS,
    ContributionAssumptions,
    build_contribution_plan,
    contribution_accounts,
    contribution_table,
)
from motor.inputs import EXPERIMENTAL_PARAMETERS, PolicyInputs  # noqa: E402
from motor.outputs import write_trajectory  # noqa: E402
from motor.pensions import pension_table  # noqa: E402

SCENARIOS = ROOT / "escenarios"
OUTPUT = ROOT / "resultados" / "motor_0.8.1" / "ingresos"
CURRENT = SCENARIOS / "pensiones" / "pensiones_central_v1.json"
LEGAL = SCENARIOS / "ingresos" / "ingresos_legislados_v1.json"
PENSION_SCENARIOS = ("composicion_observada_v1", "composicion_nula_v1", "revalorizacion_mas_v1",
                     "revalorizacion_menos_v1", "jubilacion_mas1_v1", "jubilacion_menos1_v1", "cobertura_mas_v1",
                     "cobertura_menos_v1", "pensiones_demanda_coherente_v1")
#: (indicador, origen)
INDICATORS = (
    ("revenue_meur", "motor"), ("revenue_gdp_pct", "motor"), ("social_contributions_gdp_pct", "motor"),
    ("balance_meur", "motor"), ("balance_gdp_pct", "motor"), ("primary_balance_gdp_pct", "motor"),
    ("interest_gdp_pct", "motor"), ("debt_meur", "motor"), ("debt_gdp_pct", "motor"),
    ("gdp_real_meur_2025", "motor"), ("gdp_nominal_meur", "motor"), ("unemployment_pct", "motor"),
    ("inflation_cpi_pct", "motor"), ("disposable_income_real_meur_2025", "motor"),
    ("consumption_real_meur_2025", "motor"), ("gasto_pensiones_meur", "pensiones"),
    ("gasto_pensiones_pct_pib", "pensiones"), ("cotizaciones_sistema_ss_meur", "pensiones"),
    ("saldo_cotizaciones_menos_contributivas_pct_pib", "pensiones"))
SUMMARY = ("revenue_gdp_pct", "social_contributions_gdp_pct", "balance_gdp_pct", "debt_gdp_pct",
           "saldo_cotizaciones_menos_contributivas_pct_pib", "gdp_real_meur_2025")
YEARS = ("2030", "2035", "2040", "2046")


def run(exogenous, parameters=None):
    return simulate(load_initial_state(), parameters or load_parameters(), exogenous, PolicyInputs())


def values(trajectory, exogenous) -> dict[str, dict]:
    pensions = {r["periodo"]: r for r in pension_table(trajectory, exogenous.pensions)}
    return {r.period: {name: (r.values[name] if origin == "motor" else pensions[r.period][name])
                       for name, origin in INDICATORS} for r in trajectory.records}


def with_assumptions(exogenous, **changes):
    assumptions = replace(exogenous.contributions.assumptions, **changes)
    return replace(exogenous, contributions=build_contribution_plan(assumptions))


def write(name, header, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    writer.writerows([[format(v, ".9g") if isinstance(v, float) else v for v in row] for row in rows])
    (OUTPUT / name).write_text(buffer.getvalue(), encoding="utf-8", newline="\n")


def direct_effect(base, plan, base_trajectory):
    """Cuotas sobre la senda ACTUAL (mismos salarios, empleo, precios y PIB) y su ahorro de intereses."""
    calibration = base_trajectory.calibration
    previous, cap_index, saved, rows = base_trajectory.initial_state, 1.0, 0.0, []
    gov_share = None
    for record in base_trajectory.records:
        item = plan.year(record.period)
        cap_index = item.cap_index(cap_index, previous.cpi_inflation_pct)
        measures = contribution_accounts(
            item, cap_index=cap_index, wage_ratio=record.state.wage_eur / calibration.reference_wage_eur,
            compensation_ratio=record.state.compensation / calibration.reference_bases.social_contributions)
        if gov_share is None:
            data = item.data.calibration
            gov_share = data["remuneracion_publica_2025_meur"] / data["remuneracion_asalariados_meur"]["2025"]
        split = item.data.legal["mei"]["por_anio"][record.period]
        # Cota superior: parte patronal que pagarian las propias AAPP, con el reparto del MEI.
        own_employer = measures.total_meur * gov_share * split["empresa"] / split["total"]
        interest = record.state.implicit_rate_pct / 100.0 * saved
        saved += measures.total_meur + interest
        gdp = record.state.nominal_gdp
        rows.append([
            record.period, measures.total_meur, 100 * measures.total_meur / gdp,
            100 * (measures.total_meur + interest) / gdp, 100 * saved / gdp,
            record.values["debt_gdp_pct"] - 100 * saved / gdp, 100 * own_employer / gdp])
        previous = record.state
    return rows


def airef_check(legal, trajectory):
    """Cada medida con el contrafactual de AIReF, sobre la senda legislada. No ajusta nada.

    MEI y solidaridad: recaudacion total (contrafactual sin ellas). Tope: frente a un tope que
    subiera solo con la inflacion desde 2024, es decir sin los 1,2 puntos adicionales.
    """
    previous_extra = {}
    for record in trajectory.records:
        item, m = legal.contributions.year(record.period), record.contribution_measures
        data, gdp = item.data, record.state.nominal_gdp
        uplift = data.legal["tope_maximo"]["puntos_adicionales_anuales"] / 100.0
        threshold = data.legal["tope_maximo"]["mensual_publicado_eur"]["2025"] * 12 / data.wage_growth_2025
        cpi_only = m.relative_cap / (1.0 + uplift) ** (item.year - 2023)
        salary_mass = data.tail.total_eur / 1e6 * data.salary_mass_growth_2025
        extra_base = ((data.tail.share(threshold * cpi_only) - data.tail.share(threshold * m.relative_cap))
                      * salary_mass * record.state.compensation
                      / trajectory.calibration.reference_bases.social_contributions)
        rate = data.legal["tipos_generales_2026"]["pct"]["contingencias_comunes"] + m.mei_rate_pct
        previous_extra[record.period] = (
            100 * m.mei_rate_pct / 100 * (m.mei_base_meur + m.cap_extra_base_meur) / gdp,
            100 * extra_base * rate / 100 / gdp,
            100 * m.solidarity_quota_meur / gdp)
    mean = [sum(v[k] for v in previous_extra.values()) / len(previous_extra) for k in range(3)]
    rows = []
    for k, (name, official) in enumerate((("MEI completo", 0.4), ("bases maximas frente a solo inflacion", 0.3),
                                          ("solidaridad completa", 0.1))):
        rows.append([name, previous_extra["2030"][k], previous_extra["2046"][k], mean[k], official])
    return rows


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    current, legal = load_exogenous(CURRENT), load_exogenous(LEGAL)
    base_run, legal_run = run(current), run(legal)
    write_trajectory(OUTPUT / "actual", base_run, current, PolicyInputs())
    write_trajectory(OUTPUT / "legislado", legal_run, legal, PolicyInputs())

    before, after = values(base_run, current), values(legal_run, legal)
    write("comparacion.csv", ["periodo", "indicador", "actual", "legislado", "diferencia"],
          [[year, name, before[year][name], after[year][name], after[year][name] - before[year][name]]
           for year in before for name, _ in INDICATORS])
    table = contribution_table(legal_run, legal.contributions)
    names = [c[0] for c in CONTRIBUTION_COLUMNS]
    write("recaudacion.csv", ["periodo", *names],
          [[r["periodo"], *("" if r[n] is None else r[n] for n in names)] for r in table])
    direct = direct_effect(current, legal.contributions, base_run)
    write("efecto_directo.csv", [
        "periodo", "cuotas_meur", "cuotas_pct_pib", "mejora_saldo_con_intereses_pct_pib",
        "reduccion_deuda_pct_pib", "deuda_pct_pib_efecto_directo",
        "cota_cuota_patronal_de_las_aapp_pct_pib"], direct)

    write("contraste_airef.csv", [
        "medida", "modelo_2030_pct_pib", "modelo_2046_pct_pib", "modelo_media_2026_2046_pct_pib",
        "airef_2026_media_2022_2050_pct_pib"], airef_check(legal, legal_run))

    # Medidas por separado y acumuladas (los efectos aislados no suman exactamente).
    decomposition = []
    for label, measures in (
            ("solo MEI", ("mei",)), ("solo tope maximo", ("base_maxima",)), ("solo solidaridad", ("solidaridad",)),
            ("acumulado 1: MEI", ("mei",)), ("acumulado 2: + tope maximo", ("mei", "base_maxima")),
            ("acumulado 3: + solidaridad (ley vigente)", ("mei", "base_maxima", "solidaridad"))):
        exogenous = with_assumptions(legal, measures=measures)
        trajectory = run(exogenous)
        path = values(trajectory, exogenous)
        income = {r["periodo"]: r["incremento_total_pct_pib"]
                  for r in contribution_table(trajectory, exogenous.contributions)}
        decomposition += [[label, year, income[year],
                           *(path[year][n] - before[year][n] for n in SUMMARY)] for year in YEARS]
    write("descomposicion.csv", ["caso", "periodo", "cuotas_pct_pib", *(f"dif_{n}" for n in SUMMARY)],
          decomposition)

    # Sensibilidades: el mismo par actual / legislado.
    press = current_press_ratio(legal)
    cases = [("central", current, legal, None)]
    for label, changes in (
            ("recaudacion del 50 % del incremento (respuesta de bases)", {"collection_ratio": 0.5}),
            (f"masa sobre el tope ajustada a la cifra de prensa 2025 (x{press:.3f})",
             {"excess_mass_scale": press}),
            ("masa sobre el tope +25 %", {"excess_mass_scale": 1.25}),
            ("base del MEI deducida con tipo 0,80 %", {"mei_calibration_rate_pct": 0.8})):
        cases.append((label, current, with_assumptions(legal, **changes), None))
    cases.append(("parametros experimentales v3", current, legal, load_parameters(EXPERIMENTAL_PARAMETERS)))
    for name in PENSION_SCENARIOS:
        scenario = load_exogenous(SCENARIOS / "pensiones" / f"{name}.json")
        cases.append((name, scenario, replace(scenario, contributions=legal.contributions), None))
    rows = []
    for label, base_exo, legal_exo, parameters in cases:
        a_run, b_run = run(base_exo, parameters), run(legal_exo, parameters)
        a, b = values(a_run, base_exo), values(b_run, legal_exo)
        rows += [[label, year, *(v for n in SUMMARY for v in (a[year][n], b[year][n])),
                  len(a_run.warnings), len(b_run.warnings)] for year in YEARS]
    write("sensibilidades.csv", [
        "caso", "periodo", *(f"{n}_{side}" for n in SUMMARY for side in ("actual", "legislado")),
        "avisos_actual", "avisos_legislado"], rows)

    for file in ("comparacion.csv", "recaudacion.csv", "efecto_directo.csv", "descomposicion.csv",
                 "sensibilidades.csv", "contraste_airef.csv"):
        report(file)
    return 0


def current_press_ratio(legal) -> float:
    """Factor que haria coincidir la cuota 2025 estimada con la cifra publicada en prensa, anualizada.

    La cuota de enero se cobra en febrero: 11 meses cobrados (422,4 M) equivalen a 12/11 en devengo.
    Solo se usa como sensibilidad.
    """
    item = legal.contributions.year(2026)
    estimate = contribution_accounts(item, cap_index=1.0, wage_ratio=1.0, compensation_ratio=1.0)
    observed = item.data.calibration["recaudacion_solidaridad_2025_prensa_meur"]["rango"][1] * 12 / 11
    print(f"cuota de solidaridad 2025 estimada: {estimate.solidarity_frozen_meur:.1f} M EUR; "
          f"prensa anualizada: {observed:.1f}")
    return observed / estimate.solidarity_frozen_meur


def report(name: str) -> None:
    rows = list(csv.reader(io.StringIO((OUTPUT / name).read_text(encoding="utf-8"))))
    header, body = rows[0], rows[1:]
    if name == "comparacion.csv":
        body = [r for r in body if r[0] in ("2026", *YEARS)]
    if name in ("recaudacion.csv", "efecto_directo.csv"):
        body = [r for r in body if r[0] in ("2026", "2027", *YEARS)]
    if name == "sensibilidades.csv":
        body = [r for r in body if r[1] == "2046"]
    print(f"\n== {name}\n" + " | ".join(header))
    for row in body:
        cells = []
        for cell in row:
            try:
                number = float(cell)
                cells.append(cell if number == int(number) else f"{number:,.2f}")
            except ValueError:
                cells.append(cell)
        print(" | ".join(cells))


if __name__ == "__main__":
    raise SystemExit(main())
