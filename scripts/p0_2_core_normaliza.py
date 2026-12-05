"""P0.2 - Normalizacion del nucleo de datos (Core Data).

Lee exclusivamente los ficheros originales de data/raw/ y escribe productos
derivados en data/processed/core/. No modifica ningun original.

Uso:
    python scripts/p0_2_core_normaliza.py

Salidas:
    data/processed/core/core_annual_wide.csv
    data/processed/core/core_annual_long.csv
    data/processed/core/core_quarterly_long.csv
    data/processed/core/core_latest_observations.csv
    data/processed/core/core_metadata.json
    data/processed/core/validation_report.json

Solo biblioteca estandar. Sin dependencias externas.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PILOT = RAW / "pilot"
CORE = RAW / "core"
OUT = ROOT / "data" / "processed" / "core"

YEARS = list(range(1995, 2026))


# ---------------------------------------------------------------------------
# Lectura y utilidades
# ---------------------------------------------------------------------------
def read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def read_ine(path: Path) -> dict[str, Any]:
    """Lee un JSON del INE (ISO-8859-1 real, aunque la cabecera declare UTF-8)."""
    text = path.read_bytes().decode("latin-1")
    obj = json.loads(text)
    return obj[0] if isinstance(obj, list) else obj


def js_cell(js: dict[str, Any], **sel: str) -> float | None:
    """Valor de una celda JSON-stat identificada por etiquetas de categoria."""
    ids: list[str] = js["id"]
    size: list[int] = js["size"]
    idx: dict[str, int] = {}
    for dim in ids:
        cats = js["dimension"][dim]["category"]["index"]
        if dim in sel:
            if sel[dim] not in cats:
                return None
            idx[dim] = cats[sel[dim]]
        else:
            if len(cats) != 1:
                raise ValueError(f"Dimension {dim} tiene {len(cats)} categorias y no se filtro")
            idx[dim] = next(iter(cats.values()))
    flat = 0
    for dim, n in zip(ids, size):
        flat = flat * n + idx[dim]
    value = js.get("value", {}).get(str(flat))
    return None if value is None else float(value)


def js_series(js: dict[str, Any], **sel: str) -> dict[str, float]:
    """Serie completa indexada por la etiqueta de la dimension time."""
    out: dict[str, float] = {}
    for period in js["dimension"]["time"]["category"]["index"]:
        value = js_cell(js, time=period, **sel)
        if value is not None:
            out[period] = value
    return out


def ine_annual(path: Path) -> dict[int, float]:
    serie = read_ine(path)
    out: dict[int, float] = {}
    for obs in serie["Data"]:
        if obs.get("Anyo") is None or obs.get("Valor") is None:
            continue
        out[int(obs["Anyo"])] = float(obs["Valor"])
    return out


def ine_quarterly(path: Path) -> list[dict[str, Any]]:
    serie = read_ine(path)
    rows: list[dict[str, Any]] = []
    for obs in serie["Data"]:
        if obs.get("Anyo") is None or obs.get("Valor") is None:
            continue
        period = int(obs["FK_Periodo"])
        quarter = {19: 1, 20: 2, 21: 3, 22: 4}.get(period)
        if quarter is None:
            continue
        rows.append(
            {
                "year": int(obs["Anyo"]),
                "quarter": quarter,
                "value": float(obs["Valor"]),
                "status": "provisional" if obs.get("FK_TipoDato") == 2 else "final",
            }
        )
    return rows


def bde_annual(path: Path) -> dict[int, float]:
    obj = read_json(path)
    serie = obj[0] if isinstance(obj, list) else obj
    out: dict[int, float] = {}
    for date, value in zip(serie["fechas"], serie["valores"]):
        if value is None:
            continue
        out[int(str(date)[:4])] = float(value)
    return out


def bde_quarterly(path: Path) -> list[dict[str, Any]]:
    obj = read_json(path)
    serie = obj[0] if isinstance(obj, list) else obj
    rows: list[dict[str, Any]] = []
    for date, value in zip(serie["fechas"], serie["valores"]):
        if value is None:
            continue
        year = int(str(date)[:4])
        month = int(str(date)[5:7])
        quarter = {1: 1, 4: 2, 7: 3, 10: 4}.get(month)
        if quarter is None:
            continue
        rows.append({"year": year, "quarter": quarter, "value": float(value), "status": "final"})
    return rows


def add(store: dict[str, dict[int, float]], name: str, series: dict[str, float], cast=int) -> None:
    store[name] = {cast(k): v for k, v in series.items()}


def pct_change(series: dict[int, float]) -> dict[int, float]:
    out: dict[int, float] = {}
    for year in YEARS:
        if year - 1 in series and series[year - 1]:
            out[year] = (series[year] / series[year - 1] - 1.0) * 100.0
    return out


# ---------------------------------------------------------------------------
# Carga de originales
# ---------------------------------------------------------------------------
nama_cp = read_json(CORE / "eurostat" / "eurostat_nama_10_gdp_ES_CP_MEUR.json")
nama_real = read_json(CORE / "eurostat" / "eurostat_nama_10_gdp_ES_CLV20_MEUR.json")
nama_defl = read_json(CORE / "eurostat" / "eurostat_nama_10_gdp_ES_PD20_EUR.json")
lp_ulc = read_json(CORE / "eurostat" / "eurostat_nama_10_lp_ulc_ES.json")
lfsi = read_json(CORE / "eurostat" / "eurostat_lfsi_emp_a_ES.json")
lfsa = read_json(CORE / "eurostat" / "eurostat_lfsa_egan_ES.json")
une = read_json(CORE / "eurostat" / "eurostat_une_rt_a_ES.json")
hicp = read_json(CORE / "eurostat" / "eurostat_prc_hicp_aind_ES.json")
gov = read_json(CORE / "eurostat" / "eurostat_gov_10a_main_ES_S13_MIO_EUR.json")
hh_income = read_json(CORE / "eurostat" / "eurostat_nasa_10_nf_tr_ES_S14.json")
pjan = read_json(CORE / "eurostat" / "eurostat_demo_pjan_ES.json")
gind = read_json(CORE / "eurostat" / "eurostat_demo_gind_ES.json")
hh_lfs = read_json(CORE / "eurostat" / "eurostat_lfst_hhnhtych_ES.json")
hpi = read_json(CORE / "eurostat" / "eurostat_prc_hpi_a_ES.json")
permits = read_json(CORE / "eurostat" / "eurostat_sts_cobp_a_ES.json")
lt_rate = read_json(CORE / "eurostat" / "eurostat_irt_lt_mcby_a_ES.json")

annual: dict[str, dict[int, float]] = {}
add(annual, "gdp_nominal_meur", js_series(nama_cp, na_item="B1GQ"))
add(annual, "gdp_real_meur_clv20", js_series(nama_real, na_item="B1GQ"))
add(annual, "gdp_deflator_index_2020", js_series(nama_defl, na_item="B1GQ"))
add(annual, "final_consumption_nominal_meur", js_series(nama_cp, na_item="P3"))
add(annual, "household_consumption_nominal_meur", js_series(nama_cp, na_item="P31_S14_S15"))
add(annual, "household_consumption_real_meur_clv20", js_series(nama_real, na_item="P31_S14_S15"))
add(annual, "gfcf_nominal_meur", js_series(nama_cp, na_item="P51G"))
add(annual, "gfcf_real_meur_clv20", js_series(nama_real, na_item="P51G"))
add(annual, "exports_nominal_meur", js_series(nama_cp, na_item="P6"))
add(annual, "imports_nominal_meur", js_series(nama_cp, na_item="P7"))
add(annual, "compensation_employees_meur", js_series(nama_cp, na_item="D1"))

add(annual, "employment_ths", js_series(lfsa))
add(annual, "employment_15_64_ths", js_series(lfsi, indic_em="EMP_LFS"))
add(annual, "unemployment_rate_official_pct", js_series(une, unit="PC_ACT"))
add(annual, "unemployment_official_ths", js_series(une, unit="THS_PER"))
add(annual, "compensation_per_employee_eur", js_series(lp_ulc, na_item="D1_SAL_PER", unit="EUR"))
add(annual, "hours_per_worker", js_series(lp_ulc, na_item="HW_EMP", unit="HW"))
add(annual, "labour_productivity_per_hour_index_2020", js_series(lp_ulc, na_item="RLPR_HW", unit="I20"))
add(annual, "unit_labour_cost_index_2020", js_series(lp_ulc, na_item="NULC_HW", unit="I20"))

add(annual, "cpi_headline_pct", js_series(hicp, coicop="CP00"))
add(annual, "cpi_core_pct", js_series(hicp, coicop="TOT_X_NRG_FOOD_NP"))
add(annual, "rent_price_growth_hicp_pct", js_series(hicp, coicop="CP041"))

add(annual, "gov_revenue_meur", js_series(gov, na_item="TR"))
add(annual, "gov_expenditure_meur", js_series(gov, na_item="TE"))
add(annual, "gov_net_lending_meur", js_series(gov, na_item="B9"))
add(annual, "gov_interest_meur", js_series(gov, na_item="D41PAY"))
add(annual, "gov_vat_revenue_meur", js_series(gov, na_item="D211REC"))
add(annual, "gov_taxes_production_meur", js_series(gov, na_item="D2REC"))
add(annual, "gov_current_taxes_income_wealth_meur", js_series(gov, na_item="D5REC"))
add(annual, "gov_household_income_tax_meur", js_series(gov, na_item="D51A_C1REC"))
add(annual, "gov_corporate_tax_meur", js_series(gov, na_item="D51B_C2REC"))
add(annual, "gov_social_contributions_meur", js_series(gov, na_item="D61REC"))
add(annual, "gov_public_compensation_meur", js_series(gov, na_item="D1PAY"))
add(annual, "gov_public_intermediate_consumption_meur", js_series(gov, na_item="P3"))
add(annual, "gov_subsidies_meur", js_series(gov, na_item="D3PAY"))
add(annual, "gov_social_benefits_meur", js_series(gov, na_item="D62PAY"))
add(annual, "gov_public_investment_meur", js_series(gov, na_item="P51G"))

add(annual, "household_disposable_income_meur", js_series(hh_income, na_item="B6G"))
add(annual, "household_saving_meur", js_series(hh_income, na_item="B8G"))

add(annual, "population_jan", js_series(gind, indic_de="JAN"))
add(annual, "births", js_series(gind, indic_de="LBIRTH"))
add(annual, "deaths", js_series(gind, indic_de="DEATH"))
add(annual, "net_migration", js_series(gind, indic_de="CNMIGRAT"))

add(annual, "households_lfs_ths", js_series(hh_lfs))
add(annual, "house_price_index_2015", js_series(hpi, unit="I15_A_AVG"))
add(annual, "house_price_growth_pct", js_series(hpi, unit="RCH_A_AVG"))
add(annual, "housing_permits_dwellings_ths", js_series(permits))
add(annual, "long_term_interest_rate_pct", js_series(lt_rate))

# Stock de deuda: BdE anual (data/raw/pilot)
add(annual, "gov_debt_meur", bde_annual(PILOT / "bde" / "bde_DANPDE2010_P00000_PS_APU_deuda_pde_anual.json"))

# Poblacion por grandes grupos de edad (demo_pjan: suma de edades individuales)
age_cats = list(pjan["dimension"]["age"]["category"]["index"])
ages_num = {int(a[1:]): a for a in age_cats if a.startswith("Y") and a[1:].isdigit()}


def age_group_sum(labels: list[str]) -> dict[int, float]:
    total: dict[int, float] = {}
    for year in YEARS:
        acc = 0.0
        found = False
        for label in labels:
            if label not in age_cats:
                continue
            value = js_cell(pjan, age=label, time=str(year))
            if value is not None:
                acc += value
                found = True
        if found:
            total[year] = acc
    return total


group_0_14 = ["Y_LT1"] + [ages_num[a] for a in range(1, 15) if a in ages_num]
group_15_64 = [ages_num[a] for a in range(15, 65) if a in ages_num]
group_65_plus = [ages_num[a] for a in range(65, 100) if a in ages_num] + ["Y_OPEN"]

add(annual, "population_0_14", age_group_sum(group_0_14))
add(annual, "population_15_64", age_group_sum(group_15_64))
add(annual, "population_65_plus", age_group_sum(group_65_plus))
add(annual, "population_total_pjan", js_series(pjan, age="TOTAL"))

# ---------------------------------------------------------------------------
# Derivadas
# ---------------------------------------------------------------------------
annual["gdp_real_growth_pct"] = pct_change(annual["gdp_real_meur_clv20"])
annual["gdp_deflator_growth_pct"] = pct_change(annual["gdp_deflator_index_2020"])

annual["labour_force_ths"] = {
    y: annual["employment_ths"][y] + annual["unemployment_official_ths"][y]
    for y in YEARS
    if y in annual["employment_ths"] and y in annual["unemployment_official_ths"]
}
annual["unemployment_derived_ths"] = {
    y: annual["labour_force_ths"][y] - annual["employment_ths"][y]
    for y in annual["labour_force_ths"]
}
annual["unemployment_rate_derived_pct"] = {
    y: 100.0 * annual["unemployment_derived_ths"][y] / annual["labour_force_ths"][y]
    for y in annual["labour_force_ths"]
    if annual["labour_force_ths"].get(y)
}
annual["gov_primary_balance_meur"] = {
    y: annual["gov_net_lending_meur"][y] + annual["gov_interest_meur"][y]
    for y in YEARS
    if y in annual["gov_net_lending_meur"] and y in annual["gov_interest_meur"]
}

for name, num in [
    ("gov_debt_gdp_pct", "gov_debt_meur"),
    ("gov_deficit_gdp_pct", "gov_net_lending_meur"),
    ("gov_primary_balance_gdp_pct", "gov_primary_balance_meur"),
    ("gov_revenue_gdp_pct", "gov_revenue_meur"),
    ("gov_expenditure_gdp_pct", "gov_expenditure_meur"),
    ("gov_vat_gdp_pct", "gov_vat_revenue_meur"),
    ("gov_household_income_tax_gdp_pct", "gov_household_income_tax_meur"),
    ("gov_corporate_tax_gdp_pct", "gov_corporate_tax_meur"),
    ("gov_social_contributions_gdp_pct", "gov_social_contributions_meur"),
    ("gov_social_benefits_gdp_pct", "gov_social_benefits_meur"),
    ("gov_public_investment_gdp_pct", "gov_public_investment_meur"),
    ("gov_public_compensation_gdp_pct", "gov_public_compensation_meur"),
]:
    annual[name] = {
        y: 100.0 * annual[num][y] / annual["gdp_nominal_meur"][y]
        for y in YEARS
        if y in annual[num] and annual["gdp_nominal_meur"].get(y)
    }

annual["household_saving_rate_pct"] = {
    y: 100.0 * annual["household_saving_meur"][y] / annual["household_disposable_income_meur"][y]
    for y in YEARS
    if annual["household_disposable_income_meur"].get(y)
    and y in annual["household_saving_meur"]
}

# ---------------------------------------------------------------------------
# Metadatos de variables
# ---------------------------------------------------------------------------
META: dict[str, dict[str, Any]] = {
    "gdp_nominal_meur": ("PIB a precios de mercado, precios corrientes", "millones EUR", "eurostat_nama_10_gdp_ES_CP_MEUR.json", "B1GQ / CP_MEUR", "dato original"),
    "gdp_real_meur_clv20": ("PIB en volumen encadenado, referencia 2020", "millones EUR (volumen encadenado)", "eurostat_nama_10_gdp_ES_CLV20_MEUR.json", "B1GQ / CLV20_MEUR", "dato original"),
    "gdp_deflator_index_2020": ("Deflactor implicito del PIB", "indice 2020=100", "eurostat_nama_10_gdp_ES_PD20_EUR.json", "B1GQ / PD20_EUR", "dato original"),
    "gdp_real_growth_pct": ("Crecimiento real del PIB", "% anual", "-", "derivada de gdp_real_meur_clv20", "derivada"),
    "gdp_deflator_growth_pct": ("Inflacion implicita del PIB", "% anual", "-", "derivada de gdp_deflator_index_2020", "derivada"),
    "final_consumption_nominal_meur": ("Gasto en consumo final", "millones EUR", "eurostat_nama_10_gdp_ES_CP_MEUR.json", "P3 / CP_MEUR", "dato original"),
    "household_consumption_nominal_meur": ("Consumo final de hogares e ISFLSH", "millones EUR", "eurostat_nama_10_gdp_ES_CP_MEUR.json", "P31_S14_S15 / CP_MEUR", "dato original"),
    "household_consumption_real_meur_clv20": ("Consumo final de hogares e ISFLSH en volumen", "millones EUR (volumen encadenado)", "eurostat_nama_10_gdp_ES_CLV20_MEUR.json", "P31_S14_S15 / CLV20_MEUR", "dato original"),
    "gfcf_nominal_meur": ("Formacion bruta de capital fijo", "millones EUR", "eurostat_nama_10_gdp_ES_CP_MEUR.json", "P51G / CP_MEUR", "dato original"),
    "gfcf_real_meur_clv20": ("Formacion bruta de capital fijo en volumen", "millones EUR (volumen encadenado)", "eurostat_nama_10_gdp_ES_CLV20_MEUR.json", "P51G / CLV20_MEUR", "dato original"),
    "exports_nominal_meur": ("Exportaciones de bienes y servicios", "millones EUR", "eurostat_nama_10_gdp_ES_CP_MEUR.json", "P6 / CP_MEUR", "dato original"),
    "imports_nominal_meur": ("Importaciones de bienes y servicios", "millones EUR", "eurostat_nama_10_gdp_ES_CP_MEUR.json", "P7 / CP_MEUR", "dato original"),
    "compensation_employees_meur": ("Remuneracion de los asalariados", "millones EUR", "eurostat_nama_10_gdp_ES_CP_MEUR.json", "D1 / CP_MEUR", "dato original"),
    "employment_ths": ("Ocupados EPA armonizada, 15-74", "miles de personas", "eurostat_lfsa_egan_ES.json", "EMP / Y15-74 / THS_PER", "dato original"),
    "employment_15_64_ths": ("Ocupados EPA armonizada, 15-64 (contraste)", "miles de personas", "eurostat_lfsi_emp_a_ES.json", "EMP_LFS / Y15-64 / THS_PER", "dato original"),
    "labour_force_ths": ("Poblacion activa, 15-74", "miles de personas", "-", "empleo + desempleo oficial", "derivada"),
    "unemployment_derived_ths": ("Desempleo, 15-74", "miles de personas", "-", "poblacion activa - empleo", "derivada"),
    "unemployment_rate_derived_pct": ("Tasa de desempleo derivada, 15-74", "% de la poblacion activa", "-", "desempleo / poblacion activa", "derivada"),
    "unemployment_rate_official_pct": ("Tasa de desempleo oficial armonizada, 15-74", "% de la poblacion activa", "eurostat_une_rt_a_ES.json", "PC_ACT / Y15-74", "dato original"),
    "unemployment_official_ths": ("Desempleo oficial armonizado, 15-74", "miles de personas", "eurostat_une_rt_a_ES.json", "THS_PER / Y15-74", "dato original"),
    "compensation_per_employee_eur": ("Remuneracion por asalariado", "EUR por asalariado", "eurostat_nama_10_lp_ulc_ES.json", "D1_SAL_PER / EUR", "dato original"),
    "hours_per_worker": ("Horas trabajadas por ocupado", "horas por ocupado", "eurostat_nama_10_lp_ulc_ES.json", "HW_EMP / HW", "dato original"),
    "labour_productivity_per_hour_index_2020": ("Productividad real por hora trabajada", "indice 2020=100", "eurostat_nama_10_lp_ulc_ES.json", "RLPR_HW / I20", "dato original"),
    "unit_labour_cost_index_2020": ("Coste laboral unitario nominal por hora", "indice 2020=100", "eurostat_nama_10_lp_ulc_ES.json", "NULC_HW / I20", "dato original"),
    "cpi_headline_pct": ("Inflacion general IPCA", "% anual", "eurostat_prc_hicp_aind_ES.json", "CP00 / RCH_A_AVG", "dato original"),
    "cpi_core_pct": ("Inflacion subyacente IPCA (sin energia ni alimentos no elaborados)", "% anual", "eurostat_prc_hicp_aind_ES.json", "TOT_X_NRG_FOOD_NP / RCH_A_AVG", "dato original"),
    "rent_price_growth_hicp_pct": ("Variacion anual de alquileres efectivos IPCA", "% anual", "eurostat_prc_hicp_aind_ES.json", "CP041 / RCH_A_AVG", "dato original"),
    "gov_revenue_meur": ("Recursos totales de las AAPP", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "TR / S13 / MIO_EUR", "dato original"),
    "gov_expenditure_meur": ("Empleos totales de las AAPP", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "TE / S13 / MIO_EUR", "dato original"),
    "gov_net_lending_meur": ("Capacidad (+) / necesidad (-) de financiacion de las AAPP", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "B9 / S13 / MIO_EUR", "dato original"),
    "gov_interest_meur": ("Intereses devengados de las AAPP", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "D41PAY / S13 / MIO_EUR", "dato original"),
    "gov_vat_revenue_meur": ("Recaudacion de IVA", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "D211REC / S13 / MIO_EUR", "dato original"),
    "gov_taxes_production_meur": ("Impuestos sobre la produccion e importaciones", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "D2REC / S13 / MIO_EUR", "dato original"),
    "gov_current_taxes_income_wealth_meur": ("Impuestos corrientes sobre renta y patrimonio", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "D5REC / S13 / MIO_EUR", "dato original"),
    "gov_household_income_tax_meur": ("Impuestos sobre la renta de hogares (IRPF y similares)", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "D51A_C1REC / S13 / MIO_EUR", "dato original"),
    "gov_corporate_tax_meur": ("Impuestos sobre sociedades", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "D51B_C2REC / S13 / MIO_EUR", "dato original"),
    "gov_social_contributions_meur": ("Cotizaciones sociales netas", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "D61REC / S13 / MIO_EUR", "dato original"),
    "gov_public_compensation_meur": ("Remuneracion de asalariados publicos", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "D1PAY / S13 / MIO_EUR", "dato original"),
    "gov_public_intermediate_consumption_meur": ("Consumo intermedio de las AAPP", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "P3 / S13 / MIO_EUR", "dato original"),
    "gov_subsidies_meur": ("Subvenciones pagadas por las AAPP", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "D3PAY / S13 / MIO_EUR", "dato original"),
    "gov_social_benefits_meur": ("Prestaciones sociales distintas de transferencias en especie", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "D62PAY / S13 / MIO_EUR", "dato original"),
    "gov_public_investment_meur": ("Formacion bruta de capital fijo de las AAPP", "millones EUR", "eurostat_gov_10a_main_ES_S13_MIO_EUR.json", "P51G / S13 / MIO_EUR", "dato original"),
    "household_disposable_income_meur": ("Renta disponible bruta de los hogares", "millones EUR", "eurostat_nasa_10_nf_tr_ES_S14.json", "B6G / S14 / RECV / CP_MEUR", "dato original"),
    "household_saving_meur": ("Ahorro bruto de los hogares", "millones EUR", "eurostat_nasa_10_nf_tr_ES_S14.json", "B8G / S14 / RECV / CP_MEUR", "dato original"),
    "household_saving_rate_pct": ("Tasa de ahorro bruta de los hogares", "% de la renta disponible bruta", "-", "B8G / B6G", "derivada"),
    "gov_primary_balance_meur": ("Saldo primario de las AAPP", "millones EUR", "-", "B9 + D41PAY", "derivada"),
    "gov_debt_meur": ("Deuda bruta consolidada PDE de las AAPP", "millones EUR", "bde_DANPDE2010_P00000_PS_APU_deuda_pde_anual.json", "DANPDE2010_P00000_PS_APU", "dato original"),
    "gov_debt_gdp_pct": ("Deuda PDE sobre PIB nominal", "% del PIB", "-", "gov_debt_meur / gdp_nominal_meur", "derivada"),
    "gov_deficit_gdp_pct": ("Saldo AAPP sobre PIB nominal", "% del PIB", "-", "B9 / PIB", "derivada"),
    "gov_primary_balance_gdp_pct": ("Saldo primario sobre PIB nominal", "% del PIB", "-", "(B9 + D41PAY) / PIB", "derivada"),
    "gov_revenue_gdp_pct": ("Recursos AAPP sobre PIB nominal", "% del PIB", "-", "TR / PIB", "derivada"),
    "gov_expenditure_gdp_pct": ("Empleos AAPP sobre PIB nominal", "% del PIB", "-", "TE / PIB", "derivada"),
    "population_jan": ("Poblacion a 1 de enero", "personas", "eurostat_demo_gind_ES.json", "JAN", "dato original"),
    "births": ("Nacimientos", "personas", "eurostat_demo_gind_ES.json", "LBIRTH", "dato original"),
    "deaths": ("Defunciones", "personas", "eurostat_demo_gind_ES.json", "DEATH", "dato original"),
    "net_migration": ("Saldo migratorio mas ajuste estadistico", "personas", "eurostat_demo_gind_ES.json", "CNMIGRAT", "dato original"),
    "population_0_14": ("Poblacion de 0 a 14 anos", "personas", "eurostat_demo_pjan_ES.json", "suma de Y_LT1 y Y1..Y14", "derivada por agregacion"),
    "population_15_64": ("Poblacion de 15 a 64 anos", "personas", "eurostat_demo_pjan_ES.json", "suma de Y15..Y64", "derivada por agregacion"),
    "population_65_plus": ("Poblacion de 65 y mas anos", "personas", "eurostat_demo_pjan_ES.json", "suma de Y65..Y99 y Y_OPEN", "derivada por agregacion"),
    "population_total_pjan": ("Poblacion total a 1 de enero (demo_pjan)", "personas", "eurostat_demo_pjan_ES.json", "TOTAL", "dato original"),
    "households_lfs_ths": ("Hogares segun EPA", "miles de hogares", "eurostat_lfst_hhnhtych_ES.json", "TOTAL / THS_HH", "dato original"),
    "house_price_index_2015": ("Indice de precios de vivienda", "indice 2015=100", "eurostat_prc_hpi_a_ES.json", "TOTAL / I15_A_AVG", "dato original"),
    "house_price_growth_pct": ("Variacion anual de precios de vivienda", "% anual", "eurostat_prc_hpi_a_ES.json", "TOTAL / RCH_A_AVG", "dato original"),
    "housing_permits_dwellings_ths": ("Licencias de obra, viviendas", "miles de viviendas", "eurostat_sts_cobp_a_ES.json", "BPRM_DW / CPA_F41001_X_410014 / THS", "dato original"),
    "long_term_interest_rate_pct": ("Tipo de interes a 10 anos (criterio de convergencia)", "%", "eurostat_irt_lt_mcby_a_ES.json", "MCBY", "dato original"),
}

# ---------------------------------------------------------------------------
# Escritura: panel anual
# ---------------------------------------------------------------------------
OUT.mkdir(parents=True, exist_ok=True)
columns = list(META.keys())


def fmt(value: float | None) -> str:
    if value is None:
        return ""
    return f"{value:.10g}"


with (OUT / "core_annual_wide.csv").open("w", newline="", encoding="utf-8-sig") as fh:
    writer = csv.writer(fh)
    writer.writerow(["year"] + columns)
    for year in YEARS:
        writer.writerow([year] + [fmt(annual[c].get(year)) for c in columns])

with (OUT / "core_annual_long.csv").open("w", newline="", encoding="utf-8-sig") as fh:
    writer = csv.writer(fh)
    writer.writerow(["year", "variable_id", "value", "unit", "source_file", "source_code", "origin"])
    for year in YEARS:
        for col in columns:
            if year in annual[col]:
                definition, unit, source_file, source_code, origin = META[col]
                writer.writerow([year, col, fmt(annual[col][year]), unit, source_file, source_code, origin])

# ---------------------------------------------------------------------------
# Escritura: trimestral
# ---------------------------------------------------------------------------
quarterly_rows: list[dict[str, Any]] = []

for row in ine_quarterly(PILOT / "ine" / "ine_CNTR6548_pib_nominal_trimestral.json"):
    quarterly_rows.append({**row, "variable_id": "gdp_nominal_meur_q", "unit": "millones EUR", "source_file": "ine_CNTR6548_pib_nominal_trimestral.json", "origin": "dato original"})
for row in bde_quarterly(PILOT / "bde" / "bde_DTNPDE2010_P00000_PS_APU_deuda_pde_trimestral.json"):
    quarterly_rows.append({**row, "variable_id": "gov_debt_meur_q", "unit": "millones EUR", "source_file": "bde_DTNPDE2010_P00000_PS_APU_deuda_pde_trimestral.json", "origin": "dato original"})
for row in ine_quarterly(CORE / "ine" / "ine_ECP355533_hogares_trimestral.json"):
    quarterly_rows.append({**row, "variable_id": "households_ecp_q", "unit": "hogares", "source_file": "ine_ECP355533_hogares_trimestral.json", "origin": "dato original"})
for row in ine_quarterly(CORE / "ine" / "ine_ECP320_poblacion_trimestral.json"):
    quarterly_rows.append({**row, "variable_id": "population_ecp_q", "unit": "personas", "source_file": "ine_ECP320_poblacion_trimestral.json", "origin": "dato original"})

quarterly_rows.sort(key=lambda r: (r["year"], r["quarter"], r["variable_id"]))
with (OUT / "core_quarterly_long.csv").open("w", newline="", encoding="utf-8-sig") as fh:
    writer = csv.writer(fh)
    writer.writerow(["year", "quarter", "variable_id", "value", "unit", "status", "source_file", "origin"])
    for row in quarterly_rows:
        writer.writerow([row["year"], row["quarter"], row["variable_id"], fmt(row["value"]), row["unit"], row["status"], row["source_file"], row["origin"]])

# ---------------------------------------------------------------------------
# Observaciones mas recientes (puente 2026)
# ---------------------------------------------------------------------------
latest: list[dict[str, Any]] = []


def last_of(rows: Iterable[dict[str, Any]]) -> dict[str, Any] | None:
    rows = list(rows)
    return max(rows, key=lambda r: (r["year"], r["quarter"])) if rows else None


for variable, reader, path, unit in [
    ("gdp_nominal_meur_q", ine_quarterly, PILOT / "ine" / "ine_CNTR6548_pib_nominal_trimestral.json", "millones EUR"),
    ("gov_debt_meur_q", bde_quarterly, PILOT / "bde" / "bde_DTNPDE2010_P00000_PS_APU_deuda_pde_trimestral.json", "millones EUR"),
    ("households_ecp_q", ine_quarterly, CORE / "ine" / "ine_ECP355533_hogares_trimestral.json", "hogares"),
    ("population_ecp_q", ine_quarterly, CORE / "ine" / "ine_ECP320_poblacion_trimestral.json", "personas"),
]:
    rows = reader(path)
    row = last_of(rows)
    if row:
        latest.append({"variable_id": variable, "period": f"{row['year']}-Q{row['quarter']}", "value": fmt(row["value"]), "unit": unit, "status": row["status"], "source_file": path.name})

for variable, series in [
    ("population_jan", annual["population_jan"]),
    ("births", annual["births"]),
    ("deaths", annual["deaths"]),
    ("net_migration", annual["net_migration"]),
    ("house_price_growth_pct", annual["house_price_growth_pct"]),
    ("cpi_headline_pct", annual["cpi_headline_pct"]),
    ("cpi_core_pct", annual["cpi_core_pct"]),
]:
    year = max(series)
    latest.append({"variable_id": variable, "period": str(year), "value": fmt(series[year]), "unit": META[variable][1], "status": "observed", "source_file": META[variable][2]})

with (OUT / "core_latest_observations.csv").open("w", newline="", encoding="utf-8-sig") as fh:
    writer = csv.writer(fh)
    writer.writerow(["variable_id", "period", "value", "unit", "status", "source_file"])
    for row in latest:
        writer.writerow([row["variable_id"], row["period"], row["value"], row["unit"], row["status"], row["source_file"]])

# ---------------------------------------------------------------------------
# Metadatos
# ---------------------------------------------------------------------------
metadata = {
    "producto": "Nucleo de datos P0.2",
    "generado_por": "scripts/p0_2_core_normaliza.py",
    "fuente": "data/raw/core y data/raw/pilot (originales sin modificar)",
    "periodo_anual": f"{YEARS[0]}-{YEARS[-1]}",
    "variables": {
        name: {
            "definicion": definition,
            "unidad": unit,
            "fichero_origen": source_file,
            "codigo_origen": source_code,
            "origen": origin,
            "primer_anio": min(annual[name]) if annual[name] else None,
            "ultimo_anio": max(annual[name]) if annual[name] else None,
        }
        for name, (definition, unit, source_file, source_code, origin) in META.items()
    },
}
(OUT / "core_metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")

# ---------------------------------------------------------------------------
# Validacion
# ---------------------------------------------------------------------------
checks: list[dict[str, Any]] = []


def check(name: str, passed: bool, detail: Any) -> None:
    checks.append({"check": name, "passed": bool(passed), "detail": detail})


gdp25 = annual["gdp_nominal_meur"].get(2025)
check("gdp_nominal_2025_coincide_baseline", gdp25 is not None and abs(gdp25 - 1690012) < 1.0, {"valor": gdp25, "baseline": 1690012})

pop26 = annual["population_jan"].get(2026)
check("population_2026_dentro_0_5pct_del_censo", pop26 is not None and abs(pop26 - 49618622) / 49618622 < 0.005, {"valor": pop26, "baseline_censo": 49618622, "dif_rel_pct": None if pop26 is None else round((pop26 / 49618622 - 1) * 100, 4)})

ecp_hh = last_of(ine_quarterly(CORE / "ine" / "ine_ECP355533_hogares_trimestral.json"))
check("hogares_ecp_ultimo_coincide_baseline", ecp_hh is not None and ecp_hh["year"] == 2026 and ecp_hh["quarter"] == 4 and abs(ecp_hh["value"] - 19953529) < 1.0, {"ultimo": ecp_hh})

census = ine_annual(CORE / "ine" / "ine_CENSO1527219_viviendas_censo_2011.json").get(2011)
check("censo_viviendas_2011", census == 25218536, {"valor": census})

total25 = annual["population_total_pjan"].get(2025)
parts25 = sum(annual[k].get(2025, 0.0) for k in ["population_0_14", "population_15_64", "population_65_plus"])
check("grupos_edad_suman_poblacion_total_2025", total25 is not None and abs(parts25 - total25) / total25 < 1e-6, {"total": total25, "suma_grupos": parts25, "diferencia": None if total25 is None else parts25 - total25})

rate_der = annual["unemployment_rate_derived_pct"].get(2025)
rate_of = annual["unemployment_rate_official_pct"].get(2025)
check("tasa_desempleo_derivada_coincide_con_oficial", rate_der is not None and rate_of is not None and abs(rate_der - rate_of) < 0.1, {"derivada_15_74": rate_der, "oficial_15_74": rate_of, "diferencia_pp": None if rate_der is None or rate_of is None else round(rate_der - rate_of, 4), "nota": "La tasa oficial se publica redondeada a un decimal; la derivada usa niveles sin redondear."})

resid = None
if all(annual[k].get(2025) is not None for k in ["gdp_nominal_meur", "final_consumption_nominal_meur", "gfcf_nominal_meur", "exports_nominal_meur", "imports_nominal_meur"]):
    resid = annual["gdp_nominal_meur"][2025] - (
        annual["final_consumption_nominal_meur"][2025]
        + annual["gfcf_nominal_meur"][2025]
        + annual["exports_nominal_meur"][2025]
        - annual["imports_nominal_meur"][2025]
    )
check("residuo_demanda_2025_menor_1pct_pib", resid is not None and abs(resid) / annual["gdp_nominal_meur"][2025] < 0.01, {"residuo_meur": resid, "residuo_pct_pib": None if resid is None else round(100 * resid / annual["gdp_nominal_meur"][2025], 4), "nota": "Incluye variacion de existencias; no es un error contable."})

coverage = {
    name: {"primer_anio": min(series), "ultimo_anio": max(series), "n": len(series)}
    for name, series in annual.items()
}
check("cobertura_anual_completa_1995_2025", all(coverage[c]["primer_anio"] <= 1995 for c in ["gdp_nominal_meur", "gdp_real_meur_clv20", "gov_revenue_meur", "gov_debt_meur"]), coverage)

report = {
    "producto": "Validacion del nucleo P0.2",
    "fecha": "2026-11-28",
    "checks": checks,
    "resultado": "superada" if all(c["passed"] for c in checks) else "revisar",
    "cobertura": coverage,
}
(OUT / "validation_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

print(f"Filas anuales: {len(YEARS)} | variables: {len(columns)}")
print(f"Filas trimestrales: {len(quarterly_rows)}")
for c in checks:
    print(f"[{'OK ' if c['passed'] else 'REV'}] {c['check']}: {c['detail']}")
print(f"Resultado: {report['resultado']}")
