"""Estimacion reducida de las ecuaciones de comercio, segun el protocolo fijado.

Son regresiones MCO en diferencias logaritmicas con 24 observaciones (20 sin los
anios excepcionales). NO son estimaciones causales: XMKT incluye las ventas de
Espana, precios y volumenes se determinan a la vez y los datos estan revisados.

Uso (desde la raiz):  python scripts/exterior_estima.py
Escribe parametros/estimacion_exterior_v1.json. Solo biblioteca estandar.
"""

from __future__ import annotations

import json
import math
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from motor.exterior import MEASURES, load_external  # noqa: E402
from motor.inputs import load_parameters  # noqa: E402
from nucleo_contable.init_state import load_panel, normalised_sha256  # noqa: E402

PROTOCOL = ROOT / "parametros" / "protocolo_estimacion_exterior_v1.json"
OUTPUT = ROOT / "parametros" / "estimacion_exterior_v1.json"
#: Parametros anteriores: referencia de la regla (valor y rango previos).
PREVIOUS = ROOT / "parametros" / "motor_parametros_v1.json"
INTENSITIES = ("import_rel_g", "import_rel_i", "import_rel_x")
#: parametro -> (ecuacion, regresor, signo con el que entra en la ecuacion)
TARGETS = {
    "eps_xd": ("exportaciones", "demanda", 1.0),
    "eta_x": ("exportaciones", "precio", -1.0),
    "eps_md": ("importaciones", "demanda", 1.0),
    "eta_m": ("importaciones", "precio", 1.0),
}


def inverse(matrix: Sequence[Sequence[float]]) -> list[list[float]]:
    n = len(matrix)
    work = [list(row) + [float(i == j) for j in range(n)] for i, row in enumerate(matrix)]
    for column in range(n):
        pivot = max(range(column, n), key=lambda r: abs(work[r][column]))
        if abs(work[pivot][column]) < 1e-14:
            raise ValueError("regresores colineales")
        work[column], work[pivot] = work[pivot], work[column]
        factor = work[column][column]
        work[column] = [v / factor for v in work[column]]
        for row in range(n):
            if row != column:
                scale = work[row][column]
                work[row] = [a - scale * b for a, b in zip(work[row], work[column])]
    return [row[n:] for row in work]


def t_quantile(probability: float, dof: int) -> float:
    """Cuantil de la t de Student por integracion de Simpson y biseccion (0,5 < p < 1)."""
    constant = math.exp(math.lgamma((dof + 1) / 2) - math.lgamma(dof / 2)) / math.sqrt(dof * math.pi)

    def cdf(x: float, steps: int = 2000) -> float:
        h = x / steps
        values = [(1 + (k * h) ** 2 / dof) ** (-(dof + 1) / 2) for k in range(steps + 1)]
        total = values[0] + values[-1] + 4 * sum(values[1:-1:2]) + 2 * sum(values[2:-1:2])
        return 0.5 + constant * total * h / 3

    low, high = 0.0, 50.0
    for _ in range(60):
        middle = (low + high) / 2
        low, high = (middle, high) if cdf(middle) < probability else (low, middle)
    return (low + high) / 2


def ols(y: Sequence[float], x: Sequence[Sequence[float]], years: Sequence[int], lags: int = 2) -> dict:
    """MCO con errores Newey-West. Las autocovarianzas solo unen anios de calendario."""
    n, k = len(y), len(x[0])
    xtx = [[sum(row[i] * row[j] for row in x) for j in range(k)] for i in range(k)]
    inv = inverse(xtx)
    xty = [sum(row[i] * value for row, value in zip(x, y)) for i in range(k)]
    beta = [sum(inv[i][j] * xty[j] for j in range(k)) for i in range(k)]
    residuals = [value - sum(b * r for b, r in zip(beta, row)) for row, value in zip(x, y)]
    position = {year: i for i, year in enumerate(years)}
    meat = [[0.0] * k for _ in range(k)]
    for lag in range(lags + 1):
        weight = 1.0 - lag / (lags + 1)
        for t, year in enumerate(years):
            s = position.get(year - lag)
            if s is None:
                continue
            for i in range(k):
                for j in range(k):
                    term = residuals[t] * residuals[s] * x[t][i] * x[s][j]
                    meat[i][j] += weight * term
                    if lag:
                        meat[j][i] += weight * term
    scale = n / (n - k)
    cov = [[scale * sum(inv[i][a] * meat[a][b] * inv[b][j] for a in range(k) for b in range(k))
            for j in range(k)] for i in range(k)]
    mean = sum(y) / n
    centred = sum((v - mean) ** 2 for v in y)
    squared = sum(e * e for e in residuals)
    return {
        "n": n, "k": k, "beta": beta, "se": [math.sqrt(max(cov[i][i], 0.0)) for i in range(k)],
        "r2_centrado": 1.0 - squared / centred,
        "error_tipico_residual_pp": 100.0 * math.sqrt(squared / (n - k)),
        "durbin_watson": sum((residuals[position[y_]] - residuals[position[y_ - 1]]) ** 2
                             for y_ in years if y_ - 1 in position) / squared,
    }


