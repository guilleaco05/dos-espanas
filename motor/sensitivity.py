"""Sensibilidad determinista y viabilidad de las combinaciones.

Tres niveles, que no deben mezclarse:
  - un parametro cada vez dentro de su rango declarado;
  - escenarios conjuntos "plausibles" (varios supuestos moderados a la vez);
  - extremos: todos los parametros en sus limites. Sirven para localizar donde se
    rompe el modelo, no para describir la incertidumbre.
Los rangos son intervalos elegidos, no distribuciones: nada de esto es una
probabilidad ni un intervalo de confianza. "Plausible" es un juicio del proyecto.
"""

from __future__ import annotations

import csv
import hashlib
import io
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from nucleo_contable.schema import AccountingError

from .engine import NoSolutionError, Trajectory, simulate
from .inputs import ExogenousInputs, ExogenousSeries, ModelParameters, PolicyInputs, SeriesType
from .state import InitialState

#: Resultados finales que se comparan. No se agregan en un indice.
OUTCOMES = ("gdp_real_meur_2025", "unemployment_pct", "inflation_cpi_pct", "debt_gdp_pct",
            "balance_gdp_pct", "primary_balance_gdp_pct", "imports_gdp_pct")

#: Variantes conjuntas de parametros: apagan o fuerzan un canal.
STRUCTURAL_VARIANTS: Mapping[str, Mapping[str, float]] = MappingProxyType({
    "sin_segunda_ronda": {"psi": 0.0},
    "sin_canales_de_oferta": {"alpha_g": 0.0, "alpha_p": 0.0, "eps_l": 0.0, "iota_cit": 0.0},
    "sin_canal_de_capital": {"alpha_g": 0.0, "alpha_p": 0.0},
    "sin_competitividad": {"eta_x": 0.0, "eta_m": 0.0, "eta_x_lr": 0.0, "eta_m_lr": 0.0},
    "sin_ajuste_gradual": {"lambda_x": 0.0, "lambda_m": 0.0},
    "sin_coste_salarial_en_empleo": {"eps_uw": 0.0},
    "sin_prima_de_deuda": {"sigma_d": 0.0},
    "prima_de_deuda_maxima": {"sigma_d": 0.05},
    "iva_traslado_integro": {"chi": 1.0},
})


@dataclass(frozen=True)
class SensitivityRow:
    group: str
    case: str
    detail: str
    outcomes: Mapping[str, float] | None  # None si la combinacion no es ejecutable
    warnings: int
    viability: str
    error: str = ""


def classify_error(error: AccountingError) -> str:
    text = str(error)
    if isinstance(error, NoSolutionError):
        return "inviable: sin solucion anual estable"
    for fragment, label in (
        ("inflacion no es estable", "rechazada: parametros fuera de la condicion de estabilidad"),
        ("deuda no positiva", "inviable: deuda no positiva (fuera del dominio)"),
        ("tipo implicito negativo", "inviable: tipo implicito negativo (fuera del dominio)"),
        ("gastos.interest", "inviable: tipo implicito negativo (fuera del dominio)"),
        ("paro imposible", "inviable: paro fuera de 0-100 %"),
        ("contenido importado", "rechazada: contenido importado de un componente >= 1"),
    ):
        if fragment in text:
            return label
    return f"inviable: {type(error).__name__}"


def viability(trajectory: Trajectory) -> str:
    codes = {w.code for w in trajectory.warnings}
    final, previous = trajectory.final.values, trajectory.records[-2].values
    if "deuda" in codes and final["debt_gdp_pct"] > previous["debt_gdp_pct"] > 180:
        return "ejecutable, senda de deuda explosiva sin reaccion fiscal"
    return "ejecutable con avisos" if codes else "ejecutable sin avisos"


def run_case(group, case, detail, initial, parameters_factory, exogenous, policy) -> SensitivityRow:
    try:
        trajectory = simulate(initial, parameters_factory(), exogenous, policy)
    except AccountingError as error:  # se informa, no se oculta
        return SensitivityRow(group, case, detail, None, 0, classify_error(error),
                              f"{type(error).__name__}: {error}")
    outcomes = {name: trajectory.final.values[name] for name in OUTCOMES}
    return SensitivityRow(group, case, detail, outcomes, len(trajectory.warnings), viability(trajectory))


def one_at_a_time(initial: InitialState, p: ModelParameters, exogenous: ExogenousInputs,
                  policy: PolicyInputs, names: tuple[str, ...] | None = None) -> list[SensitivityRow]:
    rows = []
    for name in names or tuple(p.specs):
        spec = p.specs[name]
        for side, value in (("bajo", spec.low), ("alto", spec.high)):
            detail = f"{name}={value}"
            if name == "pi_obj":
                detail += " (inflacion exterior sin cambiar: las anclas pueden diferir)"
            rows.append(run_case("uno_a_uno", f"{name}:{side}", detail, initial,
                                 lambda n=name, v=value: p.with_values(**{n: v}), exogenous, policy))
    return rows


