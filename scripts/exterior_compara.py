"""Compara la trayectoria anterior con la integracion exterior, separando causas.

"anterior" se lee de los resultados guardados del motor 0.3.0. El resto se
ejecuta con el motor actual sobre el mismo escenario tecnico. Son sensibilidades
de supuestos y parametros: no hay politicas ni probabilidades.

Uso (desde la raiz):  python scripts/exterior_compara.py
"""

from __future__ import annotations

import csv
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from motor import load_exogenous, load_initial_state, load_parameters, simulate  # noqa: E402
from motor.backtest import PREVIOUS_TRADE, coefficient_set  # noqa: E402
from motor.exterior import ALTERNATIVE, PRINCIPAL  # noqa: E402
from motor.inputs import PolicyInputs  # noqa: E402
from nucleo_contable.schema import AccountingError  # noqa: E402

PREVIOUS_RESULTS = ROOT / "resultados" / "tecnico_constante_v1" / "results.csv"
OUTPUT = ROOT / "resultados" / "motor_0.6.0" / "integracion_exterior" / "comparacion_v1_v2.csv"
YEARS = ("2026", "2027", "2035", "2046")
VARIABLES = ("gdp_real_meur_2025", "gdp_real_growth_pct", "exports_real_meur_2025",
             "imports_real_meur_2025", "exports_gdp_pct", "imports_gdp_pct", "net_exports_gdp_pct",
             "unemployment_pct", "inflation_cpi_pct", "balance_gdp_pct", "debt_gdp_pct")


def cases() -> dict[str, tuple]:
    """nombre -> (parametros, medida del anio inicial, elimina el cambio previo de q)."""
    new = load_parameters(ROOT / "parametros" / "motor_parametros_v2.json")
    old = load_parameters(ROOT / "parametros" / "motor_parametros_v1.json")
    return {
        "sin_correccion_de_retardo_v1": (old, PRINCIPAL, True),
        "correccion_de_retardo_v1": (old, PRINCIPAL, False),
        "principal_v2": (new, PRINCIPAL, False),
        "v2_solo_eps_xd_anterior": (new.with_values(eps_xd=PREVIOUS_TRADE["eps_xd"]), PRINCIPAL, False),
        "v2_solo_eps_md_anterior": (new.with_values(eps_md=PREVIOUS_TRADE["eps_md"]), PRINCIPAL, False),
        "v2_solo_eta_x_anterior": (new.with_values(eta_x=PREVIOUS_TRADE["eta_x"]), PRINCIPAL, False),
        "coef_sin_constante": (new.with_values(**coefficient_set(PRINCIPAL, "completa_sin_constante")),
                               PRINCIPAL, False),
        "coef_sin_excepcionales": (
            new.with_values(**coefficient_set(PRINCIPAL, "sin_excepcionales_con_constante")), PRINCIPAL, False),
        "alternativa_NRC0_mismos_parametros": (new, ALTERNATIVE, False),
        "alternativa_NRC0_coeficientes": (
            new.with_values(**coefficient_set(ALTERNATIVE, "completa_con_constante")), ALTERNATIVE, False),
    }


def build() -> str:
    from dataclasses import replace

    exogenous = load_exogenous(ROOT / "escenarios" / "tecnico_constante_v1.json")
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["caso", "anio", *VARIABLES, "avisos_totales", "error"])
    with PREVIOUS_RESULTS.open(encoding="utf-8", newline="") as handle:
        stored = {(r["periodo"], r["variable"]): float(r["valor"])
                  for r in csv.DictReader(handle) if r["valor"]}
    for year in YEARS:
        writer.writerow(["anterior_motor_0.3.0", year,
                         *[format(stored[year, v], ".8g") for v in VARIABLES], "", ""])
    for name, (parameters, measure, flat) in cases().items():
        initial = load_initial_state(competitiveness=measure)
        if flat:
            initial = replace(initial, previous_relative_price=1.0)
        try:
            trajectory = simulate(initial, parameters, exogenous, PolicyInputs())
        except AccountingError as error:
            writer.writerow([name, "", *[""] * len(VARIABLES), "", f"{type(error).__name__}: {error}"])
            continue
        for year in YEARS:
            values = trajectory.record(year).values
            writer.writerow([name, year, *[format(values[v], ".8g") for v in VARIABLES],
                             len(trajectory.warnings), ""])
    return buffer.getvalue()


if __name__ == "__main__":
    content = build()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(content, encoding="utf-8", newline="\n")
    print(content)