def trade_data(measure: str, intensities: Mapping[str, float]) -> dict[str, dict[int, dict[str, float]]]:
    """Variables en diferencias logaritmicas por ecuacion y anio."""
    external, panel = load_external(ROOT), load_panel(ROOT)

    def obs(name: str, year: int) -> float:
        return panel.observation(name, year).value

    def change(name: str, year: int) -> float:
        return math.log(obs(name, year) / obs(name, year - 1))

    def weighted_demand_change(year: int) -> float:
        before = year - 1
        parts = (
            (1.0, obs("household_consumption_nominal_meur", before), "household_consumption_real_meur_clv20"),
            (intensities["import_rel_g"], obs("gov_consumption_nominal_meur", before),
             "gov_consumption_real_meur_clv20"),
            (intensities["import_rel_i"], obs("gfcf_nominal_meur", before), "gfcf_real_meur_clv20"),
            (1.0, obs("gross_capital_formation_nominal_meur", before) - obs("gfcf_nominal_meur", before),
             "gdp_real_meur_clv20"),
            (intensities["import_rel_x"], obs("exports_nominal_meur", before), "exports_real_meur_clv20"),
        )
        return math.log(sum(w * n * math.exp(change(v, year)) for w, n, v in parts)
                        / sum(w * n for w, n, _ in parts))

    result: dict[str, dict[int, dict[str, float]]] = {"exportaciones": {}, "importaciones": {}}
    for year in range(2002, 2026):  # el retardo del precio exige q[t-2]
        price = external.log_change(MEASURES[measure], year - 1)
        result["exportaciones"][year] = {"y": change("exports_real_meur_clv20", year),
                                         "demanda": external.log_change("xmkt", year), "precio": price}
        result["importaciones"][year] = {"y": change("imports_real_meur_clv20", year),
                                         "demanda": weighted_demand_change(year), "precio": price}
    return result


def regress(data: Mapping[int, Mapping[str, float]], *, constant: bool, drop: Sequence[int] = ()) -> dict:
    years = [y for y in sorted(data) if y not in drop]
    x = [([1.0] if constant else []) + [data[y]["demanda"], data[y]["precio"]] for y in years]
    fit = ols([data[y]["y"] for y in years], x, years)
    critical = t_quantile(0.975, fit["n"] - fit["k"])
    names = (["constante"] if constant else []) + ["demanda", "precio"]
    coefficients = {name: {"coef": b, "error_tipico": se, "ic95": [b - critical * se, b + critical * se]}
                    for name, b, se in zip(names, fit.pop("beta"), fit.pop("se"))}
    return {**fit, "anios": [years[0], years[-1]], "excluidos": sorted(drop), "coeficientes": coefficients}


def variants(data: Mapping[int, Mapping[str, float]], exceptional: Sequence[int]) -> dict:
    return {
        "completa_con_constante": regress(data, constant=True),
        "completa_sin_constante": regress(data, constant=False),
        "sin_excepcionales_con_constante": regress(data, constant=True, drop=exceptional),
        "sin_excepcionales_sin_constante": regress(data, constant=False, drop=exceptional),
    }


def parameter_view(fit: Mapping, regressor: str, sign: float) -> dict:
    """Coeficiente expresado como el parametro del motor (con su convencion de signo)."""
    item = fit["coeficientes"][regressor]
    low, high = sorted(sign * v for v in item["ic95"])
    return {"estimacion": sign * item["coef"], "ic95": [low, high], "n": fit["n"]}


def decide(views: Mapping[str, Mapping], previous: Mapping) -> dict:
    """Aplica la regla de adopcion del protocolo. No mira ningun resultado del motor."""
    full, reduced = views["completa_con_constante"], views["sin_excepcionales_con_constante"]
    conditions = {
        "1_signo_en_las_cuatro": all(v["estimacion"] > 0 for v in views.values()),
        "2_intervalos_excluyen_cero": full["ic95"][0] > 0 and reduced["ic95"][0] > 0,
        "3_estable_entre_muestras": abs(reduced["estimacion"] - full["estimacion"])
        <= (full["ic95"][1] - full["ic95"][0]) / 2,
    }
    adopted = all(conditions.values())
    if adopted:
        value, span, kind = round(full["estimacion"], 2), full["ic95"], "E"
    else:
        value, kind = previous["value"], previous["kind"]
        span = [min(previous["range"][0], max(full["ic95"][0], 0.0)),
                max(previous["range"][1], max(full["ic95"][1], 0.0))]
    return {"condiciones": conditions, "adoptada": adopted, "valor_central": value,
            "rango": [round(span[0], 2), round(span[1], 2)], "etiqueta": kind,
            "valor_anterior": previous["value"], "rango_anterior": previous["range"]}


