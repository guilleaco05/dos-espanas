"""Pensiones contributivas por cohortes: permanencia, salidas y nuevas altas.

Una celda es (clase, sexo, edad de 0 a 100 y mas). Cada anio:

  salidas     fallecimientos = pensiones[a] x riesgo de muerte INE x factor de la clase
  permanencia las supervivientes cumplen un anio y conservan su pension
  traslados   incapacidad de 65 y mas que sobra respecto del perfil pasa a jubilacion
              con SU cuantia (no es una nueva jubilacion)
  otras bajas supervivientes que sobran respecto del perfil demografico
  altas       las que faltan hasta el perfil demografico

JUBILACION: el perfil demografico (cobertura por edad) solo fija las pensiones hasta
los 70 anios. Despues cada cohorte conserva las suyas y solo sale por fallecimiento:
asi las generaciones con carreras mas largas (sobre todo mujeres) no pierden la
pension al envejecer. En las demas clases el numero es el del modelo de cobertura.
La pension media sale de los flujos:

  nomina[t] = nomina que permanece x (1 + revalorizacion) x (1 + resto)
              + altas x pension inicial[t]

No es un modelo actuarial: no hay historiales individuales ni formula de calculo
por persona. La pension inicial es un indice sobre la observada en 2025.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType

from nucleo_contable.init_state import BASE_YEAR
from nucleo_contable.schema import ReferenceDataError, ValidationError, require_number

from .demography import ROOT, normalised_sha256
from .widowhood import load_correction_data

DATASET = Path("data/processed/cohortes_v1")
CLASSES = ("jubilacion", "incapacidad", "viudedad", "orfandad", "familiares")
SEXES = ("M", "F")
MAX_AGE = 100
AGES = MAX_AGE + 1
CELLS = len(CLASSES) * len(SEXES) * AGES
RETIREMENT, DISABILITY = CLASSES.index("jubilacion"), CLASSES.index("incapacidad")
WIDOWHOOD = CLASSES.index("viudedad")
#: cobertura: numero segun proporcion fija por edad (0.8.2). fallecimiento_conyuge: ver widowhood.py.
WIDOWHOOD_RULES = ("cobertura", "fallecimiento_conyuge")
#: intraanual: composicion enero-diciembre anualizada (0.8.2; omite parte de la subida de enero).
#: diciembre: de diciembre a diciembre con la ecuacion del propio modelo.
RESIDUAL_BASES = ("intraanual", "diciembre")
#: LGSS art. 210.1.b: 0,19 % de la base reguladora por mes cotizado de mas (12 meses).
LEGAL_ACCRUAL_POINTS_PER_YEAR = 12 * 0.19
#: LGSS art. 210.2.a: complemento por cada anio completo de demora sobre la edad ordinaria.
LEGAL_DELAY_BONUS_PCT = 4.0
#: Ultima edad con altas de jubilacion y con perfil de cobertura; despues, solo supervivencia.
RETIREMENT_ENTRY_MAX_AGE = 70
#: Desde esta edad la incapacidad que sobra se convierte en jubilacion (sin cambiar de cuantia).
TRANSFER_AGE = 65
#: Anios de bases que entran en la base reguladora y retardo de su actualizacion (LGSS art. 209).
BASE_YEARS = 25
INITIAL_PENSION_RULES = ("base_cotizacion", "salarios", "contenida", "precios")
#: Clases cuya mortalidad se escala para reproducir las bajas observadas en 2025.
CALIBRATED_EXITS = ("jubilacion", "incapacidad", "viudedad")


def cell(kind: int, sex: int, age: int) -> int:
    return (kind * len(SEXES) + sex) * AGES + age


def block(kind: int) -> range:
    return range(cell(kind, 0, 0), cell(kind, len(SEXES) - 1, MAX_AGE) + 1)


@dataclass(frozen=True)
class CohortData:
    #: (anio, sexo, edad) -> riesgo de muerte anual
    mortality: Mapping[tuple[int, str, int], float]
    #: (anio, movimiento, clase) -> (numero, pension media mensual)
    movements: Mapping[tuple[int, str, str], tuple[float, float]]
    stock: Mapping[tuple[int, str], tuple[float, float]]
    entries_by_sex: Mapping[tuple[str, str], tuple[float, float]]
    #: anio -> (remuneracion por ocupado en EUR, IAPC %)
    wages_prices: Mapping[int, tuple[float, float]]
    replacement_rate: Mapping[int, float]
    decomposition: tuple[Mapping[str, str], ...]
    manifest: Mapping

    @property
    def estimated_residual_pct(self) -> float:
        """Media de 2024-2025 del crecimiento extra que NO explican altas ni bajas."""
        values = [float(r["resto_no_explicado_pct"]) for r in self.decomposition if r["resto_no_explicado_pct"]]
        return sum(values) / len(values)

    def history(self) -> dict[int, tuple[float, float, float]]:
        """anio -> (salario por ocupado, precios, peso de base extra), con 2025 = (1, 1, 0)."""
        base_wage = self.wages_prices[BASE_YEAR][0]
        result, price = {}, 1.0
        for year in range(BASE_YEAR, min(self.wages_prices) - 1, -1):
            wage, inflation = self.wages_prices[year]
            result[year] = (wage / base_wage, price, 0.0)
            price /= 1.0 + inflation / 100.0
        return result


@lru_cache(maxsize=4)
def load_cohort_data(root: Path = ROOT) -> CohortData:
    manifest = json.loads((root / DATASET / "manifest.json").read_text(encoding="utf-8"))

    def table(name: str) -> list[dict[str, str]]:
        path = root / DATASET / name
        if normalised_sha256(path) != manifest["ficheros_sha256"][name]:
            raise ReferenceDataError(f"{name} no coincide con el manifiesto de cohortes_v1")
        return list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"))))

    def pair(r: Mapping) -> tuple[float, float]:
        return float(r["pensiones"]), float(r["pension_media_eur_mes"])

    return CohortData(
        mortality=MappingProxyType({(int(r["anio"]), r["sexo"], int(r["edad"])): float(r["riesgo_muerte"])
                                    for r in table("mortalidad_ine.csv")}),
        movements=MappingProxyType({(int(r["anio"]), r["movimiento"], r["clase"]): pair(r)
                                    for r in table("movimientos_anuales.csv")}),
        stock=MappingProxyType({(int(r["anio_diciembre"]), r["clase"]): pair(r)
                                for r in table("plantilla_anual.csv")}),
        entries_by_sex=MappingProxyType({(r["sexo"], r["clase"]): pair(r) for r in table("altas_sexo_2026_09.csv")}),
        wages_prices=MappingProxyType({int(r["anio"]): (float(r["remuneracion_por_ocupado_eur"]),
                                                        float(r["iapc_pct"]))
                                       for r in table("salarios_precios.csv")}),
        replacement_rate=MappingProxyType({int(r["anio"]): float(r["valor"])
                                           for r in table("ageing_report_nuevas.csv")
                                           if r["indicador"] == "tasa_sustitucion_bruta_pct"}),
        decomposition=tuple(r for r in table("descomposicion_observada.csv") if r["clase"] == "total"),
        manifest=MappingProxyType(manifest))


def data_fingerprint(root: Path = ROOT) -> dict[str, str]:
    names = ("manifest.json", *load_cohort_data(root).manifest["ficheros_sha256"])
    return {(DATASET / n).as_posix(): normalised_sha256(root / DATASET / n) for n in names}


# --- hipotesis --------------------------------------------------------------------
@dataclass(frozen=True)
class CohortAssumptions:
    """Todo lo de aqui es hipotesis, salvo el resto estimado por defecto."""

    #: base_cotizacion: sigue la base reguladora legal (25 anios de salarios actualizados con precios).
    #: salarios: sigue el salario por ocupado del anio anterior.
    #: contenida: como salarios, y ademas la tasa de sustitucion proyectada por el Ageing Report 2024.
    #: precios: pension inicial constante en terminos reales (suelo de estres, no una estimacion).
    initial_pension: str = "base_cotizacion"
    #: Crecimiento adicional anual de la pension inicial (carreras, composicion de las altas).
    career_effect_pct: float = 0.0
    career_convergence_year: int = 2036
    #: Crecimiento anual de las pensiones en vigor no explicado por la revalorizacion
    #: (revisiones, complementos). None = estimacion 2024-2025.
    residual_start_pct: float | None = None
    residual_long_run_pct: float = 0.0
    residual_convergence_year: int = 2036
    #: Parte de la base adicional por el tope que genera derechos en las nuevas pensiones.
    #: 1 = proporcional, sin recorte por la pension maxima (cota superior de gasto).
    rights_pass_through: float = 1.0
    #: Escala la mortalidad de la clase para reproducir las bajas observadas en 2025.
    calibrate_exits: bool = True
    #: Como se generan las altas de viudedad.
    widowhood: str = "cobertura"
    #: Diferencia de edad entre conyuges. None = media observada del primer matrimonio.
    widow_age_gap_years: float | None = None
    #: Cambio anual desde 2027 de las altas de viudedad por fallecido casado (solo sensibilidad).
    widow_ratio_change_pct: float = 0.0
    #: Con que medicion se estima el resto no explicado por defecto.
    residual_basis: str = "intraanual"
    #: Cuanto sube la pension inicial de JUBILACION por cada anio de retraso de la edad
    #: efectiva (0 = sin efecto, 0.8.2). Los parametros legales acotan el rango.
    delay_pension_pct_per_year: float = 0.0

    def __post_init__(self) -> None:
        if self.initial_pension not in INITIAL_PENSION_RULES:
            raise ValidationError(f"pension inicial desconocida: {self.initial_pension!r}")
        if self.widowhood not in WIDOWHOOD_RULES:
            raise ValidationError(f"regla de viudedad desconocida: {self.widowhood!r}")
        if self.residual_basis not in RESIDUAL_BASES:
            raise ValidationError(f"medicion del resto desconocida: {self.residual_basis!r}")
        if self.widow_age_gap_years is not None:
            require_number(self.widow_age_gap_years, "cohortes.widow_age_gap_years")
        require_number(self.widow_ratio_change_pct, "cohortes.widow_ratio_change_pct")
        if self.widowhood == "cobertura" and (self.widow_age_gap_years is not None or self.widow_ratio_change_pct):
            raise ValidationError("las opciones de viudedad exigen widowhood = fallecimiento_conyuge")
        if not 0.0 <= require_number(self.delay_pension_pct_per_year, "cohortes.delay_pension_pct_per_year") <= 10.0:
            raise ValidationError("delay_pension_pct_per_year debe estar entre 0 y 10")
        for name in ("career_effect_pct", "residual_long_run_pct"):
            require_number(getattr(self, name), f"cohortes.{name}")
        if self.residual_start_pct is not None:
            require_number(self.residual_start_pct, "cohortes.residual_start_pct")
        if not 0.0 <= require_number(self.rights_pass_through, "cohortes.rights_pass_through") <= 1.0:
            raise ValidationError("rights_pass_through debe estar entre 0 y 1")
        if min(self.career_convergence_year, self.residual_convergence_year) <= BASE_YEAR:
            raise ValidationError("las convergencias deben ser posteriores a 2025")


def cohort_assumptions_from_dict(item: Mapping) -> CohortAssumptions:
    allowed = set(CohortAssumptions.__dataclass_fields__)
    if set(item) - allowed:
        raise ValidationError(f"cohortes: claves desconocidas {sorted(set(item) - allowed)}")
    return CohortAssumptions(**dict(item))


def _path(year: int, start: float, end: float, convergence_year: int) -> float:
    """Lineal desde `start` en 2026 hasta `end` en el anio de convergencia."""
    span = convergence_year - (BASE_YEAR + 1)
    weight = 1.0 if span <= 0 else min(1.0, max(0.0, (year - BASE_YEAR - 1) / span))
    return start + weight * (end - start)


# --- poblacion de pensiones por celda (no depende de la economia) -----------------
def spread_group(total: float, ages: Sequence[int], shape: Sequence[float]) -> list[float]:
    weight = sum(shape)
    if total == 0:
        return [0.0] * len(ages)
    if weight <= 0:
        raise ValidationError("cohortes: grupo con pensiones y sin peso por edad")
    return [total * w / weight for w in shape]


def interpolate_rate(age: int, midpoints: Sequence[float], rates: Sequence[float]) -> float:
    if age <= midpoints[0]:
        return rates[0]
    for k in range(1, len(midpoints)):
        if age <= midpoints[k]:
            t = (age - midpoints[k - 1]) / (midpoints[k] - midpoints[k - 1])
            return rates[k - 1] + t * (rates[k] - rates[k - 1])
    return rates[-1]


@dataclass(frozen=True)
class CohortFlows:
    """Movimientos de pensiones (numero) de un anio. Predeterminados."""

    counts: tuple[float, ...]  # pensiones por celda al final del calculo del anio
    #: (celda origen, celda destino, pensiones que permanecen o se trasladan)
    moves: tuple[tuple[int, int, float], ...]
    deaths: tuple[float, ...]  # por celda de origen
    other_exits: tuple[float, ...]  # por celda de origen
    entries: tuple[float, ...]  # por celda de destino


def demographic_flows(previous: Sequence[float], target: Sequence[float], risk, factors: Sequence[float],
                      widow_entries: Sequence[float] | None = None) -> CohortFlows:
    """previous y target: pensiones por celda. risk(sexo, edad) = riesgo de muerte.

    Con widow_entries (por celda), la viudedad no sigue ningun perfil: las altas son
    las dadas y las pensiones en vigor solo salen por fallecimiento (u otra baja
    incluida en el factor calibrado).
    """
    deaths, other = [0.0] * CELLS, [0.0] * CELLS
    entries = [0.0] * CELLS
    moves: list[tuple[int, int, float]] = []
    counts = [0.0] * CELLS
    transfers: dict[tuple[int, int], list[tuple[int, float]]] = {}
    # La incapacidad va primero: sus traslados cuentan en el perfil de jubilacion.
    for kind in sorted(range(len(CLASSES)), key=lambda k: k != DISABILITY):
        for sex in range(len(SEXES)):
            arriving: dict[int, list[tuple[int, float]]] = {}
            for age in range(AGES):
                source = cell(kind, sex, age)
                if previous[source] <= 0:
                    continue
                dead = previous[source] * min(1.0, risk(SEXES[sex], age) * factors[kind])
                deaths[source] = dead
                arriving.setdefault(min(age + 1, MAX_AGE), []).append((source, previous[source] - dead))
            for age in range(AGES):
                destination = cell(kind, sex, age)
                items = arriving.get(age, [])
                present = sum(n for _, n in items)
                # Los traslados llegan con derecho reconocido: nunca se recortan.
                moved_in = transfers.get((sex, age), []) if kind == RETIREMENT else []
                transferred = sum(n for _, n in moved_in)
                if kind == WIDOWHOOD and widow_entries is not None:
                    entries[destination] = widow_entries[destination]
                    counts[destination] = present + widow_entries[destination]
                    moves += [(source, destination, n) for source, n in items]
                    continue
                cohort_only = kind == RETIREMENT and age > RETIREMENT_ENTRY_MAX_AGE
                wanted = present + transferred if cohort_only else target[destination]
                moves += [(source, destination, n) for source, n in moved_in]
                if present + transferred <= wanted:
                    counts[destination] = wanted
                    moves += [(source, destination, n) for source, n in items]
                    entries[destination] = 0.0 if cohort_only else max(0.0, wanted - present - transferred)
                    continue
                room = max(0.0, wanted - transferred)
                counts[destination] = room + transferred
                kept = room / present if present > 0 else 0.0
                moves += [(source, destination, n * kept) for source, n in items if kept > 0]
                for source, n in items:
                    if kind == DISABILITY and age >= TRANSFER_AGE:
                        transfers.setdefault((sex, age), []).append((source, n * (1 - kept)))
                    else:
                        other[source] += n * (1 - kept)
    return CohortFlows(tuple(counts), tuple(moves), tuple(deaths), tuple(other), tuple(entries))


@dataclass(frozen=True)
class CohortPlan:
    assumptions: CohortAssumptions
    residual_start_pct: float
    exit_factors: tuple[float, ...]  # por clase
    base_means: tuple[float, ...]  # pension media anual 2025 por celda, EUR
    base_counts: tuple[float, ...]
    #: pension inicial de 2025 por (clase, sexo), EUR al anio
    base_entry: tuple[tuple[float, float], ...]
    flows: Mapping[int, CohortFlows]
    data: CohortData
    #: Anios de retraso de la edad efectiva por anio (vacio = sin cambio).
    delay_years: Mapping[int, float] = MappingProxyType({})
    #: Altas de viudedad por celda y anio; None con la regla de cobertura.
    widow_entries: Mapping[int, tuple[float, ...]] | None = None
    #: Altas de viudedad de 2025 / potencial de 2025, por sexo.
    widow_ratios: Mapping[str, float] = MappingProxyType({})

    def delay_factor(self, year: int) -> float:
        """Factor sobre la pension inicial de jubilacion por el retraso de la edad."""
        return 1.0 + self.assumptions.delay_pension_pct_per_year / 100.0 * self.delay_years.get(year, 0.0)

    def entry_pension(self, kind: int, sex: int, year: int, index: float) -> float:
        factor = self.delay_factor(year) if kind == RETIREMENT else 1.0
        return self.base_entry[kind][sex] * index * factor

    # --- trayectorias predeterminadas ---
    def residual_pct(self, year: int) -> float:
        a = self.assumptions
        return _path(year, self.residual_start_pct, a.residual_long_run_pct, a.residual_convergence_year)

    def calculation_base(self, year: int, history: Mapping[int, tuple[float, float, float]],
                         pass_through: float) -> float:
        """Media de 25 anios de salarios: los dos ultimos en nominal, el resto actualizado con precios."""
        total = 0.0
        for k in range(year - BASE_YEARS, year):
            wage, price, extra = history[k]
            update = history[year - 2][1] / price if k <= year - 2 else 1.0
            total += wage * update * (1.0 + pass_through * extra)
        return total / BASE_YEARS

    def initial_index(self, year: int, history: Mapping[int, tuple[float, float, float]]) -> tuple[float, float]:
        """(indice de la pension inicial frente a 2025, factor por derechos del tope)."""
        a = self.assumptions
        rule = a.initial_pension
        if rule == "base_cotizacion":
            index = self.calculation_base(year, history, 0.0) / self.calculation_base(BASE_YEAR, history, 0.0)
        elif rule == "precios":
            index = history[year - 1][1] / history[BASE_YEAR - 1][1]
        else:
            index = history[year - 1][0] / history[BASE_YEAR - 1][0]
            if rule == "contenida":
                index *= self.data.replacement_rate[year] / self.data.replacement_rate[BASE_YEAR]
        for y in range(BASE_YEAR + 1, year + 1):
            index *= 1.0 + _path(y, a.career_effect_pct, 0.0, a.career_convergence_year) / 100.0
        rights = (self.calculation_base(year, history, a.rights_pass_through)
                  / self.calculation_base(year, history, 0.0))
        return index * rights, rights


# --- cuentas anuales (predeterminadas: usan solo el pasado) ----------------------
@dataclass(frozen=True)
class ClassAccounts:
    """Numeros en pensiones; nominas en M EUR al anio."""

    previous: float
    deaths: float
    other_exits: float
    transfers_in: float
    transfers_out: float
    entries: float
    stock: float
    previous_payroll: float  # a cuantias del anio anterior
    exit_payroll: float  # idem
    transfer_in_payroll: float
    transfer_out_payroll: float
    uprating_payroll: float  # revalorizacion y resto sobre lo que permanece
    entry_payroll: float
    payroll: float

    @property
    def existing(self) -> float:
        return self.stock - self.entries


@dataclass(frozen=True)
class CohortAccounts:
    classes: Mapping[str, ClassAccounts]
    means: tuple[float, ...]  # EUR al anio por celda, al final del anio
    initial_index: float
    rights_factor: float
    residual_pct: float

    def total(self, name: str) -> float:
        return sum(getattr(c, name) for c in self.classes.values())

    @property
    def payroll(self) -> float:
        return self.total("payroll")


def cohort_accounts(plan: CohortPlan, year: int, *, previous_means: Sequence[float],
                    history: Mapping[int, tuple[float, float, float]], revaluation_pct: float) -> CohortAccounts:
    flows = plan.flows[year]
    index, rights = plan.initial_index(year, history)
    residual = plan.residual_pct(year)
    uprating = (1.0 + revaluation_pct / 100.0) * (1.0 + residual / 100.0)
    previous_counts = plan.base_counts if year == BASE_YEAR + 1 else plan.flows[year - 1].counts
    carried = [0.0] * CELLS  # nomina que llega a cada celda, a cuantias del anio anterior
    arrived = [0.0] * CELLS
    totals = {name: dict.fromkeys(ClassAccounts.__dataclass_fields__, 0.0) for name in CLASSES}
    size = AGES * len(SEXES)
    for source, destination, count in flows.moves:
        amount = count * previous_means[source]
        carried[destination] += amount
        arrived[destination] += count
        origin, target = CLASSES[source // size], CLASSES[destination // size]
        if origin != target:
            totals[origin]["transfers_out"] += count
            totals[origin]["transfer_out_payroll"] += amount / 1e6
            totals[target]["transfers_in"] += count
            totals[target]["transfer_in_payroll"] += amount / 1e6
    means = [0.0] * CELLS
    for i in range(CELLS):
        item = totals[CLASSES[i // size]]
        item["previous"] += previous_counts[i]
        item["previous_payroll"] += previous_counts[i] * previous_means[i] / 1e6
        item["deaths"] += flows.deaths[i]
        item["other_exits"] += flows.other_exits[i]
        item["exit_payroll"] += (flows.deaths[i] + flows.other_exits[i]) * previous_means[i] / 1e6
        entry_pension = plan.entry_pension(i // size, (i // AGES) % len(SEXES), year, index)
        staying = carried[i] * uprating
        entering = flows.entries[i] * entry_pension
        item["entries"] += flows.entries[i]
        item["entry_payroll"] += entering / 1e6
        item["uprating_payroll"] += (staying - carried[i]) / 1e6
        item["stock"] += flows.counts[i]
        item["payroll"] += (staying + entering) / 1e6
        present = arrived[i] + flows.entries[i]
        # Celda vacia: se deja la pension inicial, que no pesa en ningun total.
        means[i] = (staying + entering) / present if present > 0 else entry_pension
    return CohortAccounts(
        MappingProxyType({name: ClassAccounts(**values) for name, values in totals.items()}), tuple(means),
        index, rights, residual)


# --- construccion del plan --------------------------------------------------------
def build_cohort_plan(assumptions: CohortAssumptions, targets: Mapping[int, Sequence[float]],
                      group_means: Mapping[tuple[str, str, str], float], groups: Mapping[str, range],
                      base_payroll_meur: Mapping[str, float], root: Path = ROOT,
                      widow_potential: Mapping[int, Mapping[str, Sequence[float]]] | None = None,
                      delay_years: Mapping[int, float] | None = None) -> CohortPlan:
    """targets[anio][celda] = pensiones (2025..2046). group_means = media observada por clase, sexo y grupo.

    widow_potential[anio][sexo][edad] = fallecidos casados que dejan viudo (widowhood.py).
    """
    data = load_cohort_data(root)
    base_counts = targets[BASE_YEAR]

    # Pension media 2025 por celda: relativos por sexo y grupo de edad, escalados al gasto observado.
    relative = [0.0] * CELLS
    for k, kind in enumerate(CLASSES):
        for s, sex in enumerate(SEXES):
            for group, ages in groups.items():
                for age in ages:
                    relative[cell(k, s, age)] = group_means.get((kind, sex, group), 0.0)
    means = [0.0] * CELLS
    class_mean = {}
    for k, kind in enumerate(CLASSES):
        known = [i for i in block(k) if relative[i] > 0]
        fallback = (sum(relative[i] * base_counts[i] for i in known) / sum(base_counts[i] for i in known))
        for i in block(k):
            means[i] = relative[i] or fallback
        weighted = sum(means[i] * base_counts[i] for i in block(k))
        scale = base_payroll_meur[kind] * 1e6 / weighted
        for i in block(k):
            means[i] *= scale
        class_mean[kind] = base_payroll_meur[kind] * 1e6 / sum(base_counts[i] for i in block(k))

    entry = []
    for kind in CLASSES:
        ratio = data.movements[BASE_YEAR, "alta", kind][1] / data.stock[BASE_YEAR, kind][1]
        overall = data.entries_by_sex["T", kind][1]
        entry.append(tuple(class_mean[kind] * ratio * data.entries_by_sex[sex, kind][1] / overall for sex in SEXES))

    widow, ratios = None, {}
    if assumptions.widowhood == "fallecimiento_conyuge":
        if widow_potential is None:
            raise ValidationError("viudedad por fallecimiento del conyuge: falta el potencial anual")
        observed = load_correction_data(root).observed_entries(BASE_YEAR)
        ratios = {s: observed[s] / sum(widow_potential[BASE_YEAR][s]) for s in SEXES}
        widow = {}
        for year in sorted(y for y in targets if y > BASE_YEAR):
            change = (1.0 + assumptions.widow_ratio_change_pct / 100.0) ** (year - BASE_YEAR - 1)
            cells = [0.0] * CELLS
            for j, s in enumerate(SEXES):
                for age in range(AGES):
                    cells[cell(WIDOWHOOD, j, age)] = ratios[s] * widow_potential[year][s][age] * change
            widow[year] = tuple(cells)

    def risk_for(year: int):
        return lambda sex, age: data.mortality[max(year, BASE_YEAR + 1), sex, age]

    factors = [1.0] * len(CLASSES)
    if assumptions.calibrate_exits:
        # Bajas (fallecimiento + otras) del primer anio = observadas 2025. Biseccion por clase.
        # La incapacidad primero: sus traslados cambian las bajas de jubilacion.
        for kind in sorted(CALIBRATED_EXITS, key=lambda name: name != "incapacidad"):
            k = CLASSES.index(kind)
            wanted = data.movements[BASE_YEAR, "baja", kind][0]
            low, high = 0.0, 3.0
            for _ in range(40):
                factors[k] = (low + high) / 2
                flows = demographic_flows(base_counts, targets[BASE_YEAR + 1], risk_for(BASE_YEAR + 1), factors,
                                          None if widow is None else widow[BASE_YEAR + 1])
                exits = sum(flows.deaths[i] + flows.other_exits[i] for i in block(k))
                low, high = (factors[k], high) if exits < wanted else (low, factors[k])

    flows, previous = {}, base_counts
    for year in sorted(y for y in targets if y > BASE_YEAR):
        flows[year] = demographic_flows(previous, targets[year], risk_for(year), factors,
                                        None if widow is None else widow[year])
        previous = flows[year].counts
    residual = assumptions.residual_start_pct
    if residual is None:
        residual = (data.estimated_residual_pct if assumptions.residual_basis == "intraanual"
                    else load_correction_data(root).residual_pct())
    return CohortPlan(assumptions, residual, tuple(factors), tuple(means), tuple(base_counts), tuple(entry),
                      MappingProxyType(flows), data, MappingProxyType(dict(delay_years or {})),
                      None if widow is None else MappingProxyType(widow), MappingProxyType(ratios))


# --- indicadores de una trayectoria -----------------------------------------------
COHORT_COLUMNS: tuple[tuple[str, str], ...] = (
    ("pensiones_anio_anterior", "numero"), ("existentes", "numero"), ("altas", "numero"),
    ("bajas_fallecimiento", "numero"), ("bajas_otras", "numero"), ("traslados_entrada", "numero"),
    ("traslados_salida", "numero"), ("pensiones", "numero"), ("gasto_meur", "M EUR"),
    ("pension_media_eur_anio", "EUR al anio"), ("pension_media_existentes_eur_anio", "EUR al anio"),
    ("pension_media_altas_eur_anio", "EUR al anio"), ("pension_media_bajas_eur_anio", "EUR al anio, del anio anterior"))


def cohort_rows(trajectory) -> list[dict]:
    rows = []
    for record in trajectory.records:
        accounts = record.pensions.cohort
        groups = [(name, [c]) for name, c in accounts.classes.items()]
        groups.append(("total", list(accounts.classes.values())))
        for name, items in groups:
            def add(field: str) -> float:
                return sum(getattr(c, field) for c in items)

            stock, entries, payroll = add("stock"), add("entries"), add("payroll")
            exits = add("deaths") + add("other_exits")

            def mean(amount: float, count: float) -> float:
                return amount * 1e6 / count if count > 0 else 0.0

            rows.append({
                "periodo": record.period, "clase": name, "pensiones_anio_anterior": add("previous"),
                "existentes": stock - entries, "altas": entries, "bajas_fallecimiento": add("deaths"),
                "bajas_otras": add("other_exits"),
                "traslados_entrada": 0.0 if name == "total" else add("transfers_in"),
                "traslados_salida": 0.0 if name == "total" else add("transfers_out"),
                "pensiones": stock, "gasto_meur": payroll, "pension_media_eur_anio": mean(payroll, stock),
                "pension_media_existentes_eur_anio": mean(payroll - add("entry_payroll"), stock - entries),
                "pension_media_altas_eur_anio": mean(add("entry_payroll"), entries),
                "pension_media_bajas_eur_anio": mean(add("exit_payroll"), exits)})
    return rows


def cohort_csv(rows: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["periodo", "clase", "variable", "valor", "unidad", "naturaleza"])
    for item in rows:
        for name, unit in COHORT_COLUMNS:
            writer.writerow([item["periodo"], item["clase"], name, format(item[name], ".10g"), unit, "simulado"])
    return buffer.getvalue()
