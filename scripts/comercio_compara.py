"""Compara configuraciones de comercio: trayectorias y diagnosticos de comportamiento.

Mismo escenario tecnico para todas. Las variantes de lambda y de elasticidad de
precio a largo plazo son SENSIBILIDAD: no se ha elegido ningun valor con ellas.
Los horizontes de mas de 21 anios son pruebas de estres con datos ficticios, sin prima
de deuda y sin regla fiscal. Son diagnosticos numericos: NINGUNO es un criterio de
aprobado y ninguno valida el modelo para prever.

  estabilidad    amplitud de (con choque - sin choque) en ventanas sucesivas
  magnitud       efecto en el anio del choque o de la politica, y a 2046
  convergencia   distancia al estado estacionario con anclas coherentes

Uso (desde la raiz):  python scripts/comercio_compara.py
Escribe resultados/motor_0.6.0/comercio/.
"""

from __future__ import annotations

import csv
import io
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from motor import load_exogenous, load_initial_state, load_parameters, simulate  # noqa: E402
from motor.inputs import (  # noqa: E402
    ExogenousInputs,
    ExogenousSeries,
    Mode,
    PolicyChange,
    PolicyInputs,
    SeriesType,
    Shock,
)
from nucleo_contable.schema import AccountingError  # noqa: E402

OUTPUT = ROOT / "resultados" / "motor_0.6.0" / "comercio"
YEARS = ("2026", "2027", "2030", "2035", "2040", "2046")
VARIABLES = ("gdp_real_meur_2025", "gdp_real_growth_pct", "output_gap_pct", "unemployment_pct",
             "inflation_cpi_pct", "exports_gdp_pct", "imports_gdp_pct", "net_exports_gdp_pct",
             "exports_deviation_from_long_run_pct", "imports_deviation_from_long_run_pct",
             "balance_gdp_pct", "debt_gdp_pct")
STRESS_YEARS = 240
#: Ventana de la envolvente: mas larga que el ciclo, para no comparar fases distintas.
ENVELOPE_WINDOW = 30
ENVELOPE_YEARS = 150
#: Superavit ficticio por ajuste deficit-deuda en las pruebas largas: evita que la deuda
#: sea no positiva al subir impuestos. Con sigma_d = 0 la deuda no afecta a la economia.
STRESS_SFA_PCT = 4.0
SHOCKS = {
    "demanda_menos5_inflacion_mas2": Shock(demand_pp=-5, inflation_pp=2),
    "demanda_mas5": Shock(demand_pp=5),
    "inflacion_mas3": Shock(inflation_pp=3),
    "demanda_exterior_menos10": Shock(foreign_demand_log=-0.10),
}
#: Extremos de las elasticidades-precio de largo plazo dentro de sus rangos declarados.
PRICE_EXTREMES = {"precio_minimo": (0.3, 0.2), "precio_maximo": (1.5, 1.2)}


def parameters(name: str):
    return load_parameters(ROOT / "parametros" / f"motor_parametros_{name}.json")


def configurations() -> dict[str, tuple[str, object]]:
    """nombre -> (clase, parametros)."""
    v3 = parameters("v3")
    result = {
        "referencia_unitaria_v1": ("configuracion", parameters("v1")),
        "sin_separacion_v2": ("configuracion", parameters("v2")),
        "corto_largo_v3": ("configuracion", v3),
    }
    for speed in (0.1, 0.6, 1.0):
        result[f"v3_lambda_{speed}"] = ("sensibilidad", v3.with_values(lambda_x=speed, lambda_m=speed))
    result["v3_precio_largo_plazo_unitario"] = ("sensibilidad", v3.with_values(eta_x_lr=1.0, eta_m_lr=1.0))
    result["v3_precio_largo_igual_corto"] = (
        "sensibilidad", v3.with_values(eta_x_lr=v3["eta_x"], eta_m_lr=v3["eta_m"]))
    return result


def technical():
    return load_exogenous(ROOT / "escenarios" / "tecnico_constante_v1.json")


def price_extreme(p, eta_x: float, eta_m: float):
    """Cambia las elasticidades-precio de largo plazo; sin separacion, tambien las de corto."""
    values = {"eta_x_lr": eta_x, "eta_m_lr": eta_m}
    if p["lambda_x"] == 0 and p["lambda_m"] == 0:
        values.update(eta_x=eta_x, eta_m=eta_m)
    return p.with_values(**values)


def stress(p, years: int = STRESS_YEARS, *, shocks=None, policy: PolicyInputs = PolicyInputs(),
           foreign_inflation: float | None = None, sfa: float = 0.0):
    """Exogenos constantes y sin prima de deuda.

    La demanda exterior crece como el potencial y, si no se indica otra cosa, la
    inflacion exterior iguala `pi_obj`: asi el estado estacionario existe.
    """
    inflation = p["pi_obj"] if foreign_inflation is None else foreign_inflation
    series = {
        name: ExogenousSeries(name, SeriesType.FICTITIOUS, "prueba de estres",
                              "hold_initial" if amount is None else "constant", amount=amount)
        for name, amount in (("labour_force_ths", None), ("hours_per_worker", None),
                             ("foreign_demand_growth_pct", 100.0 * math.expm1(p["g_A"])),
                             ("foreign_inflation_pct", inflation),
                             ("external_rate_change_pp", 0.0), ("sfa_pct_gdp", sfa),
                             ("extraordinary_spending_pct_gdp", 0.0))}
    exogenous = ExogenousInputs("estres", Mode.TEST, "solo estres", series).with_shocks(shocks or {})
    return simulate(load_initial_state(), p.with_values(sigma_d=0.0), exogenous, policy,
                    years=years, bridge_years=0)


