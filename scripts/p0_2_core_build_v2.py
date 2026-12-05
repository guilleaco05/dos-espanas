"""P0.2 - Panel nucleo v2.

Sustituye a efectos de uso a scripts/p0_2_core_normaliza.py (que se conserva sin
cambios, igual que sus salidas en data/processed/core/). Motivos:
  - la v1 falla desde que se ampliaron las descargas (series de IRPF y
    Sociedades vacias) y sus CSV quedaron desactualizados;
  - la v1 etiqueta P3 de gov_10a_main como consumo intermedio; es consumo final;
  - la v1 no conserva las marcas de calidad por observacion.

Solo lee data/raw/. Solo escribe en data/processed/core_v2/. Un valor ausente
queda ausente: nunca se sustituye por cero.

Uso:  python scripts/p0_2_core_build_v2.py
Solo biblioteca estandar.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any, NamedTuple

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "core_v2"
YEARS = range(1995, 2026)
MANIFESTS = [RAW / g / "manifest.json" for g in ("pilot", "core", "core_ext")]

Series = dict[int, float]


class Spec(NamedTuple):
    variable_id: str
    definition: str
    unit: str
    dataset: str  # clave de DATASETS
    selectors: dict[str, str]


DATASETS: dict[str, str] = {
    "gdp_cp": "core/eurostat/eurostat_nama_10_gdp_ES_CP_MEUR.json",
    "gdp_clv": "core/eurostat/eurostat_nama_10_gdp_ES_CLV20_MEUR.json",
    "gdp_pd": "core/eurostat/eurostat_nama_10_gdp_ES_PD20_EUR.json",
    "gdp_ext": "core_ext/eurostat/eurostat_nama_10_gdp_ES_P3S13_P5G.json",
    "lp": "core/eurostat/eurostat_nama_10_lp_ulc_ES.json",
    "emp": "core/eurostat/eurostat_lfsa_egan_ES.json",
    "une": "core/eurostat/eurostat_une_rt_a_ES.json",
    "hicp": "core/eurostat/eurostat_prc_hicp_aind_ES.json",
    "gov": "core/eurostat/eurostat_gov_10a_main_ES_S13_MIO_EUR.json",
    "tax": "core_ext/eurostat/eurostat_gov_10a_taxag_ES_S13_MIO_EUR.json",
    "cofog": "core_ext/eurostat/eurostat_gov_10a_exp_ES_S13_TE_MIO_EUR.json",
    "hh": "core/eurostat/eurostat_nasa_10_nf_tr_ES_S14.json",
    "gind": "core/eurostat/eurostat_demo_gind_ES.json",
    "pjan": "core/eurostat/eurostat_demo_pjan_ES.json",
    "hhs": "core/eurostat/eurostat_lfst_hhnhtych_ES.json",
    "hpi": "core/eurostat/eurostat_prc_hpi_a_ES.json",
    "permits": "core/eurostat/eurostat_sts_cobp_a_ES.json",
    "rate": "core/eurostat/eurostat_irt_lt_mcby_a_ES.json",
}
BDE_DEBT = "pilot/bde/bde_DANPDE2010_P00000_PS_APU_deuda_pde_anual.json"
INE_RENT = "core/ine/ine_IPVA4962_indice_alquiler.json"

MEUR, CLV = "millones EUR", "millones EUR (volumen encadenado, ref. 2020)"


def S(vid: str, definition: str, unit_label: str, dataset: str, /, **selectors: str) -> Spec:
    return Spec(vid, definition, unit_label, dataset, selectors)


SPECS: list[Spec] = [
    S("gdp_nominal_meur", "PIB a precios corrientes", MEUR, "gdp_cp", na_item="B1GQ"),
    S("gdp_real_meur_clv20", "PIB en volumen", CLV, "gdp_clv", na_item="B1GQ"),
    S("gdp_deflator_index_2020", "Deflactor del PIB", "indice 2020=100", "gdp_pd", na_item="B1GQ"),
    S("household_consumption_nominal_meur", "Consumo final hogares e ISFLSH", MEUR, "gdp_cp", na_item="P31_S14_S15"),
    S("household_consumption_real_meur_clv20", "Consumo final hogares e ISFLSH, volumen", CLV, "gdp_clv", na_item="P31_S14_S15"),
    S("final_consumption_nominal_meur", "Consumo final total", MEUR, "gdp_cp", na_item="P3"),
    S("gov_consumption_nominal_meur", "Consumo final de las AAPP", MEUR, "gdp_ext", unit="CP_MEUR", na_item="P3_S13"),
    S("gov_consumption_real_meur_clv20", "Consumo final de las AAPP, volumen", CLV, "gdp_ext", unit="CLV20_MEUR", na_item="P3_S13"),
    S("gfcf_nominal_meur", "Formacion bruta de capital fijo", MEUR, "gdp_cp", na_item="P51G"),
    S("gfcf_real_meur_clv20", "Formacion bruta de capital fijo, volumen", CLV, "gdp_clv", na_item="P51G"),
    S("gross_capital_formation_nominal_meur", "Formacion bruta de capital", MEUR, "gdp_ext", unit="CP_MEUR", na_item="P5G"),
    S("exports_nominal_meur", "Exportaciones", MEUR, "gdp_cp", na_item="P6"),
    S("imports_nominal_meur", "Importaciones", MEUR, "gdp_cp", na_item="P7"),
    S("exports_real_meur_clv20", "Exportaciones, volumen", CLV, "gdp_clv", na_item="P6"),
    S("imports_real_meur_clv20", "Importaciones, volumen", CLV, "gdp_clv", na_item="P7"),
    S("compensation_employees_meur", "Remuneracion de asalariados", MEUR, "gdp_cp", na_item="D1"),
    S("employment_ths", "Ocupados LFS 15-74", "miles de personas", "emp"),
    S("unemployment_ths", "Parados LFS 15-74", "miles de personas", "une", unit="THS_PER"),
    S("unemployment_rate_pct", "Tasa de paro LFS 15-74", "% poblacion activa", "une", unit="PC_ACT"),
    S("compensation_per_employee_eur", "Remuneracion por asalariado", "EUR", "lp", unit="EUR", na_item="D1_SAL_PER"),
    S("hours_per_worker", "Horas por ocupado (concepto Contabilidad Nacional)", "horas/anio", "lp", unit="HW", na_item="HW_EMP"),
    S("productivity_per_hour_index_2020", "Productividad real por hora", "indice 2020=100", "lp", unit="I20", na_item="RLPR_HW"),
    S("hicp_headline_pct", "IAPC general, media anual", "% anual", "hicp", coicop="CP00"),
    S("hicp_core_pct", "IAPC sin energia ni alimentos no elaborados", "% anual", "hicp", coicop="TOT_X_NRG_FOOD_NP"),
    S("hicp_rent_pct", "IAPC alquileres efectivos", "% anual", "hicp", coicop="CP041"),
    S("long_rate_10y_pct", "Rendimiento deuda 10 anios (criterio convergencia)", "%", "rate"),
    S("gov_revenue_meur", "Ingresos totales AAPP", MEUR, "gov", na_item="TR"),
    S("gov_expenditure_meur", "Gastos totales AAPP", MEUR, "gov", na_item="TE"),
    S("gov_net_lending_meur", "Capacidad(+)/necesidad(-) de financiacion", MEUR, "gov", na_item="B9"),
    S("gov_interest_meur", "Intereses pagados AAPP", MEUR, "gov", na_item="D41PAY"),
    S("gov_vat_meur", "Impuestos tipo IVA", MEUR, "tax", na_item="D211"),
    S("gov_pit_meur", "Impuesto sobre la renta de personas/hogares", MEUR, "tax", na_item="D51A_C1"),
    S("gov_cit_meur", "Impuesto sobre la renta de sociedades", MEUR, "tax", na_item="D51B_C2"),
    S("gov_social_contributions_meur", "Cotizaciones sociales netas", MEUR, "gov", na_item="D61REC"),
    S("gov_social_benefits_meur", "Prestaciones sociales no en especie", MEUR, "gov", na_item="D62PAY"),
    S("gov_compensation_meur", "Remuneracion de asalariados publicos", MEUR, "gov", na_item="D1PAY"),
    S("gov_final_consumption_main_meur", "P3 en gov_10a_main (consumo final AAPP; contraste)", MEUR, "gov", na_item="P3"),
    S("gov_subsidies_meur", "Subvenciones pagadas", MEUR, "gov", na_item="D3PAY"),
    S("gov_investment_meur", "Formacion bruta de capital fijo AAPP", MEUR, "gov", na_item="P51G"),
    S("cofog_total_meur", "Gasto COFOG total", MEUR, "cofog", cofog99="TOTAL"),
    S("cofog_defence_meur", "Gasto COFOG defensa (GF02)", MEUR, "cofog", cofog99="GF02"),
    S("cofog_health_meur", "Gasto COFOG salud (GF07)", MEUR, "cofog", cofog99="GF07"),
    S("cofog_education_meur", "Gasto COFOG educacion (GF09)", MEUR, "cofog", cofog99="GF09"),
    S("cofog_social_protection_meur", "Gasto COFOG proteccion social (GF10)", MEUR, "cofog", cofog99="GF10"),
    S("cofog_old_age_meur", "Gasto COFOG vejez (GF1002; no equivale a nomina de pensiones)", MEUR, "cofog", cofog99="GF1002"),
    S("household_disposable_income_meur", "Renta disponible bruta de hogares (S14)", MEUR, "hh", na_item="B6G"),
    S("household_saving_meur", "Ahorro bruto de hogares (S14)", MEUR, "hh", na_item="B8G"),
    S("population_jan", "Poblacion a 1 de enero", "personas", "gind", indic_de="JAN"),
    S("births", "Nacimientos", "personas", "gind", indic_de="LBIRTH"),
    S("deaths", "Defunciones", "personas", "gind", indic_de="DEATH"),
    S("net_migration", "Saldo migratorio y ajuste estadistico", "personas", "gind", indic_de="CNMIGRAT"),
    S("households_lfs_ths", "Hogares (EPA)", "miles de hogares", "hhs"),
    S("house_price_index_2015", "Indice de precios de vivienda", "indice 2015=100", "hpi", unit="I15_A_AVG"),
    S("house_price_growth_pct", "Precio de vivienda, variacion media anual", "% anual", "hpi", unit="RCH_A_AVG"),
    S("housing_permits_ths", "Viviendas en licencias de obra", "miles de viviendas", "permits"),
]


def read_json(path: Path) -> Any:
    """JSON UTF-8; si los bytes no son UTF-8 se leen como Latin-1 (algunas series INE)."""
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    return json.loads(text)


def jsonstat_series(js: dict[str, Any], **selectors: str) -> tuple[Series, dict[int, str]]:
    """Serie anual y marcas de calidad de un cubo JSON-stat.

    Toda dimension distinta de time con mas de una categoria exige selector.
    """
    ids, size = js["id"], js["size"]
    unknown = set(selectors) - set(ids)
    if unknown:
        raise ValueError(f"selectores desconocidos: {sorted(unknown)}")
    fixed: dict[str, int] = {}
    for dim in ids:
        if dim == "time":
            continue
        categories = js["dimension"][dim]["category"]["index"]
        if dim in selectors:
            fixed[dim] = categories[selectors[dim]]
        elif len(categories) == 1:
            fixed[dim] = next(iter(categories.values()))
        else:
            raise ValueError(f"dimension {dim} sin selector")
    values: Series = {}
    flags: dict[int, str] = {}
    for period, time_index in js["dimension"]["time"]["category"]["index"].items():
        flat = 0
        for dim, n in zip(ids, size):
            flat = flat * n + (time_index if dim == "time" else fixed[dim])
        value = js.get("value", {}).get(str(flat))
        if value is not None:
            values[int(period)] = float(value)
            flag = (js.get("status") or {}).get(str(flat))
            if flag:
                flags[int(period)] = flag
    return values, flags


def combine(func: Any, *series: Series) -> Series:
    """Aplica func solo en los anios presentes en todas las series."""
    common = set(series[0]).intersection(*series[1:])
    return {y: func(*(s[y] for s in series)) for y in sorted(common)}


def lagged(series: Series) -> Series:
    return {y + 1: v for y, v in series.items()}


def ratio_pct(num: Series, den: Series) -> Series:
    return {y: v for y, v in combine(lambda a, b: 100.0 * a / b if b else None, num, den).items() if v is not None}


def growth_pct(series: Series) -> Series:
    return combine(lambda now, prev: 100.0 * (now / prev - 1.0), series, lagged(series))


def derive(d: dict[str, Series]) -> dict[str, tuple[str, str, Series]]:
    """Variables derivadas: id -> (formula, unidad, serie)."""
    gdp = d["gdp_nominal_meur"]
    labour_force = combine(lambda e, u: e + u, d["employment_ths"], d["unemployment_ths"])
    primary = combine(lambda b, i: b + i, d["gov_net_lending_meur"], d["gov_interest_meur"])
    out: dict[str, tuple[str, str, Series]] = {
        "gdp_real_growth_pct": ("crecimiento de gdp_real", "% anual", growth_pct(d["gdp_real_meur_clv20"])),
        "gdp_deflator_growth_pct": ("crecimiento del deflactor", "% anual", growth_pct(d["gdp_deflator_index_2020"])),
        "labour_force_ths": ("ocupados + parados", "miles de personas", labour_force),
        "gov_primary_balance_meur": ("B9 + D41PAY", MEUR, primary),
        "household_saving_rate_pct": ("B8G / B6G", "%", ratio_pct(d["household_saving_meur"], d["household_disposable_income_meur"])),
        "implicit_interest_rate_pct": ("intereses_t / deuda_t-1", "%", ratio_pct(d["gov_interest_meur"], lagged(d["gov_debt_meur"]))),
        # deuda_t = deuda_t-1 - B9_t + ajuste_t
        "debt_stock_flow_adjustment_meur": (
            "deuda_t - deuda_t-1 + B9_t",
            MEUR,
            combine(lambda now, prev, b9: now - prev + b9, d["gov_debt_meur"], lagged(d["gov_debt_meur"]), d["gov_net_lending_meur"]),
        ),
        "vat_over_household_consumption_pct": ("D211 / consumo hogares (proxy, no es tipo legal)", "%", ratio_pct(d["gov_vat_meur"], d["household_consumption_nominal_meur"])),
        "contributions_over_compensation_pct": ("D61 / D1 (proxy)", "%", ratio_pct(d["gov_social_contributions_meur"], d["compensation_employees_meur"])),
    }
    for name, numerator in [
        ("gov_debt_gdp_pct", d["gov_debt_meur"]),
        ("gov_balance_gdp_pct", d["gov_net_lending_meur"]),
        ("gov_primary_balance_gdp_pct", primary),
        ("gov_revenue_gdp_pct", d["gov_revenue_meur"]),
        ("gov_expenditure_gdp_pct", d["gov_expenditure_meur"]),
        ("gov_vat_gdp_pct", d["gov_vat_meur"]),
        ("gov_pit_gdp_pct", d["gov_pit_meur"]),
        ("gov_cit_gdp_pct", d["gov_cit_meur"]),
        ("gov_investment_gdp_pct", d["gov_investment_meur"]),
        ("gov_consumption_gdp_pct", d["gov_consumption_nominal_meur"]),
        ("gov_social_benefits_gdp_pct", d["gov_social_benefits_meur"]),
        ("cofog_defence_gdp_pct", d["cofog_defence_meur"]),
        ("cofog_old_age_gdp_pct", d["cofog_old_age_meur"]),
    ]:
        out[name] = (f"{name.removesuffix('_gdp_pct')} / PIB nominal", "% del PIB", ratio_pct(numerator, gdp))
    return out


def age_groups(js: dict[str, Any]) -> dict[str, Series]:
    """Grupos 0-14, 15-64 y 65+; un anio solo se publica si no falta ninguna edad."""
    groups = {
        "population_0_14": ["Y_LT1"] + [f"Y{a}" for a in range(1, 15)],
        "population_15_64": [f"Y{a}" for a in range(15, 65)],
        "population_65_plus": [f"Y{a}" for a in range(65, 100)] + ["Y_OPEN"],
    }
    out: dict[str, Series] = {}
    for name, labels in groups.items():
        parts = [jsonstat_series(js, age=label)[0] for label in labels]
        out[name] = combine(lambda *v: sum(v), *parts)
    return out


def verify_raw_hashes() -> list[str]:
    bad: list[str] = []
    for manifest in MANIFESTS:
        for item in read_json(manifest)["descargas"]:
            digest = hashlib.sha256((ROOT / item["fichero"]).read_bytes()).hexdigest()
            if digest != item["sha256"].lower():
                bad.append(item["fichero"])
    return bad


def provenance(relative: str) -> dict[str, Any]:
    """Procedencia tomada del sidecar; lo que no conste queda en null."""
    meta = read_json(RAW / f"{relative}.meta.json")
    return {
        "fichero": f"data/raw/{relative}",
        "organismo": meta.get("organismo"),
        "url": meta.get("url_peticion") or meta.get("url"),
        "fecha_descarga_utc": meta.get("fecha_descarga_utc"),
        "actualizacion_fuente": meta.get("actualizado_fuente"),
        "sha256": meta.get("sha256"),
    }


def max_abs(series: Series) -> float | None:
    return max((abs(v) for v in series.values()), default=None)


def run_checks(d: dict[str, Series]) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    def add(name: str, residual: Series, tolerance: float) -> None:
        worst = max_abs(residual)
        checks.append({"check": name, "passed": worst is not None and worst <= tolerance, "max_abs": worst,
                       "tolerancia": tolerance, "anios": len(residual)})

    add("identidad_demanda_nominal_meur", combine(
        lambda y, c, g, k, x, m: y - (c + g + k + x - m),
        d["gdp_nominal_meur"], d["household_consumption_nominal_meur"], d["gov_consumption_nominal_meur"],
        d["gross_capital_formation_nominal_meur"], d["exports_nominal_meur"], d["imports_nominal_meur"]), 3.0)
    add("consumo_total_igual_hogares_mas_aapp_meur", combine(
        lambda t, c, g: t - c - g, d["final_consumption_nominal_meur"],
        d["household_consumption_nominal_meur"], d["gov_consumption_nominal_meur"]), 2.0)
    add("p3_gov_main_es_consumo_final_aapp_meur", combine(
        lambda a, b: a - b, d["gov_final_consumption_main_meur"], d["gov_consumption_nominal_meur"]), 2.0)
    add("saldo_igual_ingresos_menos_gastos_meur", combine(
        lambda b, r, e: b - (r - e), d["gov_net_lending_meur"], d["gov_revenue_meur"], d["gov_expenditure_meur"]), 2.0)
    add("poblacion_grupos_igual_total_personas", combine(
        lambda t, a, b, c: t - a - b - c, d["population_total_pjan"], d["population_0_14"],
        d["population_15_64"], d["population_65_plus"]), 0.5)
    add("tasa_paro_derivada_vs_oficial_pp", combine(
        lambda r, u, lf: r - 100.0 * u / lf, d["unemployment_rate_pct"], d["unemployment_ths"],
        d["labour_force_ths"]), 0.1)
    add("cofog_total_vs_gasto_total_meur", combine(
        lambda a, b: a - b, d["cofog_total_meur"], d["gov_expenditure_meur"]), 2000.0)
    return checks


def main() -> int:
    bad_hashes = verify_raw_hashes()
    if bad_hashes:
        raise SystemExit(f"SHA-256 no coincide, se aborta: {bad_hashes}")

    cubes = {key: read_json(RAW / path) for key, path in DATASETS.items()}
    data: dict[str, Series] = {}
    # id -> (definicion, unidad, ruta raw | None, codigo, origen, marcas)
    meta: dict[str, tuple[str, str, str | None, str, str, dict[int, str]]] = {}

    def register(vid: str, series: Series, definition: str, unit: str, path: str | None,
                 code: str, origin: str, flags: dict[int, str] | None = None) -> None:
        series = {y: v for y, v in series.items() if y in YEARS or (vid == "population_jan" and y == 2026)}
        if not series:
            raise ValueError(f"serie vacia: {vid}")
        data[vid] = series
        meta[vid] = (definition, unit, path, code, origin, flags or {})

    for spec in SPECS:
        values, flags = jsonstat_series(cubes[spec.dataset], **spec.selectors)
        path = DATASETS[spec.dataset]
        code = " ".join(f"{k}={v}" for k, v in spec.selectors.items()) or "serie unica del fichero"
        register(spec.variable_id, values, spec.definition, spec.unit, path,
                 f"{cubes[spec.dataset].get('extension', {}).get('id', Path(path).stem)} {code}",
                 "observado", flags)

    debt_obj = read_json(RAW / BDE_DEBT)
    debt_obj = debt_obj[0] if isinstance(debt_obj, list) else debt_obj
    register("gov_debt_meur", {int(str(f)[:4]): float(v) for f, v in zip(debt_obj["fechas"], debt_obj["valores"]) if v is not None},
             "Deuda PDE de las AAPP", MEUR, BDE_DEBT, "DANPDE2010_P00000_PS_APU", "observado")

    rent = read_json(RAW / INE_RENT)
    rent = rent[0] if isinstance(rent, list) else rent
    register("rent_index_ipva", {int(o["Anyo"]): float(o["Valor"]) for o in rent["Data"] if o.get("Valor") is not None},
             "IPVA, indice general (estadistica experimental)", "indice 2015=100", INE_RENT, "IPVA4962", "observado")

    pjan = cubes["pjan"]
    register("population_total_pjan", jsonstat_series(pjan, age="TOTAL")[0], "Poblacion total (demo_pjan)",
             "personas", DATASETS["pjan"], "demo_pjan age=TOTAL", "observado")
    for vid, series in age_groups(pjan).items():
        register(vid, series, f"Grupo de edad {vid}", "personas", DATASETS["pjan"],
                 "demo_pjan suma de edades", "derivado")

    for vid, (formula, unit, series) in derive(data).items():
        register(vid, series, formula, unit, None, formula, "derivado")

    checks = run_checks(data)

    OUT.mkdir(parents=True, exist_ok=True)
    columns = list(data)
    all_years = sorted({y for s in data.values() for y in s})
    with (OUT / "core_annual_wide.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["year", *columns])
        for year in all_years:
            writer.writerow([year, *(f"{data[c][year]:.10g}" if year in data[c] else "" for c in columns)])
    with (OUT / "core_annual_long.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["year", "variable_id", "value", "unit", "origin", "source_flag", "source_file"])
        for year in all_years:
            for vid in columns:
                if year in data[vid]:
                    _, unit, path, _, origin, flags = meta[vid]
                    writer.writerow([year, vid, f"{data[vid][year]:.10g}", unit, origin,
                                     flags.get(year, ""), f"data/raw/{path}" if path else ""])
    catalog = {
        vid: {
            "definicion": definition, "unidad": unit, "codigo": code, "origen": origin,
            "primer_anio": min(data[vid]), "ultimo_anio": max(data[vid]), "n": len(data[vid]),
            "marcas_por_anio": flags, "procedencia": provenance(path) if path else None,
        }
        for vid, (definition, unit, path, code, origin, flags) in meta.items()
    }
    (OUT / "core_catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    report = {
        "producto": "Validacion del nucleo P0.2 v2",
        "hashes_raw_verificados": sum(len(read_json(m)["descargas"]) for m in MANIFESTS),
        "variables": len(columns),
        "variables_observadas": sum(1 for v in meta.values() if v[4] == "observado"),
        "checks": checks,
        "resultado": "superada" if all(c["passed"] for c in checks) else "revisar",
    }
    (OUT / "validation_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["resultado"] == "superada" else 1


if __name__ == "__main__":
    raise SystemExit(main())
