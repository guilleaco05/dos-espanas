"""Primer backtest historico, condicional y sin ajuste a los resultados.

Que se impone desde fuera (observado): activos, horas, exportaciones reales,
consumo e inversion publicos reales, tipo a 10 anios y ajuste deficit-deuda.
Por eso NO es una prueba de capacidad de prediccion: el modelo usa informacion
contemporanea que las referencias ingenuas no tienen.

`run_backtest` es el ejercicio condicional anterior (exportaciones impuestas y
eta_x = eta_m = 0, a corto y largo plazo). `run_exterior_backtest` impone XMKT y la competitividad
observada y deja que el motor calcule el comercio. Como las elasticidades se
estiman con 2002-2025, esas ventanas estan DENTRO de la muestra: no validan.
Los datos son la revision actual de core_v2, no los disponibles en cada momento.

Calibracion: las razones (C) se calculan solo con el anio inicial de cada ventana.
Los parametros centrales (D, H) se eligieron mirando datos hasta 2025, de modo que
ninguna ventana es una validacion limpia fuera de muestra. La variante
"recalibrada_previa" sustituye g_A y u_n por medias anteriores a la ventana.
"""

from __future__ import annotations

import csv
import io
import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from nucleo_contable.init_state import ROOT, Panel, load_panel
from nucleo_contable.schema import AccountingError

from .demand import imports, weighted_demand
from .engine import Conditioning, Trajectory, simulate
from .exterior import ALTERNATIVE, PRINCIPAL, load_external
from .inputs import ExogenousInputs, ExogenousSeries, Mode, ModelParameters, PolicyInputs, SeriesType
from .state import FIRST_INITIAL_YEAR, initial_dynamic_state, load_initial_state

#: (anio inicial, primer anio, ultimo anio, papel). 2020-2021 quedan fuera.
WINDOWS = ((2009, 2010, 2013, "estres: crisis de deuda"),
           (2013, 2014, 2019, "desarrollo"),
           (2021, 2022, 2025, "prueba reservada, imperfecta"))

#: variable -> (indicador del modelo, tipo de referencia ingenua)
VARIABLES: Mapping[str, tuple[str, str]] = {
    "crecimiento_pib_real": ("gdp_real_growth_pct", "media_historica"),
    "crecimiento_consumo": ("consumption", "media_historica"),
    "crecimiento_inversion_total": ("investment", "media_historica"),
    "crecimiento_importaciones": ("imports", "media_historica"),
    "paro": ("unemployment_pct", "ultimo_valor"),
    "inflacion_deflactor_pib": ("inflation_gdp_deflator_pct", "media_historica"),
    "inflacion_ipc": ("inflation_cpi_pct", "media_historica"),
    "crecimiento_salario": ("wage_growth_pct", "media_historica"),
    "ingresos_publicos_pib": ("revenue_gdp_pct", "ultimo_valor"),
    "saldo_publico_pib": ("balance_gdp_pct", "ultimo_valor"),
    "deuda_pib": ("debt_gdp_pct", "ultimo_valor"),
}


class History:
    """Series observadas de core_v2. Un dato ausente es un error, nunca un cero."""

    def __init__(self, panel: Panel) -> None:
        self.panel = panel

    def obs(self, name: str, year: int) -> float:
        return self.panel.observation(name, year).value

    def growth(self, name: str, year: int) -> float:
        return 100.0 * (self.obs(name, year) / self.obs(name, year - 1) - 1.0)

    def value(self, variable: str, year: int) -> float:
        growth_of = {"crecimiento_pib_real": "gdp_real_meur_clv20",
                     "crecimiento_consumo": "household_consumption_real_meur_clv20",
                     "crecimiento_inversion_total": "gfcf_real_meur_clv20",
                     "crecimiento_importaciones": "imports_real_meur_clv20",
                     "inflacion_deflactor_pib": "gdp_deflator_index_2020",
                     "crecimiento_salario": "compensation_per_employee_eur"}
        if variable in growth_of:
            return self.growth(growth_of[variable], year)
        if variable == "paro":
            unemployed = self.obs("unemployment_ths", year)
            return 100.0 * unemployed / (unemployed + self.obs("employment_ths", year))
        if variable == "inflacion_ipc":
            return self.obs("hicp_headline_pct", year)
        numerator = {"ingresos_publicos_pib": "gov_revenue_meur", "saldo_publico_pib": "gov_net_lending_meur",
                     "deuda_pib": "gov_debt_meur"}[variable]
        return 100.0 * self.obs(numerator, year) / self.obs("gdp_nominal_meur", year)

    def naive(self, variable: str, start: int) -> float:
        """Referencia sencilla fijada ANTES de la ventana: nunca usa anios posteriores a `start`."""
        if VARIABLES[variable][1] == "ultimo_valor":
            return self.value(variable, start)
        first = 1997  # primer anio comun a todas las series de crecimiento e inflacion
        years = range(first, start + 1)
        return sum(self.value(variable, y) for y in years) / len(years)