def deviation(other, base, name: str) -> list[float]:
    return [a - b for a, b in zip(other.series(name), base.series(name))]


def envelope(values, start: int = 0, window: int = ENVELOPE_WINDOW) -> list[float]:
    """Maximo valor absoluto en ventanas completas y consecutivas desde `start`."""
    return [max(abs(v) for v in values[i:i + window])
            for i in range(start, len(values) - window + 1, window)]


def shock_response(p, shock: Shock, years: int = ENVELOPE_YEARS):
    """(con choque en t3, sin choque), con anclas coherentes."""
    return stress(p, years, shocks={"t3": shock}), stress(p, years)


def policy_response(p, instrument: str, years: int = ENVELOPE_YEARS):
    """(con +1 pp permanente desde t3, sin cambio)."""
    changed = PolicyInputs().with_change(PolicyChange(instrument, "t3", 1.0))
    return (stress(p, years, policy=changed, sfa=STRESS_SFA_PCT), stress(p, years, sfa=STRESS_SFA_PCT))


def behaviour(p) -> dict[str, float]:
    """Diagnosticos separados por estabilidad, magnitud y convergencia."""
    initial, exogenous = load_initial_state(), technical()
    base = simulate(initial, p, exogenous, PolicyInputs())
    result: dict[str, float] = {}

    # Magnitud: informativa, sin umbral.
    shocked = simulate(initial, p, exogenous.with_shocks({"2030": Shock(demand_pp=-3)}), PolicyInputs())
    effect = deviation(shocked, base, "output_gap_pct")
    at = base.periods.index("2030")
    result["magnitud_choque_demanda_menos3_impacto"] = effect[at]
    result["magnitud_choque_demanda_menos3_en_2046"] = effect[-1]
    # Los instrumentos que existian cuando se publico esta comparacion.
    for name in ("iva", "irpf", "is", "g", "ig"):
        policy = PolicyInputs().with_change(PolicyChange(name, "2027", 1.0))
        gap = deviation(simulate(initial, p, exogenous, policy), base, "output_gap_pct")
        result[f"magnitud_politica_{name}_impacto"] = gap[base.periods.index("2027")]
        result[f"magnitud_politica_{name}_en_2046"] = gap[-1]

    # Estabilidad: cociente entre la ultima y la primera ventana, y si cae en todas.
    configurations_to_test = {"central": p, **{k: price_extreme(p, *v) for k, v in PRICE_EXTREMES.items()}}
    for label, q in configurations_to_test.items():
        for shock_name, shock in SHOCKS.items():
            other, quiet = shock_response(q, shock)
            found = envelope(deviation(other, quiet, "output_gap_pct"))
            key = f"estabilidad_{label}_{shock_name}"
            result[f"{key}_ultima_sobre_primera"] = found[-1] / found[0]
            result[f"{key}_ventana_2"] = found[1]
            result[f"{key}_ventana_5"] = found[-1]
            result[f"{key}_envolvente_decreciente"] = float(all(b < a for a, b in zip(found, found[1:])))

    # Convergencia: anclas coherentes, ano 300 de una trayectoria con un choque inicial.
    final = stress(p, 300, shocks={"t3": SHOCKS["demanda_menos5_inflacion_mas2"]}).final.values
    result["convergencia_coherente_brecha_300"] = final["output_gap_pct"]
    result["convergencia_coherente_ipc_menos_objetivo_300"] = final["inflation_cpi_pct"] - p["pi_obj"]
    result["convergencia_coherente_paro_menos_un_300"] = final["unemployment_pct"] - p["u_n"]
    result["escenario_tecnico_ipc_2046"] = base.final.values["inflation_cpi_pct"]
    result["escenario_tecnico_brecha_2046"] = base.final.values["output_gap_pct"]
    return result


def build() -> tuple[str, str]:
    paths, metrics = io.StringIO(), io.StringIO()
    path_writer = csv.writer(paths, lineterminator="\n")
    metric_writer = csv.writer(metrics, lineterminator="\n")
    path_writer.writerow(["configuracion", "clase", "anio", *VARIABLES, "avisos_totales", "error"])
    found: dict[str, dict[str, float]] = {}
    for name, (kind, p) in configurations().items():
        try:
            trajectory = simulate(load_initial_state(), p, technical(), PolicyInputs())
            if kind == "configuracion" and name != "sin_separacion_v2":
                found[name] = behaviour(p)
        except AccountingError as error:
            path_writer.writerow([name, kind, "", *[""] * len(VARIABLES), "", f"{type(error).__name__}: {error}"])
            continue
        for year in YEARS:
            values = trajectory.record(year).values
            path_writer.writerow([name, kind, year,
                                  *["" if values.get(v) is None else format(values[v], ".8g") for v in VARIABLES],
                                  len(trajectory.warnings), ""])
    metric_writer.writerow(["diagnostico", *found])
    for key in next(iter(found.values())):
        # Por debajo de 1e-8 solo hay ruido numerico.
        metric_writer.writerow([key, *["0" if abs(m[key]) < 1e-8 else format(m[key], ".4g")
                                       for m in found.values()]])
    return paths.getvalue(), metrics.getvalue()


if __name__ == "__main__":
    trajectories, diagnostics = build()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "trayectorias.csv").write_text(trajectories, encoding="utf-8", newline="\n")
    (OUTPUT / "diagnosticos_v1_v3.csv").write_text(diagnostics, encoding="utf-8", newline="\n")
    for row in csv.reader(io.StringIO(diagnostics)):
        print(f"{row[0]:75}" + " ".join(f"{v[:24]:>24}" for v in row[1:]))
