"""Ejecuta escenarios experimentales, comparaciones de supuestos y el backtest.

Uso (desde la raiz):
  python -m motor                                   # escenario tecnico; no escribe ficheros
  python -m motor --salida resultados/tecnico_constante_v1 --sensibilidad --esquinas 1000
  python -m motor --comparar escenarios/*.json [--salida resultados/comparacion_supuestos_v1]
  python -m motor --backtest [--salida resultados/backtest_v1]
"""

from __future__ import annotations

import argparse
import csv
import io
import json
from pathlib import Path

from nucleo_contable.schema import AccountingError

from .backtest import (
    import_equation_check,
    metrics,
    metrics_csv,
    points_csv,
    run_backtest,
    run_exterior_backtest,
)
from .engine import simulate
from .exterior import MEASURES, PRINCIPAL, load_external
from .inputs import DEFAULT_PARAMETERS, ROOT, PolicyInputs, load_exogenous, load_parameters
from .outputs import DISCLAIMER, anchors, write_trajectory
from .sensitivity import corner_sweep, debt_decomposition, run_all, summarise_corners, to_csv, tornado
from .state import load_initial_state

DEFAULT_SCENARIO = ROOT / "escenarios" / "tecnico_constante_v1.json"
NO_CAPITAL = {"alpha_g": 0.0, "alpha_p": 0.0}

_COLUMNS = (
    ("PIB real", "gdp_real_meur_2025", ",.0f"), ("crec%", "gdp_real_growth_pct", ".2f"),
    ("brecha%", "output_gap_pct", ".2f"), ("paro%", "unemployment_pct", ".2f"),
    ("IPC%", "inflation_cpi_pct", ".2f"), ("X/PIB", "exports_gdp_pct", ".1f"),
    ("M/PIB", "imports_gdp_pct", ".1f"), ("saldo/PIB", "balance_gdp_pct", ".2f"),
    ("deuda/PIB", "debt_gdp_pct", ".1f"),
)
_COMPARED = (("PIB 2046", "gdp_real_meur_2025", ",.0f"), ("paro%", "unemployment_pct", ".2f"),
             ("IPC%", "inflation_cpi_pct", ".2f"), ("X/PIB", "exports_gdp_pct", ".1f"),
             ("M/PIB", "imports_gdp_pct", ".1f"), ("saldo/PIB", "balance_gdp_pct", ".2f"),
             ("deuda/PIB", "debt_gdp_pct", ".1f"))


def _write(folder: Path, name: str, content: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(content, encoding="utf-8", newline="\n")


def compare(paths: list[Path], parameters, output: Path | None) -> None:
    """Compara supuestos exogenos, con y sin canal de capital, sin tocar el motor."""
    initial = load_initial_state()
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["escenario", "etiqueta", "canal_capital", *[key for _, key, _ in _COMPARED], "avisos",
                     "error", "estado"])
    print(f"{DISCLAIMER}\n\nValores en el ultimo anio. Comparacion de SUPUESTOS, no de politicas.\n")
    print(f"{'escenario':<28}{'capital':>8}" + "".join(f"{t:>11}" for t, _, _ in _COMPARED) + "  avisos")
    for path in paths:
        exogenous = load_exogenous(path)
        for channel, p in (("con", parameters), ("sin", parameters.with_values(**NO_CAPITAL))):
            try:
                trajectory = simulate(initial, p, exogenous, PolicyInputs())
            except AccountingError as error:
                print(f"{exogenous.scenario_id:<28}{channel:>8}  NO EJECUTABLE: {error}")
                writer.writerow([exogenous.scenario_id, exogenous.label, channel, *[""] * len(_COMPARED), "",
                                 str(error), "no_ejecutable"])
                continue
            values = trajectory.final.values
            print(f"{exogenous.scenario_id:<28}{channel:>8}"
                  + "".join(f"{values[k]:>11{f}}" for _, k, f in _COMPARED)
                  + f"{len(trajectory.warnings):>8}")
            writer.writerow([exogenous.scenario_id, exogenous.label, channel,
                             *[format(values[k], ".8g") for _, k, _ in _COMPARED], len(trajectory.warnings),
                             "", trajectory.status])
    if output:
        _write(output, "comparison.csv", buffer.getvalue())
        print(f"\nEscrito en {output}")