def observed_series(history: History, name: str, source_variable: str, values: tuple[float, ...]) -> ExogenousSeries:
    entry = history.panel.catalog[source_variable]["procedencia"]
    return ExogenousSeries(
        name, SeriesType.OBSERVED, f"observado en core_v2 ({source_variable})", "values", values=values,
        source={"organismo": entry["organismo"], "url": entry["url"],
                "fecha_publicacion": "desconocida (no capturada en la adquisicion)"})


def conditioning_inputs(history: History, start: int, end: int
                        ) -> tuple[ExogenousInputs, tuple[Conditioning, ...]]:
    years = tuple(range(start + 1, end + 1))

    def assumed(name: str, amount: float, basis: str) -> ExogenousSeries:
        return ExogenousSeries(name, SeriesType.ASSUMPTION, basis, "constant", amount=amount)

    def values(name: str, series: tuple[float, ...], basis: str) -> ExogenousSeries:
        return ExogenousSeries(name, SeriesType.ASSUMPTION, basis, "values", values=series)

    series = {s.name: s for s in (
        observed_series(history, "labour_force_ths", "employment_ths", tuple(
            history.obs("employment_ths", y) + history.obs("unemployment_ths", y) for y in years)),
        observed_series(history, "hours_per_worker", "hours_per_worker",
                        tuple(history.obs("hours_per_worker", y) for y in years)),
        assumed("foreign_demand_growth_pct", 0.0, "no se usa: exportaciones impuestas"),
        assumed("foreign_inflation_pct", 2.0, "no se usa: eta_x = eta_m = 0"),
        values("external_rate_change_pp", tuple(
            history.obs("long_rate_10y_pct", y) - history.obs("long_rate_10y_pct", start) for y in years),
            "derivado del tipo observado, con la prima apagada"),
        values("sfa_pct_gdp", tuple(
            100.0 * (history.obs("gov_debt_meur", y) - history.obs("gov_debt_meur", y - 1)
                     + history.obs("gov_net_lending_meur", y)) / history.obs("gdp_nominal_meur", y)
            for y in years), "residuo observado deuda-deficit"),
        assumed("extraordinary_spending_pct_gdp", 0.0, "el gasto historico no se separa"))}

    def real(nominal_name: str, volume_name: str, year: int) -> float:
        """Nivel en euros del anio inicial con la tasa de volumen observada."""
        return history.obs(nominal_name, start) * history.obs(volume_name, year) / history.obs(volume_name, start)

    conditioning = tuple(
        Conditioning(
            exports=real("exports_nominal_meur", "exports_real_meur_clv20", y),
            government_consumption=real("gov_consumption_nominal_meur", "gov_consumption_real_meur_clv20", y),
            # Aproximacion: no hay volumen de inversion publica; se deflacta con el deflactor del PIB.
            government_investment=history.obs("gov_investment_meur", y)
            * history.obs("gdp_deflator_index_2020", start) / history.obs("gdp_deflator_index_2020", y))
        for y in years)
    exogenous = ExogenousInputs(f"backtest_{start + 1}_{end}", Mode.EXPERIMENTAL,
                                "backtest condicional", series, label="BACKTEST CONDICIONAL")
    return exogenous, conditioning


