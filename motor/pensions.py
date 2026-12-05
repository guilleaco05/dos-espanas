"""Pensiones publicas: numero, pension media, gasto y saldo frente a cotizaciones.

Tres bloques: contributivas de la Seguridad Social, Clases Pasivas y no
contributivas. Ninguno procede de COFOG.

  numero[b,t]  = numero observado 2025 x M[b,t] / M[b,2025]
  M[b,t]       = sum cobertura[s,g] x poblacion[s,g,t]     (cobertura = perfil por edad)
  indice[t]    = indice[t-1] x (1 + revalorizacion[t]) x (1 + efecto composicion[t])
  gasto[b,t]   = gasto 2025 x volumen[b,t] x indice[t]     (no contributivas: sin composicion)

La revalorizacion de t usa la inflacion de consumo de t-1, asi que el gasto en
pensiones esta predeterminado: no depende del PIB del propio anio.

DOBLE CONTABILIZACION: las pensiones ya estan dentro de las prestaciones
(D62PAY) del nucleo contable. Aqui se SEPARAN, no se suman:
  prestaciones[t] = pensiones[t] + resto[t]
con resto[t] = formula anterior de prestaciones - (pensiones 2025 / Y*2025) x Pd x Y*.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType

from nucleo_contable.init_state import BASE_YEAR, ROOT, normalised_sha256
from nucleo_contable.schema import MissingValueError, ReferenceDataError, ValidationError, require_number

from . import cohorts as coh
from . import widowhood as wid
from .cohorts import CohortAccounts, CohortAssumptions, CohortPlan, cohort_assumptions_from_dict
from .demography import (
    LAST_YEAR,
    SEXES,
    LabourAssumptions,
    RetirementShift,
    load_demography,
    shift_profile,
)

DATASET = Path("data/processed/pensiones_v1")
CLASSES = ("jubilacion", "incapacidad", "viudedad", "orfandad", "familiares")
BLOCKS = ("contributivas_ss", "clases_pasivas", "no_contributivas")
#: Grupos del perfil de la Seguridad Social: quinquenios hasta 80-84 y 85 y mas.
PROFILE_GROUPS = tuple(f"Y{a}-{a + 4}" for a in range(0, 85, 5)) + ("Y_GE85",)
PROFILE_DATE_WEIGHT = 0.75  # 1-10-2026 entre el 1-1-2026 y el 1-1-2027


def _ages(group: str) -> range:
    if group == "Y_GE85":
        return range(85, 101)
    low, high = (int(x) for x in group[1:].split("-"))
    return range(low, high + 1)


@dataclass(frozen=True)
class PensionData:
    base: Mapping
    #: (clase, sexo, grupo) -> pensiones a 1-10-2026
    profile: Mapping[tuple[str, str, str], float]
    composition_samples: tuple[Mapping[str, str], ...]
    ageing_report: Mapping[tuple[str, int], float]
    airef: Mapping[tuple[str, int], float]
    manifest: Mapping
    #: (clase, sexo, grupo) -> pension media mensual a 1-10-2026
    profile_means: Mapping[tuple[str, str, str], float] = MappingProxyType({})

    @property
    def estimated_composition_pct(self) -> float:
        """Media simple de las muestras intranuales (estimacion descriptiva, no causal)."""
        values = [float(r["efecto_composicion_anualizado_pct"]) for r in self.composition_samples]
        return sum(values) / len(values)


@lru_cache(maxsize=4)
def load_pension_data(root: Path = ROOT) -> PensionData:
    manifest = json.loads((root / DATASET / "manifest.json").read_text(encoding="utf-8"))

    def read(name: str) -> str:
        path = root / DATASET / name
        if normalised_sha256(path) != manifest["ficheros_sha256"][name]:
            raise ReferenceDataError(f"{name} no coincide con el manifiesto de pensiones_v1")
        return path.read_text(encoding="utf-8")

    def table(name: str) -> list[dict[str, str]]:
        return list(csv.DictReader(io.StringIO(read(name))))

    profile = {(r["clase"], r["sexo"], r["grupo"]): float(r["pensiones"])
               for r in table("age_profile_2026_10.csv") if r["grupo"] != "no_consta"}

    means = {(r["clase"], r["sexo"], r["grupo"]): float(r["pension_media_eur_mes"])
             for r in table("age_profile_2026_10.csv")
             if r["grupo"] != "no_consta" and r["pension_media_eur_mes"]}

    def points(name: str) -> Mapping:
        return MappingProxyType({(r["indicador"], int(r["anio"])): float(r["valor"]) for r in table(name)})

    return PensionData(
        base=json.loads(read("base_2025.json")), profile=MappingProxyType(profile),
        composition_samples=tuple(table("composition_samples.csv")),
        ageing_report=points("ageing_report_2024_es.csv"), airef=points("airef_2025.csv"),
        manifest=MappingProxyType(manifest), profile_means=MappingProxyType(means))


# --- supuestos --------------------------------------------------------------------
@dataclass(frozen=True)
class PensionAssumptions:
    """Todos los valores son SUPUESTOS salvo el efecto composicion inicial por defecto."""

    basis: str
    #: Efecto composicion (la pension media crece mas que la revalorizacion), % anual.
    #: None = estimacion descriptiva de las muestras observadas.
    composition_start_pct: float | None = None
    composition_long_run_pct: float = 0.6
    composition_convergence_year: int = 2036  # desde este anio vale el de largo plazo
    #: Revalorizacion = inflacion de consumo de t-1 + extra, con suelo. O una tasa fija.
    revaluation_extra_pp: float = 0.0
    revaluation_fixed_pct: float | None = None
    revaluation_floor_pct: float = 0.0
    #: Variacion anual de las tasas de cobertura de jubilacion (contributivas) desde 2027, en %.
    retirement_coverage_change_pct: float = 0.0
    passive_coverage_change_pct: float = 0.0
    non_contributive_coverage_change_pct: float = 0.0
    retirement_age: RetirementShift | None = None
    #: Si la edad efectiva se retrasa, la actividad de 60-74 se desplaza en coherencia.
    retirement_age_moves_activity: bool = True
    #: Mecanismo de cohortes. None = pension media agregada (efecto composicion).
    cohorts: CohortAssumptions | None = None

    def __post_init__(self) -> None:
        if not self.basis.strip():
            raise ValidationError("bloque de pensiones: falta la justificacion")
        for name in ("composition_long_run_pct", "revaluation_extra_pp", "revaluation_floor_pct",
                     "retirement_coverage_change_pct", "passive_coverage_change_pct",
                     "non_contributive_coverage_change_pct"):
            require_number(getattr(self, name), f"pensiones.{name}")
        for name in ("composition_start_pct", "revaluation_fixed_pct"):
            if getattr(self, name) is not None:
                require_number(getattr(self, name), f"pensiones.{name}")
        if self.composition_convergence_year <= BASE_YEAR:
            raise ValidationError("la convergencia del efecto composicion debe ser posterior a 2025")

    def composition_pct(self, year: int, start: float) -> float:
        """Lineal desde `start` (2026) hasta el valor de largo plazo en el anio de convergencia."""
        span = self.composition_convergence_year - (BASE_YEAR + 1)
        weight = 1.0 if span <= 0 else min(1.0, max(0.0, (year - BASE_YEAR - 1) / span))
        return start + weight * (self.composition_long_run_pct - start)

    def revaluation_pct(self, previous_cpi_pct: float) -> float:
        if self.revaluation_fixed_pct is not None:
            return self.revaluation_fixed_pct
        return max(self.revaluation_floor_pct, previous_cpi_pct + self.revaluation_extra_pp)


def pension_assumptions_from_dict(item: Mapping) -> PensionAssumptions:
    if "basis" not in item:
        raise MissingValueError("bloque de pensiones: falta 'basis'")
    sections = {
        "composition": {"start_pct": "composition_start_pct", "long_run_pct": "composition_long_run_pct",
                        "convergence_year": "composition_convergence_year"},
        "revaluation": {"extra_pp": "revaluation_extra_pp", "fixed_pct": "revaluation_fixed_pct",
                        "floor_pct": "revaluation_floor_pct"},
        "coverage": {"retirement_change_pct": "retirement_coverage_change_pct",
                     "passive_change_pct": "passive_coverage_change_pct",
                     "non_contributive_change_pct": "non_contributive_coverage_change_pct"},
    }
    unknown = set(item) - {"basis", "retirement_age", "cohorts", *sections}
    if unknown:
        raise ValidationError(f"bloque de pensiones: claves desconocidas {sorted(unknown)}")
    values: dict = {"basis": item["basis"]}
    if "cohorts" in item:
        if "composition" in item:
            raise ValidationError("con cohortes no se admite 'composition': la pension media es endogena")
        values["cohorts"] = cohort_assumptions_from_dict(item["cohorts"])
    for section, names in sections.items():
        content = item.get(section, {})
        if set(content) - set(names):
            raise ValidationError(f"{section}: claves desconocidas {sorted(set(content) - set(names))}")
        values.update({names[k]: v for k, v in content.items()})
    age = item.get("retirement_age")
    if age is not None:
        values["retirement_age"] = RetirementShift(age["shift_years"], age["start_year"], age["end_year"])
        values["retirement_age_moves_activity"] = age.get("moves_activity", True)
    return PensionAssumptions(**values)


# --- proyeccion de volumenes (predeterminada) ------------------------------------
@dataclass(frozen=True)
class PensionYear:
    """Lo que el motor necesita del bloque en un anio. No depende de la economia."""

    year: int
    #: Gasto de cada bloque a pensiones medias de 2025 (M EUR): gasto 2025 x volumen.
    volume_meur: Mapping[str, float]
    pensions_count: Mapping[str, float]
    contributive_by_class: Mapping[str, float]
    contributive_pensioners: float
    composition_pct: float
    # Constantes de 2025 y supuestos de revalorizacion
    base_total_meur: float
    system_contributions_base_meur: float
    assumptions: PensionAssumptions
    #: Plan de cohortes y pension media contributiva de 2025 (M EUR por pension).
    cohort: CohortPlan | None = None
    base_contributive_mean_meur: float = 0.0


@dataclass(frozen=True)
class PensionPlan:
    assumptions: PensionAssumptions
    composition_start_pct: float
    years: tuple[PensionYear, ...]  # 2025 .. LAST_YEAR
    cohorts: CohortPlan | None = None

    def year(self, year: int | str) -> PensionYear:
        index = int(year) - BASE_YEAR
        if not 0 <= index < len(self.years):
            raise MissingValueError(f"pensiones: sin datos para {year}")
        return self.years[index]


def coverage_rates(data: PensionData, root: Path = ROOT) -> dict[tuple[str, str, str], float]:
    """Pensiones por habitante a 1-10-2026, siempre con la poblacion central (es calibracion)."""
    demography = load_demography(root)
    rates = {}
    for sex in SEXES:
        for group in PROFILE_GROUPS:
            people = sum((1 - PROFILE_DATE_WEIGHT) * demography.people("central", 2026, sex, a)
                         + PROFILE_DATE_WEIGHT * demography.people("central", 2027, sex, a) for a in _ages(group))
            for kind in CLASSES:
                rates[kind, sex, group] = data.profile.get((kind, sex, group), 0.0) / people
    return rates


def build_pension_plan(assumptions: PensionAssumptions, labour: LabourAssumptions,
                       root: Path = ROOT) -> PensionPlan:
    data, demography = load_pension_data(root), load_demography(root)
    base, rates = data.base, coverage_rates(data, root)
    scenario = labour.population_scenario
    start = (data.estimated_composition_pct if assumptions.composition_start_pct is None
             else assumptions.composition_start_pct)

    def measure(year: int) -> tuple[dict, float, float, float]:
        """(M por clase contributiva, personas 65+, 15-64, y indice de clases pasivas)."""
        people = {(s, g): demography.annual_average(scenario, year, (s,), _ages(g))
                  for s in SEXES for g in PROFILE_GROUPS}
        elapsed = max(0, year - BASE_YEAR - 1)  # 2026 es el anio puente: sin cambios
        shift = assumptions.retirement_age
        by_class, cells = {}, {}
        for kind in CLASSES:
            total = 0.0
            for s in SEXES:
                profile = {g: rates[kind, s, g] for g in PROFILE_GROUPS}
                if kind == "jubilacion" and shift is not None:
                    profile = shift_profile(profile, shift.at(year), PROFILE_GROUPS)
                total += sum(profile[g] * people[s, g] for g in PROFILE_GROUPS)
                for g in PROFILE_GROUPS:
                    cells[kind, s, g] = profile[g] * people[s, g]
                shapes[year, kind, s] = profile
            if kind == "jubilacion":
                coverage = (1.0 + assumptions.retirement_coverage_change_pct / 100.0) ** elapsed
                total *= coverage
                for key in [k for k in cells if k[0] == kind]:
                    cells[key] *= coverage
            by_class[kind] = total
        old = demography.annual_average(scenario, year, SEXES, range(65, 101))
        working = demography.annual_average(scenario, year, SEXES, range(15, 65))
        # Clases Pasivas: proporcion constante de la poblacion de 65 y mas, desplazada por la edad.
        passive = old
        if shift is not None:
            # Un anio de retraso retira del computo a la quinta parte de las personas de 65-69.
            passive = old - shift.at(year) / 5.0 * demography.annual_average(scenario, year, SEXES, range(65, 70))
        group_cells[year] = cells
        return by_class, old, working, passive

    shapes: dict = {}
    group_cells: dict = {}
    reference = measure(BASE_YEAR)
    payroll = base["nomina_mensual_dic_2025_por_clase_meur"]
    payroll_total = sum(payroll.values())
    counts_base = base["numero_contributivas_por_clase_dic_2025"]
    nc = base["no_contributivas"]
    spending = base["gasto_meur"]
    per_pensioner = base["pensiones_por_pensionista_dic_2025"]
    base_total = sum(spending.values())
    years = []
    for year in range(BASE_YEAR, LAST_YEAR + 1):
        by_class, old, working, passive = measure(year)
        elapsed = max(0, year - BASE_YEAR - 1)
        ratio = {k: by_class[k] / reference[0][k] for k in CLASSES}
        passive_ratio = passive / reference[3] * (1 + assumptions.passive_coverage_change_pct / 100) ** elapsed
        nc_growth = (1 + assumptions.non_contributive_coverage_change_pct / 100) ** elapsed
        nc_ret, nc_dis = old / reference[1] * nc_growth, working / reference[2] * nc_growth
        contributive_counts = {k: counts_base[k] * ratio[k] for k in CLASSES}
        contributive = sum(contributive_counts.values())
        years.append(PensionYear(
            year=year,
            volume_meur=MappingProxyType({
                # La composicion por clases pesa por su nomina: la jubilacion cobra mas que la orfandad.
                "contributivas_ss": spending["contributivas_ss"]
                * sum(payroll[k] / payroll_total * ratio[k] for k in CLASSES),
                "clases_pasivas": spending["clases_pasivas"] * passive_ratio,
                "no_contributivas": spending["no_contributivas"]
                * (nc["jubilacion"]["importe_meur"] * nc_ret + nc["incapacidad"]["importe_meur"] * nc_dis)
                / nc["importe_meur"]}),
            pensions_count=MappingProxyType({
                "contributivas_ss": contributive,
                "clases_pasivas": base["numero_pensiones"]["clases_pasivas"] * passive_ratio,
                "no_contributivas": nc["jubilacion"]["numero"] * nc_ret + nc["incapacidad"]["numero"] * nc_dis}),
            contributive_by_class=MappingProxyType(contributive_counts),
            contributive_pensioners=contributive / per_pensioner,
            composition_pct=0.0 if year == BASE_YEAR else assumptions.composition_pct(year, start),
            base_total_meur=base_total,
            system_contributions_base_meur=base["ejecucion_ss"]["cotizaciones_sistema_meur"],
            assumptions=assumptions))
    cohort_plan = None
    if assumptions.cohorts is not None:
        midpoints = [_ages(g)[0] + 2 for g in PROFILE_GROUPS]
        targets = {}
        for year in range(BASE_YEAR, LAST_YEAR + 1):
            target = [0.0] * coh.CELLS
            for k, kind in enumerate(CLASSES):
                scale = counts_base[kind] / reference[0][kind]
                for j, s in enumerate(SEXES):
                    rates_by_group = [shapes[year, kind, s][g] for g in PROFILE_GROUPS]
                    for g in PROFILE_GROUPS:
                        ages = _ages(g)
                        # Dentro del grupo: poblacion por edad x cobertura interpolada. El total no cambia.
                        weights = [coh.interpolate_rate(a, midpoints, rates_by_group)
                                   * demography.annual_average(scenario, year, (s,), (a,)) for a in ages]
                        counts = coh.spread_group(group_cells[year][kind, s, g] * scale, ages, weights)
                        for a, n in zip(ages, counts):
                            target[coh.cell(k, j, a)] = n
            targets[year] = target
        by_class_payroll = base["ejecucion_ss"]["pensiones_contributivas_por_clase_meur"]
        # Los complementos a minimos no vienen por clase: se reparten en proporcion.
        factor = spending["contributivas_ss"] / sum(by_class_payroll.values())
        potential = None
        if assumptions.cohorts.widowhood == "fallecimiento_conyuge":
            potential = _widow_potential(assumptions.cohorts, scenario, root)
        delay = {}
        if assumptions.retirement_age is not None:
            delay = {y: assumptions.retirement_age.at(y) for y in range(BASE_YEAR + 1, LAST_YEAR + 1)}
        cohort_plan = coh.build_cohort_plan(
            assumptions.cohorts, targets, data.profile_means, {g: _ages(g) for g in PROFILE_GROUPS},
            {k: by_class_payroll[k] * factor for k in CLASSES}, root, potential, delay)
    if cohort_plan is not None:
        mean = spending["contributivas_ss"] / years[0].pensions_count["contributivas_ss"]
        years = [_with_cohorts(y, cohort_plan, mean, per_pensioner) for y in years]
    return PensionPlan(assumptions, start, tuple(years), cohort_plan)


def _widow_potential(assumptions: CohortAssumptions, scenario: str, root: Path) -> dict:
    """Fallecidos casados por anio, trasladados a la edad y sexo de quien sobrevive."""
    demography, correction = load_demography(root), wid.load_correction_data(root)
    mortality = coh.load_cohort_data(root).mortality
    gap = (correction.age_gap_years if assumptions.widow_age_gap_years is None
           else assumptions.widow_age_gap_years)
    result = {}
    for year in range(BASE_YEAR, LAST_YEAR + 1):
        risk_year = max(year, BASE_YEAR + 1)  # la tabla proyectada del INE empieza en 2026

        def married_deaths(sex: str, age: int) -> float:
            return (demography.annual_average(scenario, year, (sex,), (age,))
                    * mortality[risk_year, sex, age] * correction.married_share[sex, age])

        result[year] = wid.survivor_potential(married_deaths, gap)
    return result


def _with_cohorts(item: PensionYear, plan: CohortPlan, base_mean: float, per_pensioner: float) -> PensionYear:
    """El numero de pensiones contributivas pasa a ser el de las cohortes."""
    counts = plan.base_counts if item.year == BASE_YEAR else plan.flows[item.year].counts
    by_class = {kind: sum(counts[i] for i in coh.block(k)) for k, kind in enumerate(CLASSES)}
    total = sum(by_class.values())
    return replace(
        item, cohort=plan, base_contributive_mean_meur=base_mean,
        contributive_by_class=MappingProxyType(by_class), contributive_pensioners=total / per_pensioner,
        pensions_count=MappingProxyType({**item.pensions_count, "contributivas_ss": total}))


# --- cuentas anuales (las llama el motor) ----------------------------------------
@dataclass(frozen=True)
class PensionAccounts:
    revaluation_pct: float
    composition_pct: float
    revaluation_index: float  # 1 en 2025
    average_index: float  # revalorizacion x composicion
    expenditure: Mapping[str, float]  # M EUR corrientes por bloque
    #: Detalle por cohortes. None = modelo de pension media agregada.
    cohort: CohortAccounts | None = None

    @property
    def total(self) -> float:
        return sum(self.expenditure.values())


def pension_accounts(item: PensionYear, *, previous_revaluation_index: float, previous_average_index: float,
                     previous_cpi_pct: float, plan: PensionPlan | None = None,
                     previous_means: Sequence[float] = (), history: tuple = ()) -> PensionAccounts:
    """Con cohortes (plan.cohorts), `previous_means` e `history` vienen del estado anterior."""
    revaluation = item.assumptions.revaluation_pct(previous_cpi_pct)
    revaluation_index = previous_revaluation_index * (1.0 + revaluation / 100.0)
    if item.cohort is not None:
        cohorts = item.cohort
        full_history = cohorts.data.history()
        full_history.update({BASE_YEAR + 1 + k: values for k, values in enumerate(history)})
        detail = coh.cohort_accounts(
            cohorts, item.year, previous_means=previous_means or cohorts.base_means, history=full_history,
            revaluation_pct=revaluation)
        # Indice de la pension media contributiva: lo que no es revalorizacion es endogeno.
        mean = detail.payroll / item.pensions_count["contributivas_ss"]
        average_index = mean / item.base_contributive_mean_meur
        composition = 100.0 * (average_index / (previous_average_index * (1.0 + revaluation / 100.0)) - 1.0)
        return PensionAccounts(
            revaluation, composition, revaluation_index, average_index,
            MappingProxyType({
                "contributivas_ss": detail.payroll,
                # Clases Pasivas no tiene cohortes: usa la pension media contributiva (como antes).
                "clases_pasivas": item.volume_meur["clases_pasivas"] * average_index,
                "no_contributivas": item.volume_meur["no_contributivas"] * revaluation_index}), detail)
    average_index = previous_average_index * (1.0 + revaluation / 100.0) * (1.0 + item.composition_pct / 100.0)
    return PensionAccounts(
        revaluation, item.composition_pct, revaluation_index, average_index,
        MappingProxyType({
            "contributivas_ss": item.volume_meur["contributivas_ss"] * average_index,
            "clases_pasivas": item.volume_meur["clases_pasivas"] * average_index,
            "no_contributivas": item.volume_meur["no_contributivas"] * revaluation_index}))


def data_fingerprint(root: Path = ROOT) -> dict[str, str]:
    names = ("manifest.json", "base_2025.json", "age_profile_2026_10.csv", "composition_samples.csv")
    return {(DATASET / n).as_posix(): normalised_sha256(root / DATASET / n) for n in names}


# --- indicadores de una trayectoria -----------------------------------------------
PENSION_COLUMNS: tuple[tuple[str, str, str], ...] = (
    ("pensiones_contributivas_ss", "numero de pensiones", "supuesto sobre proyeccion oficial de poblacion"),
    ("pensionistas_contributivos", "personas", "pensiones / ratio observada 2025"),
    *((f"pensiones_contributivas_{k}", "numero de pensiones", "supuesto") for k in CLASSES),
    ("pensiones_clases_pasivas", "numero de pensiones", "supuesto"),
    ("pensiones_no_contributivas", "numero de pensiones", "supuesto"),
    ("revalorizacion_pct", "%", "regla supuesta sobre inflacion simulada"),
    ("efecto_composicion_pct", "%", "supuesto (inicio estimado)"),
    ("gasto_contributivas_ss_meur", "M EUR", "simulado"),
    ("gasto_clases_pasivas_meur", "M EUR", "simulado"),
    ("gasto_no_contributivas_meur", "M EUR", "simulado"),
    ("gasto_pensiones_meur", "M EUR", "simulado"),
    ("gasto_pensiones_pct_pib", "% PIB", "simulado"),
    ("otras_prestaciones_meur", "M EUR (resto de D62)", "simulado"),
    ("prestaciones_totales_meur", "M EUR (D62)", "simulado"),
    ("pension_media_contributiva_eur_anio", "EUR por pension y anio", "simulado"),
    ("pension_media_real_vs_2025", "indice, deflactada con precios de consumo", "simulado"),
    ("pension_media_sobre_remuneracion_media", "% (no es la ratio de sustitucion)", "simulado"),
    ("cotizaciones_sistema_ss_meur", "M EUR",
     "simulado: 2025 observado x cotizaciones D61 con reglas 2025, mas medidas legisladas del sistema"),
    ("cotizaciones_medidas_sistema_meur", "M EUR", "simulado: incremento legislado sobre reglas 2025"),
    ("cotizaciones_d61_meur", "M EUR (todas las AAPP)", "simulado"),
    ("saldo_cotizaciones_menos_contributivas_meur", "M EUR (no es el saldo oficial de la SS)", "simulado"),
    ("saldo_cotizaciones_menos_contributivas_pct_pib", "% PIB", "simulado"),
)


def pension_table(trajectory, plan: PensionPlan, root: Path = ROOT) -> list[dict]:
    """Filas anuales; 2025 son las cifras observadas."""
    base = load_pension_data(root).base
    start = trajectory.initial_state
    rows = []

    def row(period, item, spending, revaluation, composition, nominal_gdp, d62, d61, contributions,
            price_level, pay_per_worker, measures=0.0):
        total = sum(spending.values())
        mean = spending["contributivas_ss"] * 1e6 / item.pensions_count["contributivas_ss"]
        return {
            "periodo": period,
            "pensiones_contributivas_ss": item.pensions_count["contributivas_ss"],
            "pensionistas_contributivos": item.contributive_pensioners,
            **{f"pensiones_contributivas_{k}": item.contributive_by_class[k] for k in CLASSES},
            "pensiones_clases_pasivas": item.pensions_count["clases_pasivas"],
            "pensiones_no_contributivas": item.pensions_count["no_contributivas"],
            "revalorizacion_pct": revaluation, "efecto_composicion_pct": composition,
            **{f"gasto_{b}_meur": spending[b] for b in BLOCKS},
            "gasto_pensiones_meur": total, "gasto_pensiones_pct_pib": 100.0 * total / nominal_gdp,
            "otras_prestaciones_meur": d62 - total, "prestaciones_totales_meur": d62,
            "pension_media_contributiva_eur_anio": mean,
            "pension_media_real_vs_2025": mean / price_level
            / (base["gasto_meur"]["contributivas_ss"] * 1e6 / base["numero_pensiones"]["contributivas_ss"]),
            "pension_media_sobre_remuneracion_media": 100.0 * mean / pay_per_worker,
            "cotizaciones_sistema_ss_meur": contributions, "cotizaciones_d61_meur": d61,
            "cotizaciones_medidas_sistema_meur": measures,
            "saldo_cotizaciones_menos_contributivas_meur": contributions - spending["contributivas_ss"],
            "saldo_cotizaciones_menos_contributivas_pct_pib":
                100.0 * (contributions - spending["contributivas_ss"]) / nominal_gdp,
        }

    first = plan.year(BASE_YEAR)
    reference_benefits = trajectory.reference_expenditure.social_benefits
    reference_contributions = trajectory.reference_revenue.social_contributions
    rows.append(row(str(BASE_YEAR), first, base["gasto_meur"], None, None, start.nominal_gdp,
                    reference_benefits, reference_contributions, first.system_contributions_base_meur, 1.0,
                    start.wage_eur))
    for record in trajectory.records:
        s, accounts = record.state, record.pensions
        # Las medidas no se escalan: se suma solo su parte de la Seguridad Social (sin SEPE, FOGASA ni FP).
        extra = record.contribution_measures
        system_extra, total_extra = (0.0, 0.0) if extra is None else (extra.system_meur, extra.total_meur)
        rows.append(row(
            record.period, plan.year(record.period), accounts.expenditure, accounts.revaluation_pct,
            accounts.composition_pct, s.nominal_gdp, record.expenditure.social_benefits,
            record.revenue.social_contributions,
            first.system_contributions_base_meur * (record.revenue.social_contributions - total_extra)
            / reference_contributions + system_extra,
            s.pd * s.vat_wedge * s.energy_wedge, s.wage_eur, system_extra))
    return rows


def pension_csv(rows: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["periodo", "variable", "valor", "unidad", "naturaleza"])
    for item in rows:
        for name, unit, nature in PENSION_COLUMNS:
            value = item[name]
            writer.writerow([item["periodo"], name, "" if value is None else format(value, ".10g"), unit,
                             "observado" if item["periodo"] == str(BASE_YEAR) else nature])
    return buffer.getvalue()