def backtest(parameters, output: Path | None) -> None:
    runs = run_backtest(parameters)
    table = metrics(runs)
    print("BACKTEST CONDICIONAL (activos, horas, exportaciones, gasto publico real, tipo y SFA observados).")
    print("No mide capacidad de prediccion. Sesgo = modelo - observado. Ratio < 1: menor RMSE que la ingenua.\n")
    for run in runs:
        print(f"{run.window} [{run.role}] {run.variant}: g_A={run.parameters.get('g_A', parameters['g_A']):.4f} "
              f"u_n={run.parameters.get('u_n', parameters['u_n']):.2f} avisos={run.warnings} {run.error}")
        if run.error:
            continue
        print(f"  {'variable':<30}{'MAE':>8}{'RMSE':>8}{'sesgo':>8}{'ingenua':>9}{'ratio':>7}{'peor':>6}")
        for m in table:
            if (m.window, m.variant) == (run.window, run.variant):
                ratio = "-" if m.rmse_ratio is None else f"{m.rmse_ratio:.2f}"
                print(f"  {m.variable:<30}{m.mae:>8.2f}{m.rmse:>8.2f}{m.bias:>8.2f}{m.naive_rmse:>9.2f}"
                      f"{ratio:>7}{m.worst_year:>6}")
    imports_rows = import_equation_check(parameters)
    print("\nEcuacion de importaciones aislada (componentes observados, sin precios):")
    for window, year, observed, modelled in imports_rows:
        print(f"  {window} {year}: observado {observed:>6.2f}  modelo {modelled:>6.2f}")
    external_runs = run_exterior_backtest(parameters)
    external_table = metrics(external_runs)
    print("\nBACKTEST CON XMKT Y COMPETITIVIDAD OBSERVADOS. Dentro de la muestra de estimacion: NO valida.")
    print(f"  {'ventana':<11}{'variante':<38}{'variable':<28}{'MAE':>7}{'sesgo':>8}")
    for m in external_table:
        print(f"  {m.window:<11}{m.variant:<38}{m.variable:<28}{m.mae:>7.2f}{m.bias:>8.2f}")
    for run in external_runs:
        if run.error:
            print(f"  {run.window} {run.variant}: {run.error}")
    if output:
        _write(output, "backtest_exterior_points.csv", points_csv(external_runs))
        _write(output, "backtest_exterior_metrics.csv", metrics_csv(external_table))
        _write(output, "backtest_points.csv", points_csv(runs))
        _write(output, "backtest_metrics.csv", metrics_csv(table))
        _write(output, "backtest_imports_equation.csv", "ventana,anio,observado,modelo\n" + "".join(
            f"{w},{y},{o:.8g},{m:.8g}\n" for w, y, o, m in imports_rows))
        _write(output, "manifest.json", json.dumps(
            {"tipo": "backtest condicional", "parametros": parameters.set_id,
             "datos_exteriores_sha256_lf": load_external(ROOT).sha256_lf,
             "ejecuciones_exteriores": [
                 {"ventana": r.window, "variante": r.variant, "parametros_sustituidos": dict(r.parameters),
                  "avisos": r.warnings, "error": r.error} for r in external_runs],
             "ejecuciones": [{"ventana": r.window, "papel": r.role, "variante": r.variant,
                              "parametros_sustituidos": dict(r.parameters), "avisos": r.warnings,
                              "error": r.error} for r in runs]}, indent=2, ensure_ascii=False) + "\n")
        print(f"\nEscrito en {output}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m motor", description=__doc__)
    parser.add_argument("--escenario", type=Path, default=DEFAULT_SCENARIO)
    parser.add_argument("--parametros", type=Path, default=DEFAULT_PARAMETERS)
    parser.add_argument("--salida", type=Path, help="carpeta donde escribir los resultados")
    parser.add_argument("--sensibilidad", action="store_true")
    parser.add_argument("--esquinas", type=int, default=0, help="numero de combinaciones extremas")
    parser.add_argument("--sin-capital", action="store_true", help="apaga alpha_g y alpha_p")
    parser.add_argument("--comparar", type=Path, nargs="+", metavar="ESCENARIO")
    parser.add_argument("--backtest", action="store_true")
    parser.add_argument("--competitividad", choices=tuple(MEASURES), default=PRINCIPAL,
                        help="medida del anio inicial; NRC0 es la sensibilidad alternativa")
    args = parser.parse_args(argv)

    parameters = load_parameters(args.parametros)
    if args.sin_capital:
        parameters = parameters.with_values(**NO_CAPITAL)
    if args.comparar:
        compare(args.comparar, parameters, args.salida)
        return 0
    if args.backtest:
        backtest(parameters, args.salida)
        return 0

    initial = load_initial_state(competitiveness=args.competitividad)
    exogenous = load_exogenous(args.escenario)
    policy = PolicyInputs()
    trajectory = simulate(initial, parameters, exogenous, policy)

    print(f"Escenario {trajectory.scenario_id} [{trajectory.status}]\n{exogenous.label}\n{DISCLAIMER}")
    anchor = anchors(trajectory)
    print(f"Parametros: {parameters.set_id}\nAnclas: objetivo interior {anchor['domestic_target_pct']:g} %, "
          f"inflacion exterior {anchor['foreign_inflation_pct']:g} %. {anchor['note']}")
    if not anchor["coherent"] and anchor["output_gap_pct"] is not None:
        print(f"  Aproximacion del bloque precios-paro (no es el valor de 2046): brecha "
              f"{anchor['output_gap_pct']:+.2f} %, u - u_n {anchor['unemployment_gap_pp']:+.2f} pp, "
              f"deriva del salario real {anchor['real_wage_drift_pp']:+.3f} pp al anio")
    print()
    print(f"{'periodo':<8}" + "".join(f"{title:>11}" for title, _, _ in _COLUMNS))
    for record in trajectory.records:
        print(f"{record.period:<8}" + "".join(f"{record.values[key]:>11{fmt}}" for _, key, fmt in _COLUMNS))
    print("\nVariacion de deuda/PIB desde 2025 (pp): " + ", ".join(
        f"{k} {v:+.1f}" for k, v in debt_decomposition(trajectory).items()))
    print(f"Avisos: {len(trajectory.warnings)}")
    for warning in trajectory.warnings:
        print(f"  {warning.period} [{warning.code}] {warning.message}")

    rows = corners = None
    if args.sensibilidad:
        rows = run_all(initial, parameters, exogenous, policy)
        print(f"\n{'grupo':<13}{'caso':<40}{'deuda/PIB':>10}{'paro%':>7}{'PIB 2046':>12}  viabilidad")
        for row in rows:
            if row.group == "uno_a_uno":
                continue
            o = row.outcomes
            figures = "" if o is None else (f"{o['debt_gdp_pct']:>10.1f}{o['unemployment_pct']:>7.2f}"
                                            f"{o['gdp_real_meur_2025']:>12,.0f}")
            print(f"{row.group:<13}{row.case:<40}{figures:>29}  {row.viability}")
        for outcome in ("debt_gdp_pct", "unemployment_pct", "gdp_real_meur_2025"):
            print(f"\nParametros que mas mueven {outcome} (desviacion con valor bajo / alto)")
            for name, low, high in tornado(rows, outcome, top=8):
                print(f"  {name:<30}{low:>12.2f}{high:>12.2f}")
        failed = [r for r in rows if r.outcomes is None]
        print(f"\nCasos: {len(rows)}; no ejecutables: {len(failed)}")
        for row in failed:
            print(f"  {row.case}: {row.viability}")
    if args.esquinas:
        corners = corner_sweep(initial, parameters, exogenous, policy, args.esquinas)
        print("\nExtremos:", json.dumps(summarise_corners(corners), indent=2, ensure_ascii=False))

    if args.salida:
        write_trajectory(args.salida, trajectory, exogenous, policy)
        if rows is not None:
            _write(args.salida, "sensitivity.csv", to_csv(rows))
        if corners is not None:
            _write(args.salida, "extremes_summary.json",
                   json.dumps(summarise_corners(corners), indent=2, ensure_ascii=False) + "\n")
        print(f"\nEscrito en {args.salida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