def prior_calibration(history: History, start: int) -> dict[str, float]:
    """g_A y u_n calculados solo con datos hasta el anio inicial."""
    first, name = 1995, "productivity_per_hour_index_2020"
    g_a = math.log(history.obs(name, start) / history.obs(name, first)) / (start - first)
    rates = [history.value("paro", y) for y in range(FIRST_INITIAL_YEAR, start + 1)]
    return {"g_A": g_a, "u_n": sum(rates) / len(rates)}


def model_values(trajectory: Trajectory, initial_investment: float) -> dict[str, list[float]]:
    result: dict[str, list[float]] = {}
    consumption = [trajectory.initial_state.consumption, *trajectory.series("consumption_real_meur_2025")]
    investment = [initial_investment, *(a + b for a, b in zip(
        trajectory.series("private_investment_real_meur_2025"),
        trajectory.series("government_investment_real_meur_2025")))]
    imported = [trajectory.initial_state.imports, *trajectory.series("imports_real_meur_2025")]
    levels = {"consumption": consumption, "investment": investment, "imports": imported}
    for variable, (key, _) in VARIABLES.items():
        if key in levels:
            path = levels[key]
            result[variable] = [100.0 * (b / a - 1.0) for a, b in zip(path, path[1:])]
        else:
            result[variable] = list(trajectory.series(key))
    return result


@dataclass(frozen=True)
class Point:
    window: str
    variant: str
    year: int
    variable: str
    observed: float
    model: float
    naive: float


@dataclass(frozen=True)
class WindowRun:
    window: str
    role: str
    variant: str
    parameters: Mapping[str, float]
    points: tuple[Point, ...]
    warnings: int
    error: str = ""


def run_window(history: History, p: ModelParameters, start: int, end: int, role: str, variant: str,
               overrides: Mapping[str, float], root: Path = ROOT) -> WindowRun:
    window = f"{start + 1}-{end}"
    used = {"sigma_d": 0.0, "eta_x": 0.0, "eta_m": 0.0, "eta_x_lr": 0.0, "eta_m_lr": 0.0, **overrides}
    try:
        parameters = p.with_values(**used)
        exogenous, conditioning = conditioning_inputs(history, start, end)
        initial = load_initial_state(root, year=start)
        trajectory = simulate(initial, parameters, exogenous, PolicyInputs(), years=end - start,
                              bridge_years=0, conditioning=conditioning)
    except AccountingError as error:
        return WindowRun(window, role, variant, used, (), 0, f"{type(error).__name__}: {error}")
    simulated = model_values(trajectory, history.obs("gfcf_nominal_meur", start))
    points = tuple(
        Point(window, variant, start + 1 + k, variable, history.value(variable, start + 1 + k),
              simulated[variable][k], history.naive(variable, start))
        for variable in VARIABLES for k in range(end - start))
    return WindowRun(window, role, variant, used, points, len(trajectory.warnings))


def run_backtest(p: ModelParameters, root: Path = ROOT) -> list[WindowRun]:
    history = History(load_panel(root))
    runs = []
    for start, _, end, role in WINDOWS:
        runs.append(run_window(history, p, start, end, role, "central", {}, root))
        runs.append(run_window(history, p, start, end, role, "recalibrada_previa",
                               prior_calibration(history, start), root))
    return runs


@dataclass(frozen=True)
class Metric:
    window: str
    variant: str
    variable: str
    n: int
    mae: float
    rmse: float
    bias: float  # modelo - observado
    naive_rmse: float
    naive_mae: float
    worst_year: int

    @property
    def rmse_ratio(self) -> float | None:
        return None if self.naive_rmse == 0 else self.rmse / self.naive_rmse


def metrics(runs: list[WindowRun]) -> list[Metric]:
    result = []
    for run in runs:
        for variable in dict.fromkeys(x.variable for x in run.points):
            points = [x for x in run.points if x.variable == variable]
            if not points:
                continue
            errors = [x.model - x.observed for x in points]
            naive = [x.naive - x.observed for x in points]
            n = len(points)
            result.append(Metric(
                run.window, run.variant, variable, n,
                mae=sum(map(abs, errors)) / n, rmse=math.sqrt(sum(e * e for e in errors) / n),
                bias=sum(errors) / n, naive_rmse=math.sqrt(sum(e * e for e in naive) / n),
                naive_mae=sum(map(abs, naive)) / n,
                worst_year=max(points, key=lambda x: abs(x.model - x.observed)).year))
    return result


