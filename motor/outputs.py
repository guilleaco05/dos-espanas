"""Exportacion de una trayectoria: manifiesto, resultados y controles.

La salida es reproducible byte a byte: no incluye fecha de ejecucion.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path
from types import MappingProxyType

from nucleo_contable import SPEC_VERSION
from nucleo_contable.init_state import REFERENCE_LOCK, normalised_sha256

from .cohorts import cohort_csv, cohort_rows
from .cohorts import data_fingerprint as cohort_fingerprint
from .widowhood import data_fingerprint as correction_fingerprint
from .contributions import contribution_csv, contribution_table
from .contributions import data_fingerprint as contribution_fingerprint
from .demography import build_labour_path, data_fingerprint, labour_csv, labour_table
from .engine import Trajectory
from .exterior import DATASET
from .inputs import ROOT, ExogenousInputs, PolicyInputs
from .pensions import data_fingerprint as pension_fingerprint
from .pensions import pension_csv, pension_table
from .prices import long_run_anchors

DISCLAIMER = (
    "Salida SIMULADA y EXPERIMENTAL. No es una prevision ni una proyeccion validada de Espana. "
    "La mayoria de parametros de comportamiento son hipotesis; el backtest es condicional y no "
    "valida el modelo. Sin vivienda, politicas de pensiones ni reaccion fiscal: "
    "la sostenibilidad fiscal a largo plazo no es interpretable.")

_MEUR, _MEUR25 = "millones EUR", "millones EUR de 2025"
UNITS: Mapping[str, str] = MappingProxyType({
    "gdp_real_meur_2025": _MEUR25, "gdp_real_growth_pct": "%", "potential_gdp_meur_2025": _MEUR25,
    "potential_growth_pct": "%", "output_gap_pct": "% del potencial", "gdp_nominal_meur": _MEUR,
    "gdp_nominal_growth_pct": "%", "net_exports_gdp_pct": "% PIB nominal",
    "relative_price_domestic_foreign": "indice 2025=1 (sube = menor competitividad)",
    "domestic_demand_net_of_imports_meur_2025": _MEUR25, "exports_net_of_import_content_meur_2025": _MEUR25,
    "business_surplus_meur": _MEUR, "vat_policy_burden_gdp_pct": "% PIB", "vat_on_consumers_gdp_pct": "% PIB",
    "vat_on_household_owners_gdp_pct": "% PIB", "vat_on_firms_retained_gdp_pct": "% PIB",
    "vat_on_corporate_tax_offset_gdp_pct": "% PIB", "sfa_meur": _MEUR, "social_contributions_gdp_pct": "% PIB",
    "debt_change_pp": "pp de PIB", "debt_change_interest_pp": "pp de PIB",
    "debt_change_nominal_growth_pp": "pp de PIB", "debt_change_primary_deficit_pp": "pp de PIB",
    "debt_change_sfa_pp": "pp de PIB", "debt_stabilising_primary_balance_gdp_pct": "% PIB",
    "gdp_per_capita_eur_2025": "EUR de 2025", "consumption_real_meur_2025": _MEUR25,
    "government_consumption_real_meur_2025": _MEUR25, "private_investment_real_meur_2025": _MEUR25,
    "government_investment_real_meur_2025": _MEUR25, "inventories_real_meur_2025": _MEUR25,
    "exports_real_meur_2025": _MEUR25, "imports_real_meur_2025": _MEUR25,
    "exports_long_run_real_meur_2025": _MEUR25, "imports_long_run_real_meur_2025": _MEUR25,
    "exports_deviation_from_long_run_pct": "% sobre la senda de largo plazo",
    "imports_deviation_from_long_run_pct": "% sobre la senda de largo plazo",
    "imports_gdp_pct": "% PIB nominal", "exports_gdp_pct": "% PIB nominal",
    "private_capital_meur_2025": _MEUR25, "public_capital_meur_2025": _MEUR25,
    "private_capital_vs_reference": "razon", "public_capital_vs_reference": "razon",
    "labour_force_ths": "miles de personas", "employment_ths": "miles de personas",
    "unemployment_pct": "% de activos", "productivity_per_hour_eur_2025": "EUR de 2025 por hora (indice interno)",
    "productivity_growth_pct": "%", "wage_nominal_eur": "EUR por asalariado", "wage_growth_pct": "%",
    "wage_real_eur_2025": "EUR de 2025 por asalariado", "compensation_meur": _MEUR,
    "disposable_income_meur": _MEUR, "disposable_income_real_meur_2025": _MEUR25,
    "operational_saving_indicator_pct": "% (indicador operativo provisional, no comparable)",
    "inflation_cpi_pct": "%", "inflation_domestic_pct": "%", "inflation_gdp_deflator_pct": "%",
    "price_level_consumption": "indice 2025=1", "gdp_deflator": "indice 2025=1", "long_rate_pct": "%",
    "implicit_rate_pct": "%", "revenue_meur": _MEUR, "expenditure_meur": _MEUR, "interest_meur": _MEUR,
    "balance_meur": _MEUR + " (negativo = deficit)", "primary_balance_meur": _MEUR, "debt_meur": _MEUR,
    "revenue_gdp_pct": "% PIB", "expenditure_gdp_pct": "% PIB", "interest_gdp_pct": "% PIB",
    "balance_gdp_pct": "% PIB", "primary_balance_gdp_pct": "% PIB", "debt_gdp_pct": "% PIB",
})


def results_csv(trajectory: Trajectory) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["escenario", "politica", "periodo", "variable", "valor", "unidad", "tipo", "estado"])
    for record in trajectory.records:
        for name, value in record.values.items():
            writer.writerow([trajectory.scenario_id, trajectory.policy_label, record.period, name,
                             "" if value is None else format(value, ".10g"), UNITS[name], "simulado",
                             trajectory.status])
    return buffer.getvalue()


def anchors(trajectory: Trajectory) -> dict:
    """Objetivo interior frente a la inflacion exterior del ULTIMO periodo del escenario."""
    return asdict(long_run_anchors(trajectory.parameters, trajectory.final.exogenous.foreign_inflation_pct))


def manifest(trajectory: Trajectory, exogenous: ExogenousInputs, policy: PolicyInputs) -> dict:
    from . import __version__

    sources = sorted([*(ROOT / "motor").glob("*.py"), *(ROOT / "nucleo_contable").glob("*.py")])
    definition = {
        "escenario": exogenous.scenario_id,
        "modo": exogenous.mode.value,
        "etiqueta_escenario": exogenous.label,
        "descripcion": exogenous.description,
        "version_motor": __version__,
        "version_especificacion": SPEC_VERSION,
        "codigo_sha256_lf": {p.relative_to(ROOT).as_posix(): normalised_sha256(p) for p in sources},
        "datos_sha256_lf": {
            **json.loads(REFERENCE_LOCK.read_text(encoding="utf-8"))["files_sha256_lf"],
            (DATASET / "annual.csv").as_posix(): normalised_sha256(ROOT / DATASET / "annual.csv")},
        "exterior": {"competitividad_del_anio_inicial": trajectory.calibration.competitiveness_measure,
                     "q_anterior_al_inicial": trajectory.calibration.reference_lagged_relative_price,
                     "hacia_delante": "competitividad endogena Pd/Pf; precios exteriores por supuesto"},
        "parametros": {"id": trajectory.parameters.set_id, "valores": trajectory.parameters.as_dict(),
                       "fuera_de_rango": trajectory.parameters.outside_range()},
        "exogenos": {name: {"tipo": s.series_type.value, "regla": s.rule, "cantidad": s.amount,
                            "valores": list(s.values), "justificacion": s.basis,
                            "fuente": None if s.source is None else dict(s.source)}
                     for name, s in exogenous.series.items()},
        "anclas_inflacion": anchors(trajectory),
        "shocks": {k: asdict(v) for k, v in exogenous.shocks.items()},
        "politica": {"etiqueta": policy.label, "cambios": [asdict(c) for c in policy.changes]},
        "periodos": list(trajectory.periods),
        "seed": None,
    }
    if exogenous.labour is not None:
        definition["bloque_laboral"] = {"supuestos": asdict(exogenous.labour),
                                        "datos_sha256_lf": data_fingerprint(ROOT)}
    if exogenous.pensions is not None:
        definition["bloque_pensiones"] = {
            "supuestos": asdict(exogenous.pensions.assumptions),
            "efecto_composicion_inicial_pct": exogenous.pensions.composition_start_pct,
            "datos_sha256_lf": pension_fingerprint(ROOT)}
    if exogenous.pensions is not None and exogenous.pensions.cohorts is not None:
        plan = exogenous.pensions.cohorts
        definition["bloque_cohortes"] = {
            "resto_inicial_pct": plan.residual_start_pct,
            "factores_de_bajas_por_clase": list(plan.exit_factors),
            "datos_sha256_lf": cohort_fingerprint(ROOT)}
        if plan.widow_entries is not None or plan.assumptions.residual_basis == "diciembre":
            definition["bloque_cohortes"]["correccion_0_8_3"] = {
                "proporcion_altas_viudedad_por_sexo": dict(plan.widow_ratios),
                "datos_sha256_lf": correction_fingerprint(ROOT)}
    if exogenous.contributions is not None:
        first = exogenous.contributions.years[0]
        definition["bloque_ingresos_legislados"] = {
            "hipotesis": asdict(exogenous.contributions.assumptions),
            "base_mei_2025_meur": first.mei_base_2025_meur,
            "normas": {k: v.get("fuente") for k, v in first.data.legal.items() if isinstance(v, dict)},
            "datos_sha256_lf": contribution_fingerprint(ROOT)}
    digest = hashlib.sha256(json.dumps(definition, sort_keys=True).encode("utf-8")).hexdigest()
    return {"definicion_sha256": digest, "estado": trajectory.status, "aviso": DISCLAIMER, **definition}


def write_trajectory(folder: Path, trajectory: Trajectory, exogenous: ExogenousInputs,
                     policy: PolicyInputs) -> None:
    folder.mkdir(parents=True, exist_ok=True)

    def dump(name: str, content: str) -> None:
        (folder / name).write_text(content, encoding="utf-8", newline="\n")

    dump("manifest.json", json.dumps(manifest(trajectory, exogenous, policy), indent=2, ensure_ascii=False) + "\n")
    dump("results.csv", results_csv(trajectory))
    if exogenous.labour is not None:
        dump("laboral.csv", labour_csv(labour_table(trajectory, build_labour_path(exogenous.labour))))
    if exogenous.pensions is not None:
        dump("pensiones.csv", pension_csv(pension_table(trajectory, exogenous.pensions)))
    if exogenous.pensions is not None and exogenous.pensions.cohorts is not None:
        dump("cohortes.csv", cohort_csv(cohort_rows(trajectory)))
    if exogenous.contributions is not None:
        dump("ingresos_legislados.csv",
             contribution_csv(contribution_table(trajectory, exogenous.contributions)))
    dump("checks.json", json.dumps({
        "identidades": "todas superadas en cada periodo (un fallo detiene la simulacion)",
        "avisos": [asdict(w) for w in trajectory.warnings],
    }, indent=2, ensure_ascii=False) + "\n")