def assumption(name: str, rule: str, amount: float) -> ExogenousSeries:
    return ExogenousSeries(name, SeriesType.ASSUMPTION, "variante de sensibilidad", rule, amount=amount)


def with_constants(exogenous: ExogenousInputs, **amounts: float) -> ExogenousInputs:
    return exogenous.with_series(*(assumption(n, "constant", v) for n, v in amounts.items()))


#: Intervalos de los motores de deuda: (parametro o serie, valores).
DEBT_DRIVERS_PARAMETERS: Mapping[str, tuple[float, ...]] = MappingProxyType({
    "elas_cotiz": (0.8, 0.9, 1.0), "elas_irpf": (0.8, 1.0, 1.3), "elas_iva": (0.9, 1.0, 1.4),
    "elas_is": (0.8, 1.0, 2.0), "elas_resto": (0.8, 1.0, 1.2), "elas_lr": (0.95, 1.0, 1.05),
    "g_A": (0.002, 0.004, 0.006, 0.008, 0.010), "sigma_d": (0.0, 0.02, 0.05),
})
DEBT_DRIVERS_SERIES: Mapping[str, tuple[float, ...]] = MappingProxyType({
    "external_rate_change_pp": (-1.0, 0.0, 1.0, 2.0),
    # Desplaza el deficit primario: transferencia a hogares (+) o recorte (-), % del PIB al anio.
    "extraordinary_spending_pct_gdp": (-1.0, 0.0, 1.0),
    "sfa_pct_gdp": (-1.0, 0.0, 0.42, 1.0),
})


def debt_drivers(initial: InitialState, p: ModelParameters, exogenous: ExogenousInputs,
                 policy: PolicyInputs) -> list[SensitivityRow]:
    rows = []
    for name, values in DEBT_DRIVERS_PARAMETERS.items():
        for value in values:
            rows.append(run_case("motor_deuda", f"{name}={value}", "parametro", initial,
                                 lambda n=name, v=value: p.with_values(**{n: v}), exogenous, policy))
    # g_A con la demanda exterior acompaniando al potencial: sin ello la inflacion compensa el efecto.
    for value in DEBT_DRIVERS_PARAMETERS["g_A"]:
        rows.append(run_case("motor_deuda", f"g_A={value} con demanda exterior coherente",
                             "parametro y serie", initial, lambda v=value: p.with_values(g_A=v),
                             with_constants(exogenous, foreign_demand_growth_pct=100.0 * value), policy))
    for name, values in DEBT_DRIVERS_SERIES.items():
        for value in values:
            rows.append(run_case("motor_deuda", f"{name}={value}", "serie exogena", initial, lambda: p,
                                 with_constants(exogenous, **{name: value}), policy))
    return rows


#: Escenarios conjuntos: (parametros, series constantes).
JOINT_SCENARIOS: Mapping[str, tuple[str, Mapping[str, float], Mapping[str, float]]] = MappingProxyType({
    "plausible_favorable": ("plausible", {"g_A": 0.008},
                            {"external_rate_change_pp": -0.5, "foreign_demand_growth_pct": 0.8}),
    "plausible_adverso": ("plausible", {"g_A": 0.004},
                          {"external_rate_change_pp": 1.0, "sfa_pct_gdp": 0.42,
                           "foreign_demand_growth_pct": 0.4}),
    "plausible_adverso_mas_deficit": ("plausible", {"g_A": 0.004},
                                      {"external_rate_change_pp": 1.0, "sfa_pct_gdp": 0.42,
                                       "foreign_demand_growth_pct": 0.4,
                                       "extraordinary_spending_pct_gdp": 1.0}),
    "extremo_favorable": ("extremo", {"g_A": 0.010, "sigma_d": 0.05},
                          {"external_rate_change_pp": -2.0, "sfa_pct_gdp": -1.0,
                           "extraordinary_spending_pct_gdp": -2.0}),
    "extremo_adverso": ("extremo", {"g_A": 0.002, "sigma_d": 0.05},
                        {"external_rate_change_pp": 2.0, "sfa_pct_gdp": 1.0,
                         "extraordinary_spending_pct_gdp": 2.0, "foreign_demand_growth_pct": 0.0}),
})


def joint_scenarios(initial: InitialState, p: ModelParameters, exogenous: ExogenousInputs,
                    policy: PolicyInputs) -> list[SensitivityRow]:
    rows = []
    for case, (group, parameters, series) in JOINT_SCENARIOS.items():
        detail = ", ".join(f"{k}={v}" for k, v in {**parameters, **series}.items())
        rows.append(run_case(group, case, detail, initial, lambda v=parameters: p.with_values(**v),
                             with_constants(exogenous, **series), policy))
    return rows