def import_equation_check(p: ModelParameters, root: Path = ROOT) -> list[tuple[str, int, float, float]]:
    """Ecuacion de importaciones aislada: componentes OBSERVADOS, sin precios relativos.

    Devuelve (ventana, anio, crecimiento observado, crecimiento del modelo).
    """
    history = History(load_panel(root))
    rows = []
    for start, first, end, _ in WINDOWS:
        _, calibration = initial_dynamic_state(load_initial_state(root, year=start), p)
        demand_data = {"household_consumption": "household_consumption_real_meur_clv20",
                       "government_consumption": "gov_consumption_real_meur_clv20",
                       "exports": "exports_real_meur_clv20"}
        base_accounts = load_initial_state(root, year=start).accounts.demand

        def predicted(year: int) -> float:
            def index(name: str) -> float:
                return history.obs(name, year) / history.obs(name, start)

            components = {k: getattr(base_accounts, k) * index(v) for k, v in demand_data.items()}
            investment = index("gfcf_real_meur_clv20")
            components["private_investment"] = base_accounts.private_investment * investment
            components["government_investment"] = base_accounts.government_investment * investment
            components["inventories"] = base_accounts.inventories * index("gdp_real_meur_clv20")
            return imports(weighted_demand(components, calibration.import_weights),
                           reference_imports=calibration.reference_imports,
                           reference_weighted=calibration.reference_weighted_demand,
                           relative_price=1.0, eps_md=p["eps_md"], eta_m=0.0)

        for year in range(first, end + 1):
            before = calibration.reference_imports if year - 1 == start else predicted(year - 1)
            rows.append((f"{first}-{end}", year, history.growth("imports_real_meur_clv20", year),
                         100.0 * (predicted(year) / before - 1.0)))
    return rows


ESTIMATES = ROOT / "parametros" / "estimacion_exterior_v1.json"
PREVIOUS_TRADE = {"eps_xd": 1.0, "eta_x": 0.8, "eps_md": 1.0, "eta_m": 0.5}
TRADE_VARIABLES = ("crecimiento_exportaciones", "crecimiento_importaciones", "crecimiento_pib_real",
                   "deuda_pib")


def coefficient_set(measure: str, variant: str, path: Path = ESTIMATES) -> dict[str, float]:
    """Estimaciones puntuales de una variante, para sensibilidad. Un signo contrario es un error."""
    views = json.loads(path.read_text(encoding="utf-8"))["parametros_por_variante"][measure]
    return {name: items[variant]["estimacion"] for name, items in views.items()}


def exterior_variants() -> dict[str, tuple[str, bool, dict[str, float]]]:
    """nombre -> (medida de competitividad, exportaciones calculadas, parametros sustituidos)."""
    return {
        "q_observado_solo_importaciones": (PRINCIPAL, False, {}),
        "exterior_NRD0": (PRINCIPAL, True, {}),
        "exterior_NRD0_parametros_anteriores": (PRINCIPAL, True, dict(PREVIOUS_TRADE)),
        "exterior_NRD0_sin_excepcionales": (
            PRINCIPAL, True, coefficient_set(PRINCIPAL, "sin_excepcionales_con_constante")),
        "exterior_NRC0": (ALTERNATIVE, True, {}),
        "exterior_NRC0_coeficientes_NRC0": (
            ALTERNATIVE, True, coefficient_set(ALTERNATIVE, "completa_con_constante")),
    }


