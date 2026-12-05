"""Bloque demografico y laboral: poblacion -> activos y horas.

Todo lo que produce es EXOGENO al ano economico: no usa PIB, paro ni ningun
resultado del motor, asi que no puede crear ciclos. El motor sigue calculando el
paro con la misma ley de Okun y los ocupados como activos x (1 - paro).

  poblacion[s,g,t]  media de los 1 de enero de t y t+1 (observado o proyeccion oficial)
  M[t]  = sum tasa[s,g,t] * poblacion[s,g,t]          s = sexo, g = quinquenio 15-74
  LF[t] = LF_observado_2025 * M[t] / M[2025]          (las tasas actuan como indice)
  h[t]  = h_observado_2025 * (1 + crecimiento/100) ** anios desde el inicio

Las tasas de actividad y las horas futuras son SUPUESTOS propios. Solo la
poblacion es proyeccion oficial.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType

from nucleo_contable.init_state import BASE_YEAR, ROOT, load_panel, normalised_sha256
from nucleo_contable.schema import MissingValueError, ReferenceDataError, ValidationError, require_number

DATASET = Path("data/processed/demografia_v1")
LAST_YEAR = 2047  # necesita la poblacion a 1-1-2048
SEXES = ("M", "F")
GROUPS = tuple(f"Y{a}-{a + 4}" for a in range(15, 75, 5))
OPEN_AGE = 100
AGE_BANDS: Mapping[str, tuple[int, int]] = MappingProxyType({
    "total": (0, OPEN_AGE), "0_14": (0, 14), "15_64": (15, 64), "20_64": (20, 64), "15_74": (15, 74),
    "55_74": (55, 74), "65_mas": (65, OPEN_AGE), "80_mas": (80, OPEN_AGE)})
INE_VARIANTS = ("central", "fecundidad_alta", "fecundidad_baja", "migracion_alta", "migracion_baja",
                "migracion_nula", "fecundidad_migracion_altas", "fecundidad_migracion_bajas")
#: Escenario de poblacion -> (serie, escenario dentro del fichero).
POPULATION_SCENARIOS: Mapping[str, tuple[str, str]] = MappingProxyType({
    **{name: ("proyeccion_ine_2026", name) for name in INE_VARIANTS},
    "eurostat": ("proyeccion_eurostat_2025", "linea_base")})


def _read(root: Path, name: str, manifest: Mapping) -> list[dict[str, str]]:
    data = (root / DATASET / name).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != manifest["ficheros_sha256"][name]:
        raise ReferenceDataError(f"{name} no coincide con el manifiesto de demografia_v1")
    return list(csv.DictReader(io.StringIO(data.decode("utf-8"))))


@dataclass(frozen=True)
class DemographicData:
    #: (serie, escenario, anio a 1 de enero, sexo, edad) -> personas
    population: Mapping[tuple, float]
    #: (anio, sexo, grupo) -> fila EPA
    survey: Mapping[tuple, Mapping[str, str]]
    #: anio -> fila de Contabilidad Nacional
    hours: Mapping[int, Mapping[str, str]]
    manifest: Mapping

    def people(self, scenario: str, january_year: int, sex: str, age: int) -> float:
        """Observado hasta 2025; desde 2026, la proyeccion elegida."""
        if january_year <= BASE_YEAR:
            key = ("observado_demo_pjan", "", january_year, sex, age)
        else:
            key = (*POPULATION_SCENARIOS[scenario], january_year, sex, age)
        if key not in self.population:
            raise MissingValueError(f"poblacion sin dato: {key}")
        return self.population[key]

    def annual_average(self, scenario: str, year: int, sexes, ages) -> float:
        """Media de dos 1 de enero, en personas."""
        return 0.5 * sum(self.people(scenario, y, s, a) for y in (year, year + 1) for s in sexes for a in ages)

    def activity_rate(self, year: int, sex: str, group: str) -> float:
        text = self.survey.get((year, sex, group), {}).get("tasa_actividad_pct", "")
        if not text:
            raise MissingValueError(f"tasa de actividad sin dato: {year} {sex} {group}")
        return float(text)


@lru_cache(maxsize=4)
def load_demography(root: Path = ROOT) -> DemographicData:
    manifest = json.loads((root / DATASET / "manifest.json").read_text(encoding="utf-8"))
    population = {
        (r["serie"], r["escenario"], int(r["anio_1_enero"]), r["sexo"], int(r["edad"])): float(r["personas"])
        for r in _read(root, "population.csv", manifest)}
    survey = {(int(r["anio"]), r["sexo"], r["grupo"]): MappingProxyType(r)
              for r in _read(root, "labour_force_survey.csv", manifest)}
    hours = {int(r["anio"]): MappingProxyType(r) for r in _read(root, "hours_national_accounts.csv", manifest)}
    return DemographicData(MappingProxyType(population), MappingProxyType(survey), MappingProxyType(hours),
                           MappingProxyType(manifest))


# --- supuestos --------------------------------------------------------------------
@dataclass(frozen=True)
class ParticipationChange:
    """+delta_pp sobre la tasa base, en rampa lineal: 0 antes de `start_year`, completo en `end_year`."""

    sexes: tuple[str, ...]
    ages: tuple[str, ...]
    delta_pp: float
    start_year: int
    end_year: int

    def __post_init__(self) -> None:
        if not self.sexes or set(self.sexes) - set(SEXES):
            raise ValidationError(f"sexos no validos: {self.sexes}")
        if not self.ages or set(self.ages) - set(GROUPS):
            raise ValidationError(f"grupos de edad no validos: {self.ages}")
        require_number(self.delta_pp, "participacion.delta_pp")
        if not BASE_YEAR < self.start_year <= self.end_year:
            raise ValidationError("la trayectoria de actividad exige 2025 < start_year <= end_year")

    def at(self, year: int) -> float:
        steps = self.end_year - self.start_year + 1
        return self.delta_pp * min(1.0, max(0.0, (year - self.start_year + 1) / steps))


#: Grupos cuyo comportamiento cambia con la edad efectiva de jubilacion.
SHIFTED_GROUPS = ("Y60-64", "Y65-69", "Y70-74")
MAX_SHIFT_YEARS = 3.0


@dataclass(frozen=True)
class RetirementShift:
    """Desplazamiento de la edad EFECTIVA de jubilacion, en anios, con rampa lineal. SUPUESTO."""

    years: float  # positivo = jubilacion mas tardia
    start_year: int
    end_year: int

    def __post_init__(self) -> None:
        if abs(require_number(self.years, "jubilacion.desplazamiento")) > MAX_SHIFT_YEARS:
            raise ValidationError(f"desplazamiento de la jubilacion fuera de +-{MAX_SHIFT_YEARS} anios")
        if not BASE_YEAR + 1 < self.start_year <= self.end_year:
            raise ValidationError("la edad de jubilacion exige 2026 < start_year <= end_year")

    def at(self, year: int) -> float:
        steps = self.end_year - self.start_year + 1
        return self.years * min(1.0, max(0.0, (year - self.start_year + 1) / steps))


def shift_profile(values: Mapping, years: float, order: tuple[str, ...]) -> dict:
    """Desplaza un perfil por quinquenios: a los 60-74 les aplica parte del tramo vecino.

    Con retraso, cada grupo se acerca al inmediatamente mas joven en years/5; con
    adelanto, al inmediatamente mayor (si el perfil no lo tiene, no cambia). Es una
    interpolacion entre grupos, no un calculo por cohortes.
    """
    result = dict(values)
    for group in SHIFTED_GROUPS:
        position = order.index(group) + (-1 if years >= 0 else 1)
        if position < len(order):
            result[group] = values[group] + abs(years) / 5.0 * (values[order[position]] - values[group])
    return result


@dataclass(frozen=True)
class LabourAssumptions:
    basis: str
    population_scenario: str = "central"
    #: Anios EPA observados cuya media da la tasa base (continuidad).
    base_years: tuple[int, ...] = (BASE_YEAR,)
    participation: tuple[ParticipationChange, ...] = ()
    hours_growth_pct: float = 0.0
    #: Si se declara, el crecimiento de horas es la media observada entre esos dos anios.
    hours_trend_years: tuple[int, int] | None = None
    hours_start_year: int = BASE_YEAR + 1
    #: None = la demanda exterior del escenario no cambia. Si se declara g (fraccion),
    #: la demanda exterior crece como (1+g efectivo) x activos x horas. Supuesto tecnico.
    foreign_demand_efficiency_growth: float | None = None
    #: Lo fija el bloque de pensiones para que jubilacion y actividad sean coherentes.
    retirement: RetirementShift | None = None

    def __post_init__(self) -> None:
        if not self.basis.strip():
            raise ValidationError("bloque laboral: falta la justificacion")
        if self.population_scenario not in POPULATION_SCENARIOS:
            raise ValidationError(f"escenario de poblacion desconocido: {self.population_scenario!r}")
        if not self.base_years or any(y > BASE_YEAR for y in self.base_years):
            raise ValidationError("los anios base de actividad deben ser observados (<= 2025)")
        require_number(self.hours_growth_pct, "horas.crecimiento")
        if self.hours_trend_years is not None and self.hours_growth_pct != 0.0:
            raise ValidationError("horas: declara una tendencia observada O una tasa, no ambas")
        if self.hours_start_year <= BASE_YEAR:
            raise ValidationError("las horas observadas hasta 2025 no se modifican")


def assumptions_from_dict(item: Mapping) -> LabourAssumptions:
    if "basis" not in item:
        raise MissingValueError("bloque laboral: falta 'basis'")
    known = {"basis", "population_scenario", "participation", "hours", "foreign_demand"}
    if set(item) - known:
        raise ValidationError(f"bloque laboral: claves desconocidas {sorted(set(item) - known)}")
    participation = item.get("participation", {})
    hours = item.get("hours", {})
    foreign = item.get("foreign_demand")
    trend = hours.get("trend_years")
    return LabourAssumptions(
        basis=item["basis"], population_scenario=item.get("population_scenario", "central"),
        base_years=tuple(participation.get("base_years", (BASE_YEAR,))),
        participation=tuple(ParticipationChange(
            tuple(c["sexes"]), tuple(c["ages"]), c["delta_pp"], c["start_year"], c["end_year"])
            for c in participation.get("changes", ())),
        hours_growth_pct=hours.get("annual_growth_pct", 0.0),
        hours_trend_years=None if trend is None else (trend[0], trend[1]),
        hours_start_year=hours.get("start_year", BASE_YEAR + 1),
        foreign_demand_efficiency_growth=None if foreign is None else require_number(
            foreign["efficiency_growth"], "demanda_exterior.efficiency_growth"))


# --- construccion -----------------------------------------------------------------
@dataclass(frozen=True)
class LabourYear:
    year: int
    population: Mapping[str, float]  # miles, media anual, por tramo de AGE_BANDS
    activity_rate_pct: Mapping[tuple[str, str], float]
    labour_force_ths: float  # antes del efecto del IRPF
    hours_per_worker: float
    #: Descomposicion logaritmica de LF frente a 2025: tamanio + composicion + participacion.
    log_size: float
    log_composition: float
    log_participation: float

    @property
    def aggregate_activity_rate_pct(self) -> float:
        """LF anclada / poblacion residente 15-74. NO es la tasa EPA (universos distintos)."""
        return 100.0 * self.labour_force_ths / self.population["15_74"]


@dataclass(frozen=True)
class LabourPath:
    assumptions: LabourAssumptions
    years: tuple[LabourYear, ...]  # 2025 .. LAST_YEAR
    anchor_factor: float  # LF observado / sum(tasa x poblacion residente) en 2025
    hours_growth_pct: float

    def year(self, year: int | str) -> LabourYear:
        index = int(year) - BASE_YEAR
        if not 0 <= index < len(self.years):
            raise MissingValueError(f"bloque laboral: sin datos para {year}")
        return self.years[index]


def hours_trend_pct(data: DemographicData, first: int, last: int) -> float:
    """Crecimiento medio anual observado de las horas por ocupado, en %."""
    if not first < last <= BASE_YEAR or first not in data.hours or last not in data.hours:
        raise ValidationError(f"tendencia de horas no disponible entre {first} y {last}")
    a, b = (float(data.hours[y]["horas_por_ocupado"]) for y in (first, last))
    return 100.0 * ((b / a) ** (1.0 / (last - first)) - 1.0)


def build_labour_path(assumptions: LabourAssumptions, root: Path = ROOT) -> LabourPath:
    data, panel = load_demography(root), load_panel(root)
    observed_lf = (panel.observation("employment_ths", BASE_YEAR).value
                   + panel.observation("unemployment_ths", BASE_YEAR).value)
    observed_hours = panel.observation("hours_per_worker", BASE_YEAR).value
    scenario = assumptions.population_scenario
    cells = [(s, g) for s in SEXES for g in GROUPS]
    base_rate = {(s, g): sum(data.activity_rate(y, s, g) for y in assumptions.base_years)
                 / len(assumptions.base_years) for s, g in cells}
    growth = (assumptions.hours_growth_pct if assumptions.hours_trend_years is None
              else hours_trend_pct(data, *assumptions.hours_trend_years))

    def rates(year: int) -> dict:
        result = dict(base_rate)
        for change in assumptions.participation:
            for s in change.sexes:
                for g in change.ages:
                    result[s, g] += change.at(year)
        if assumptions.retirement is not None:
            amount = assumptions.retirement.at(year)
            for s in SEXES:
                shifted = shift_profile({g: result[s, g] for g in GROUPS}, amount, GROUPS)
                result.update({(s, g): v for g, v in shifted.items()})
        for key, value in result.items():
            if not 0.0 <= value <= 100.0:
                raise ValidationError(f"{year} {key}: tasa de actividad {value:.1f} % fuera de 0-100 (no se recorta)")
        return result

    def group_people(year: int) -> dict:
        result = {}
        for s, g in cells:
            low, high = (int(x) for x in g[1:].split("-"))
            result[s, g] = data.annual_average(scenario, year, (s,), range(low, high + 1))
        return result

    years, reference = [], None
    for year in range(BASE_YEAR, LAST_YEAR + 1):
        people, rate = group_people(year), rates(year)
        model = sum(rate[c] * people[c] / 100.0 for c in cells)
        at_base_rates = sum(base_rate[c] * people[c] / 100.0 for c in cells)
        total = sum(people.values())
        if reference is None:  # 2025: sin cambios de participacion por construccion
            reference = (model, total)
        model_25, total_25 = reference
        hours = observed_hours * (1.0 + growth / 100.0) ** max(0, year - assumptions.hours_start_year + 1)
        bands = {name: data.annual_average(scenario, year, SEXES, range(low, high + 1)) / 1000.0
                 for name, (low, high) in AGE_BANDS.items()}
        years.append(LabourYear(
            year=year, population=MappingProxyType(bands), activity_rate_pct=MappingProxyType(rate),
            labour_force_ths=observed_lf * (model / model_25), hours_per_worker=hours,
            log_size=math.log(total / total_25),
            log_composition=math.log((at_base_rates / total) / (model_25 / total_25)),
            log_participation=math.log(model / at_base_rates)))
    return LabourPath(assumptions, tuple(years), observed_lf / (reference[0] / 1000.0), growth)


def exogenous_series_items(path: LabourPath, root: Path = ROOT) -> dict[str, dict]:
    """Series para el motor, 2026..LAST_YEAR, en el formato de los ficheros de escenario."""
    data = load_demography(root)
    a = path.assumptions
    later = path.years[1:]
    if a.population_scenario == "eurostat":
        origin = data.manifest["series"]["population.csv"]["proyeccion_eurostat_2025"]
    else:
        index = 0 if a.population_scenario == "central" else 1
        origin = data.manifest["series"]["population.csv"]["proyeccion_ine_2026"][index]
    items = {
        "labour_force_ths": {
            "type": "supuesto", "rule": "values", "values": [y.labour_force_ths for y in later],
            "basis": "CALCULO PROPIO, no es una proyeccion oficial de activos: poblacion proyectada "
                     f"({a.population_scenario}) x tasas EPA de {list(a.base_years)} mas los cambios declarados, "
                     "anclado a los activos observados en 2025. " + a.basis},
        "hours_per_worker": {
            "type": "supuesto", "rule": "values", "values": [y.hours_per_worker for y in later],
            "basis": f"Horas observadas 2025 con {path.hours_growth_pct:.4f} % anual desde {a.hours_start_year}. "
                     + a.basis},
        "population_ths": {
            "type": "proyeccion_oficial", "rule": "values", "values": [y.population["total"] for y in later],
            "basis": f"Media de dos 1 de enero de la proyeccion oficial ({a.population_scenario}).",
            "source": {k: origin[k] for k in ("organismo", "url", "fecha_publicacion")}},
    }
    if a.foreign_demand_efficiency_growth is not None:
        efficiency = math.exp(a.foreign_demand_efficiency_growth)
        items["foreign_demand_growth_pct"] = {
            "type": "supuesto", "rule": "values",
            "values": [100.0 * (efficiency * (now.labour_force_ths * now.hours_per_worker)
                                / (before.labour_force_ths * before.hours_per_worker) - 1.0)
                       for before, now in zip(path.years, later)],
            "basis": "SUPUESTO TECNICO para aislar la oferta: la demanda exterior acompania a activos x horas "
                     f"mas una eficiencia de {a.foreign_demand_efficiency_growth}. La demanda exterior real "
                     "no depende de la demografia de Espana. " + a.basis}
    return items


def data_fingerprint(root: Path = ROOT) -> dict[str, str]:
    names = ("manifest.json", "population.csv", "labour_force_survey.csv", "hours_national_accounts.csv")
    return {(DATASET / n).as_posix(): normalised_sha256(root / DATASET / n) for n in names}


# --- indicadores de una trayectoria ----------------------------------------------
#: (columna, unidad, naturaleza). Se escriben aparte: no cambian results.csv.
LABOUR_COLUMNS: tuple[tuple[str, str, str], ...] = (
    ("poblacion_total_miles", "miles, media anual", "proyeccion oficial (2025: observado y proyeccion)"),
    ("poblacion_0_14_miles", "miles", "proyeccion oficial"),
    ("poblacion_15_64_miles", "miles (edad de trabajar)", "proyeccion oficial"),
    ("poblacion_20_64_miles", "miles", "proyeccion oficial"),
    ("poblacion_15_74_miles", "miles (potencialmente activa en el modelo)", "proyeccion oficial"),
    ("poblacion_65_mas_miles", "miles", "proyeccion oficial"),
    ("poblacion_80_mas_miles", "miles", "proyeccion oficial"),
    ("peso_55_74_en_15_74_pct", "%", "derivado de proyeccion oficial"),
    ("dependencia_mayores_pct", "65+ / 15-64, %", "derivado de proyeccion oficial"),
    ("dependencia_total_pct", "(0-14 y 65+) / 15-64, %", "derivado de proyeccion oficial"),
    ("tasa_actividad_modelo_15_74_pct", "activos / residentes 15-74, % (no es la tasa EPA)", "simulado"),
    ("activos_vs_2025_tamanio_log100", "100 x log", "derivado: tamanio de la poblacion 15-74"),
    ("activos_vs_2025_composicion_log100", "100 x log", "derivado: estructura por sexo y edad"),
    ("activos_vs_2025_participacion_log100", "100 x log", "derivado: supuesto de actividad"),
    ("activos_exogenos_miles", "miles, antes del IRPF", "supuesto"),
    ("activos_miles", "miles", "simulado"),
    ("ocupados_miles", "miles (EPA)", "simulado"),
    ("parados_miles", "miles", "simulado"),
    ("paro_pct", "% de activos", "simulado"),
    ("horas_por_ocupado", "horas/anio (Contabilidad Nacional)", "supuesto"),
    ("horas_totales_modelo_millones", "ocupados EPA x horas CN, millones", "simulado"),
    ("horas_totales_base_cn_millones", "indice anclado a horas CN observadas 2025, millones", "simulado"),
    ("horas_potenciales_millones", "activos x (1-u_n) x horas", "simulado"),
    ("crecimiento_potencial_log100", "100 x diferencia log", "simulado"),
    ("aportacion_eficiencia_log100", "g_A y shocks de productividad", "simulado"),
    ("aportacion_activos_log100", "100 x diferencia log", "simulado"),
    ("aportacion_horas_log100", "100 x diferencia log", "simulado"),
    ("aportacion_capital_log100", "100 x diferencia log", "simulado"),
    ("pib_por_habitante_eur_2025", "EUR de 2025", "simulado"),
    ("pib_por_persona_15_64_eur_2025", "EUR de 2025", "simulado"),
)


def labour_table(trajectory, path: LabourPath, root: Path = ROOT) -> list[dict[str, float | str | None]]:
    """Filas anuales (2025 = estado inicial) con la demografia y el trabajo de una trayectoria."""
    observed = load_demography(root).hours[BASE_YEAR]
    start, u_n = trajectory.initial_state, trajectory.parameters["u_n"]
    base_hours = start.employment_ths * start.hours_per_worker
    states = [("2025", start, None), *((r.period, r.state, r) for r in trajectory.records)]
    rows, previous = [], None
    for period, state, record in states:
        item = path.year(period)
        people = item.population
        potential_hours = state.labour_force_ths * (1.0 - u_n / 100.0) * state.hours_per_worker
        total_hours = state.employment_ths * state.hours_per_worker
        if previous is None:
            growth = efficiency = activity = hours = capital = None
        else:
            growth = 100.0 * math.log(state.potential / previous.potential)
            efficiency = 100.0 * (state.log_efficiency - previous.log_efficiency)
            activity = 100.0 * math.log(state.labour_force_ths / previous.labour_force_ths)
            hours = 100.0 * math.log(state.hours_per_worker / previous.hours_per_worker)
            capital = growth - efficiency - activity - hours
        row = {
            "periodo": period,
            **{f"poblacion_{b}_miles": people[b]
               for b in ("total", "0_14", "15_64", "20_64", "15_74", "65_mas", "80_mas")},
            "peso_55_74_en_15_74_pct": 100.0 * people["55_74"] / people["15_74"],
            "dependencia_mayores_pct": 100.0 * people["65_mas"] / people["15_64"],
            "dependencia_total_pct": 100.0 * (people["65_mas"] + people["0_14"]) / people["15_64"],
            "tasa_actividad_modelo_15_74_pct": 100.0 * state.labour_force_ths / people["15_74"],
            "activos_vs_2025_tamanio_log100": 100.0 * item.log_size,
            "activos_vs_2025_composicion_log100": 100.0 * item.log_composition,
            "activos_vs_2025_participacion_log100": 100.0 * item.log_participation,
            "activos_exogenos_miles": item.labour_force_ths if record is None else record.exogenous.labour_force_ths,
            "activos_miles": state.labour_force_ths,
            "ocupados_miles": state.employment_ths,
            "parados_miles": state.labour_force_ths - state.employment_ths,
            "paro_pct": state.unemployment_pct,
            "horas_por_ocupado": state.hours_per_worker,
            "horas_totales_modelo_millones": total_hours / 1000.0,
            "horas_totales_base_cn_millones": float(observed["horas_totales_miles"]) / 1000.0
            * total_hours / base_hours,
            "horas_potenciales_millones": potential_hours / 1000.0,
            "crecimiento_potencial_log100": growth,
            "aportacion_eficiencia_log100": efficiency,
            "aportacion_activos_log100": activity,
            "aportacion_horas_log100": hours,
            "aportacion_capital_log100": capital,
            "pib_por_habitante_eur_2025": state.gdp * 1000.0 / people["total"],
            "pib_por_persona_15_64_eur_2025": state.gdp * 1000.0 / people["15_64"],
        }
        rows.append(row)
        previous = state
    return rows


def labour_csv(rows: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["periodo", "variable", "valor", "unidad", "naturaleza"])
    for row in rows:
        for name, unit, nature in LABOUR_COLUMNS:
            value = row[name]
            writer.writerow([row["periodo"], name, "" if value is None else format(value, ".10g"), unit,
                             nature])
    return buffer.getvalue()