def coherent_anchors(initial: InitialState, p: ModelParameters, exogenous: ExogenousInputs,
                     policy: PolicyInputs) -> list[SensitivityRow]:
    """Objetivo interior e inflacion exterior se mueven juntos, para comparar con `uno_a_uno`."""
    spec = p.specs["pi_obj"]
    return [run_case("anclas", f"anclas_coherentes:{side}", f"pi_obj={value}, foreign_inflation_pct={value}",
                     initial, lambda v=value: p.with_values(pi_obj=v),
                     with_constants(exogenous, foreign_inflation_pct=value), policy)
            for side, value in (("bajo", spec.low), ("alto", spec.high))]


def corner_combinations(p: ModelParameters, count: int):
    """Esquinas deterministas: cada parametro en su minimo o maximo segun un hash."""
    # theta_ig y rho_emp solo actuan con su politica; meterlos cambiaria las esquinas ya publicadas.
    names = sorted(n for n in p.specs if n not in ("theta_ig", "rho_emp"))
    for index in range(count):
        bits = int.from_bytes(hashlib.sha512(f"esquina-{index}".encode()).digest(), "big")
        yield index, {n: (p.specs[n].high if bits >> k & 1 else p.specs[n].low) for k, n in enumerate(names)}


def corner_sweep(initial: InitialState, p: ModelParameters, exogenous: ExogenousInputs,
                 policy: PolicyInputs, count: int = 1000) -> list[SensitivityRow]:
    return [run_case("esquina", f"esquina_{i}", "todos los parametros en un extremo", initial,
                     lambda v=values: p.with_values(**v), exogenous, policy)
            for i, values in corner_combinations(p, count)]


def summarise_corners(rows: list[SensitivityRow]) -> dict:
    debts = sorted(r.outcomes["debt_gdp_pct"] for r in rows if r.outcomes is not None)

    def quantile(q: float) -> float | None:
        return None if not debts else debts[round(q * (len(debts) - 1))]

    return {"combinaciones": len(rows), "ejecutables": len(debts),
            "clasificacion": dict(sorted(Counter(r.viability for r in rows).items())),
            "deuda_pib_final_ejecutables": {"minimo": quantile(0.0), "mediana": quantile(0.5),
                                            "maximo": quantile(1.0)},
            "nota": "recuento sobre esquinas elegidas por hash; no son frecuencias ni probabilidades. "
                    "Varian pi_obj sin cambiar la inflacion exterior: mezclan anclas distintas"}


def run_all(initial: InitialState, p: ModelParameters, exogenous: ExogenousInputs,
            policy: PolicyInputs) -> list[SensitivityRow]:
    rows = [run_case("base", "base", "valores centrales", initial, lambda: p, exogenous, policy)]
    for case, values in STRUCTURAL_VARIANTS.items():
        rows.append(run_case("estructural", case, ", ".join(f"{k}={v}" for k, v in values.items()),
                             initial, lambda v=values: p.with_values(**v), exogenous, policy))
    return (rows + debt_drivers(initial, p, exogenous, policy)
            + joint_scenarios(initial, p, exogenous, policy)
            + coherent_anchors(initial, p, exogenous, policy)
            + one_at_a_time(initial, p, exogenous, policy))


def to_csv(rows: list[SensitivityRow]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["grupo", "caso", "detalle", *[f"final_{n}" for n in OUTCOMES], "avisos", "viabilidad",
                     "error"])
    for row in rows:
        values = ["" for _ in OUTCOMES] if row.outcomes is None else [
            format(row.outcomes[n], ".8g") for n in OUTCOMES]
        writer.writerow([row.group, row.case, row.detail, *values, row.warnings, row.viability, row.error])
    return buffer.getvalue()


def tornado(rows: list[SensitivityRow], outcome: str, top: int = 10) -> list[tuple[str, float, float]]:
    """(parametro, desviacion con valor bajo, con valor alto) frente a la base."""
    base = next(r for r in rows if r.case == "base").outcomes[outcome]
    effects: dict[str, dict[str, float]] = {}
    for row in rows:
        if row.group == "uno_a_uno" and row.outcomes is not None:
            name, side = row.case.split(":")
            effects.setdefault(name, {})[side] = row.outcomes[outcome] - base
    ranked = sorted(effects.items(), key=lambda kv: -max(abs(v) for v in kv[1].values()))
    return [(n, e.get("bajo", float("nan")), e.get("alto", float("nan"))) for n, e in ranked[:top]]


def debt_decomposition(trajectory: Trajectory) -> dict[str, float]:
    """Suma de las contribuciones anuales a d[final] - d[inicial], en pp del PIB."""
    names = {"intereses": "debt_change_interest_pp", "crecimiento_nominal": "debt_change_nominal_growth_pp",
             "deficit_primario": "debt_change_primary_deficit_pp", "ajuste_stock_flujo": "debt_change_sfa_pp"}
    result = {label: sum(trajectory.series(key)) for label, key in names.items()}
    result["total"] = trajectory.final.values["debt_gdp_pct"] - trajectory.initial_state.debt_ratio_pct
    return result