def exterior_conditioning(history: History, start: int, end: int, measure: str, compute_exports: bool,
                          root: Path = ROOT) -> tuple[ExogenousInputs, tuple[Conditioning, ...]]:
    """XMKT observado como serie exogena y q[t-1] observado como valor impuesto."""
    exogenous, conditioning = conditioning_inputs(history, start, end)
    external = load_external(root)
    meta = external.metadata["xmkt"]
    years = range(start + 1, end + 1)
    demand_series = ExogenousSeries(
        "foreign_demand_growth_pct", SeriesType.OBSERVED,
        "XMKT observado (OCDE EO119); incluye compras de los socios a Espana", "values",
        values=tuple(external.demand_growth_pct(y) for y in years),
        source={"organismo": meta["organismo"], "url": meta["url"],
                "fecha_publicacion": meta["fecha_publicacion"] or "no verificada"})
    conditioning = tuple(
        Conditioning(
            exports=None if compute_exports else c.exports,
            relative_price=external.relative_price(measure, y - 1, base_year=start),
            government_consumption=c.government_consumption,
            government_investment=c.government_investment)
        for y, c in zip(years, conditioning))
    return exogenous.with_series(demand_series), conditioning


def run_exterior_window(history: History, p: ModelParameters, start: int, end: int, role: str,
                        variant: str, root: Path = ROOT) -> WindowRun:
    measure, compute_exports, overrides = exterior_variants()[variant]
    window = f"{start + 1}-{end}"
    used = {"sigma_d": 0.0, **overrides}
    try:
        parameters = p.with_values(**used)
        exogenous, conditioning = exterior_conditioning(history, start, end, measure, compute_exports, root)
        initial = load_initial_state(root, year=start, competitiveness=measure)
        trajectory = simulate(initial, parameters, exogenous, PolicyInputs(), years=end - start,
                              bridge_years=0, conditioning=conditioning)
    except AccountingError as error:
        return WindowRun(window, role, variant, used, (), 0, f"{type(error).__name__}: {error}")
    simulated = model_values(trajectory, history.obs("gfcf_nominal_meur", start))
    exported = [trajectory.initial_state.exports, *trajectory.series("exports_real_meur_2025")]
    simulated["crecimiento_exportaciones"] = [100.0 * (b / a - 1.0) for a, b in zip(exported, exported[1:])]

    def observed(variable: str, year: int) -> float:
        if variable == "crecimiento_exportaciones":
            return history.growth("exports_real_meur_clv20", year)
        return history.value(variable, year)

    def naive(variable: str) -> float:
        if variable == "crecimiento_exportaciones":
            years = range(1997, start + 1)
            return sum(observed(variable, y) for y in years) / len(years)
        return history.naive(variable, start)

    points = tuple(
        Point(window, variant, start + 1 + k, variable, observed(variable, start + 1 + k),
              simulated[variable][k], naive(variable))
        for variable in TRADE_VARIABLES for k in range(end - start)
        if compute_exports or variable != "crecimiento_exportaciones")
    return WindowRun(window, role, variant, used, points, len(trajectory.warnings))


def run_exterior_backtest(p: ModelParameters, root: Path = ROOT) -> list[WindowRun]:
    history = History(load_panel(root))
    return [run_exterior_window(history, p, start, end, role, variant, root)
            for start, _, end, role in WINDOWS for variant in exterior_variants()]


def points_csv(runs: list[WindowRun]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["ventana", "variante", "anio", "variable", "observado", "modelo", "referencia_ingenua"])
    for run in runs:
        for x in run.points:
            writer.writerow([x.window, x.variant, x.year, x.variable, format(x.observed, ".8g"),
                             format(x.model, ".8g"), format(x.naive, ".8g")])
    return buffer.getvalue()


def metrics_csv(rows: list[Metric]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["ventana", "variante", "variable", "n", "mae", "rmse", "sesgo", "mae_ingenua",
                     "rmse_ingenua", "ratio_rmse", "anio_peor_error"])
    for m in rows:
        ratio = "" if m.rmse_ratio is None else format(m.rmse_ratio, ".4g")
        writer.writerow([m.window, m.variant, m.variable, m.n, format(m.mae, ".4g"), format(m.rmse, ".4g"),
                         format(m.bias, ".4g"), format(m.naive_mae, ".4g"), format(m.naive_rmse, ".4g"),
                         ratio, m.worst_year])
    return buffer.getvalue()