def estimate() -> dict:
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    previous = json.loads(PREVIOUS.read_text(encoding="utf-8"))["parameters"]
    parameters = load_parameters(PREVIOUS)
    intensities = {n: parameters[n] for n in INTENSITIES}
    exceptional = protocol["anios_excepcionales"]

    results = {}
    for measure in (protocol["medida_principal"], protocol["medida_alternativa"]):
        data = trade_data(measure, intensities)
        results[measure] = {equation: variants(series, exceptional) for equation, series in data.items()}

    views, decisions = {}, {}
    for measure, equations in results.items():
        views[measure] = {
            name: {label: parameter_view(fit, regressor, sign) for label, fit in equations[equation].items()}
            for name, (equation, regressor, sign) in TARGETS.items()}
    for name in TARGETS:
        decisions[name] = decide(views[protocol["medida_principal"]][name], previous[name])

    principal = trade_data(protocol["medida_principal"], intensities)
    leave_one_out = {}
    for name, (equation, regressor, sign) in TARGETS.items():
        values = {year: sign * regress(principal[equation], constant=True, drop=[year])
                  ["coeficientes"][regressor]["coef"] for year in principal[equation]}
        low, high = min(values, key=values.get), max(values, key=values.get)
        leave_one_out[name] = {"minimo": [values[low], low], "maximo": [values[high], high]}

    sensitivity = []
    for name in INTENSITIES:
        for value in previous[name]["range"]:
            data = trade_data(protocol["medida_principal"], {**intensities, name: value})["importaciones"]
            fit = regress(data, constant=True)
            sensitivity.append({"intensidad": name, "valor": value,
                                "eps_md": fit["coeficientes"]["demanda"]["coef"],
                                "eta_m": fit["coeficientes"]["precio"]["coef"],
                                "error_tipico_residual_pp": fit["error_tipico_residual_pp"]})

    return {
        "id": "estimacion_exterior_v1",
        "aviso": "Estimaciones reducidas MCO, no causales. No son parametros estructurales.",
        "protocolo_sha256_lf": normalised_sha256(PROTOCOL),
        "datos_exteriores_sha256_lf": load_external(ROOT).sha256_lf,
        "regresiones": results,
        "parametros_por_variante": views,
        "decisiones": decisions,
        "dejar_un_anio_fuera_NRD0": leave_one_out,
        "sensibilidad_a_intensidades_importadoras": sensitivity,
    }


def serialise(result: Mapping) -> str:
    def rounded(value):
        if isinstance(value, float):
            return float(format(value, ".10g"))
        if isinstance(value, dict):
            return {k: rounded(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [rounded(v) for v in value]
        return value

    return json.dumps(rounded(result), indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    result = estimate()
    OUTPUT.write_text(serialise(result), encoding="utf-8", newline="\n")
    for measure, parameters in result["parametros_por_variante"].items():
        print(f"\n== {measure}")
        for name, items in parameters.items():
            for label, v in items.items():
                print(f"{name:7} {label:34} {v['estimacion']:7.3f}  [{v['ic95'][0]:6.2f}, {v['ic95'][1]:6.2f}] n={v['n']}")
        for equation, fits in result["regresiones"][measure].items():
            for label, f in fits.items():
                constant = f["coeficientes"].get("constante")
                extra = "" if constant is None else (
                    f" const={100 * constant['coef']:.2f}pp [{100 * constant['ic95'][0]:.2f},{100 * constant['ic95'][1]:.2f}]")
                print(f"  {equation:14} {label:34} R2={f['r2_centrado']:.2f} s={f['error_tipico_residual_pp']:.2f} "
                      f"DW={f['durbin_watson']:.2f}{extra}")
    print("\nDECISIONES")
    for name, d in result["decisiones"].items():
        print(name, d["adoptada"], d["valor_central"], d["rango"], d["condiciones"])
    print("\nLOO", result["dejar_un_anio_fuera_NRD0"])
    for row in result["sensibilidad_a_intensidades_importadoras"]:
        print(row)


if __name__ == "__main__":
    main()
