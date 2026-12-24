"""Entradas del motor: parametros, exogenos, shocks deterministas y politicas.

Todas son inmutables. Un valor ausente o `null` es un error que nombra el campo.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, fields, replace
from enum import Enum
from pathlib import Path
from types import MappingProxyType

from nucleo_contable.schema import (
    MissingValueError,
    Parameter,
    ParameterKind,
    ValidationError,
    require_number,
)

from .contributions import ContributionPlan, build_contribution_plan, contribution_assumptions_from_dict
from .demography import LabourAssumptions, assumptions_from_dict, build_labour_path, exogenous_series_items
from .pensions import PensionAssumptions, PensionPlan, build_pension_plan, pension_assumptions_from_dict

ROOT = Path(__file__).resolve().parents[1]
#: Referencia de DESARROLLO (no de prevision). Sus elasticidades de comercio son hipotesis.
REFERENCE_PARAMETERS = ROOT / "parametros" / "motor_parametros_v1.json"
#: Variante EXPERIMENTAL con corto y largo plazo separados.
EXPERIMENTAL_PARAMETERS = ROOT / "parametros" / "motor_parametros_v3.json"
DEFAULT_PARAMETERS = REFERENCE_PARAMETERS


# --- parametros -------------------------------------------------------------------
@dataclass(frozen=True)
class ParameterSpec:
    parameter: Parameter
    low: float
    high: float


@dataclass(frozen=True)
class ModelParameters:
    """Parametros de comportamiento. Se accede con `p["nombre"]`."""

    set_id: str
    specs: Mapping[str, ParameterSpec]

    def __getitem__(self, name: str) -> float:
        if name not in self.specs:
            raise MissingValueError(f"parametro {name}: no definido")
        return self.specs[name].parameter.require()

    def with_values(self, **values: float) -> "ModelParameters":
        """Copia con valores distintos. No altera el objeto original."""
        specs = dict(self.specs)
        for name, value in values.items():
            if name not in specs:
                raise ValidationError(f"parametro desconocido: {name}")
            old = specs[name]
            specs[name] = replace(old, parameter=replace(old.parameter, value=require_number(value, name)))
        return validate_parameters(ModelParameters(self.set_id, MappingProxyType(specs)))

    def outside_range(self) -> list[str]:
        return [n for n, s in self.specs.items() if not s.low <= self[n] <= s.high]

    def as_dict(self) -> dict[str, dict]:
        return {n: {"value": self[n], "range": [s.low, s.high], "unit": s.parameter.unit,
                    "kind": s.parameter.kind.value} for n, s in self.specs.items()}


#: Limites duros (no el rango de sensibilidad): fuera de ellos las ecuaciones pierden sentido.
_UNIT_INTERVAL = ("iota", "omega", "chi", "mu", "kappa", "delta_g", "delta_p", "c_y", "lambda_x", "lambda_m",
                  "theta_ig", "rho_emp")
_NON_NEGATIVE = ("beta_u", "alpha_g", "alpha_p", "eps_l", "iota_cit", "iota_cf", "iota_y", "iota_r", "c_s",
                 "gamma_u", "phi", "psi", "sigma_d", "theta_ben", "eps_uw", "eps_xd", "eta_x", "eps_md", "eta_m",
                 "import_rel_g", "import_rel_i", "import_rel_x", "elas_lr",
                 "eps_xd_lr", "eta_x_lr", "eps_md_lr", "eta_m_lr")


def validate_parameters(p: ModelParameters) -> ModelParameters:
    for name in _UNIT_INTERVAL:
        if not 0.0 <= p[name] <= 1.0:
            raise ValidationError(f"{name}={p[name]}: debe estar entre 0 y 1")
    for name in _NON_NEGATIVE:
        if p[name] < 0:
            raise ValidationError(f"{name}={p[name]}: no puede ser negativo")
    for name in ("delta_g", "delta_p", "capital_scale"):
        if p[name] <= 0:
            raise ValidationError(f"{name}={p[name]}: debe ser mayor que cero")
    if p["omega"] + p["psi"] * p["iota"] >= 1:
        raise ValidationError("omega + psi*iota >= 1: la inflacion no es estable")
    if not 0 <= p["u_n"] < 100:
        raise ValidationError("u_n fuera de 0-100 %")
    return p


#: Conjuntos anteriores a la separacion corto/largo plazo. Solo a estos se les anade
#: la estructura nueva DESACTIVADA (lambda = 0: la ecuacion en niveles que usaban).
SINGLE_ELASTICITY_SETS = ("motor_parametros_v1", "motor_parametros_v2")
_LONG_RUN = {"eps_xd_lr": "eps_xd", "eta_x_lr": "eta_x", "eps_md_lr": "eps_md", "eta_m_lr": "eta_m"}
_SPEEDS = ("lambda_x", "lambda_m")


def _disabled_adjustment(specs: Mapping[str, ParameterSpec]) -> dict[str, ParameterSpec]:
    basis = "Compatibilidad: conjunto sin separacion corto/largo plazo; ajuste desactivado"

    def spec(name: str, value: float, unit: str) -> ParameterSpec:
        return ParameterSpec(Parameter(name, value, unit, ParameterKind.HYPOTHESIS, basis), value, value)

    added = {long: spec(long, specs[short].parameter.require(), "elasticidad") for long, short in _LONG_RUN.items()}
    added.update({name: spec(name, 0.0, "fraccion anual") for name in _SPEEDS})
    return added


def _theta_ig() -> ParameterSpec:
    """Fraccion de la inversion publica DECIDIDA que suma capital productivo. 1 = motor 0.8.3."""
    basis = "Hipotesis sin evidencia; una decision de ig se presenta como rango entre 1 y 0"
    return ParameterSpec(Parameter("theta_ig", 1.0, "fraccion", ParameterKind.HYPOTHESIS, basis), 0.0, 1.0)


def _rho_emp() -> ParameterSpec:
    """Parte de la cuota empresarial DECIDIDA que acaba soportando el trabajador."""
    basis = "Hipotesis sin evidencia; una decision de cot_emp se presenta como rango entre 1 y 0"
    return ParameterSpec(Parameter("rho_emp", 1.0, "fraccion", ParameterKind.HYPOTHESIS, basis), 0.0, 1.0)


def load_parameters(path: Path = DEFAULT_PARAMETERS) -> ModelParameters:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    specs = {}
    for name, item in data["parameters"].items():
        kind = ParameterKind(item["kind"])
        specs[name] = ParameterSpec(
            Parameter(name, item.get("value"), item["unit"], kind, item["basis"]),
            require_number(item["range"][0], f"{name}.range"), require_number(item["range"][1], f"{name}.range"))
    if data["id"] in SINGLE_ELASTICITY_SETS and not set(specs) & {*_LONG_RUN, *_SPEEDS}:
        specs.update(_disabled_adjustment(specs))
    specs.setdefault("theta_ig", _theta_ig())
    specs.setdefault("rho_emp", _rho_emp())
    return validate_parameters(ModelParameters(data["id"], MappingProxyType(specs)))


# --- exogenos ---------------------------------------------------------------------
class Mode(str, Enum):
    TEST = "prueba"  # periodos abstractos t1, t2...; datos ficticios
    EXPERIMENTAL = "experimental"  # anios naturales con supuestos declarados; no validado


class SeriesType(str, Enum):
    OBSERVED = "observado"
    OFFICIAL_PROJECTION = "proyeccion_oficial"
    ASSUMPTION = "supuesto"
    FICTITIOUS = "ficticio_prueba"


REQUIRED_SERIES: Mapping[str, str] = MappingProxyType({
    "labour_force_ths": "miles de activos 15-74, media anual (antes del efecto IRPF)",
    "hours_per_worker": "horas anuales por ocupado",
    "foreign_demand_growth_pct": "% de crecimiento real de la demanda exterior dirigida a Espana",
    "foreign_inflation_pct": "inflacion EXTERIOR: % de los precios de los competidores en euros (no es pi_obj)",
    "external_rate_change_pp": "pp de desviacion del tipo a 10 anios frente a 2025, sin prima de deuda",
    "sfa_pct_gdp": "ajuste deficit-deuda, % del PIB",
    "extraordinary_spending_pct_gdp": "transferencia extraordinaria a hogares, % del PIB sin cuna de IVA",
})
OPTIONAL_SERIES: Mapping[str, str] = MappingProxyType({
    "population_ths": "miles de habitantes; solo sirve para el PIB per capita",
})
_RULES = ("hold_initial", "growth_from_initial", "constant", "values")
_INITIAL_ANCHORED = ("labour_force_ths", "hours_per_worker")


@dataclass(frozen=True)
class ExogenousSeries:
    """Serie con su naturaleza declarada. `rule` dice como se obtiene cada periodo.

    hold_initial: nivel inicial constante. growth_from_initial: `amount` % anual
    compuesto desde el nivel inicial. constant: `amount` en todos los periodos.
    values: lista explicita, un valor por periodo.
    """

    name: str
    series_type: SeriesType
    basis: str
    rule: str
    amount: float | None = None
    values: tuple[float | None, ...] = ()
    source: Mapping[str, str] | None = None

    def __post_init__(self) -> None:
        if self.rule not in _RULES:
            raise ValidationError(f"{self.name}: regla desconocida {self.rule!r}")
        if not self.basis.strip():
            raise ValidationError(f"{self.name}: falta la justificacion de la serie")
        if self.rule in ("hold_initial", "growth_from_initial") and self.name not in _INITIAL_ANCHORED:
            raise ValidationError(f"{self.name}: no tiene nivel inicial; usa 'constant' o 'values'")
        if self.series_type in (SeriesType.OBSERVED, SeriesType.OFFICIAL_PROJECTION):
            missing = [k for k in ("organismo", "url", "fecha_publicacion") if not (self.source or {}).get(k)]
            if missing:
                raise MissingValueError(f"{self.name}: {self.series_type.value} sin procedencia {missing}")
            if self.rule != "values":
                raise ValidationError(f"{self.name}: un dato observado u oficial exige valores explicitos")

    def resolve(self, periods: int, initial: float | None = None) -> tuple[float, ...]:
        if self.rule == "values":
            if len(self.values) < periods:
                raise MissingValueError(f"{self.name}: faltan valores a partir del periodo {len(self.values) + 1}")
            return tuple(require_number(v, f"{self.name}[periodo {k + 1}]")
                         for k, v in enumerate(self.values[:periods]))
        if self.rule == "constant":
            return (require_number(self.amount, self.name),) * periods
        base = require_number(initial, f"{self.name}.inicial")
        if self.rule == "hold_initial":
            return (base,) * periods
        growth = require_number(self.amount, self.name) / 100.0
        return tuple(base * (1.0 + growth) ** (k + 1) for k in range(periods))


@dataclass(frozen=True)
class Shock:
    """Impulsos deterministas de un periodo (spec 6.1). Todo a cero = sin shock.

    Es la unica entrada con cero por defecto: la ausencia de shock es parte de la
    definicion del escenario, no un dato que falte.
    """

    demand_pp: float = 0.0  # shock_D: gasto privado autonomo, % del potencial (solo ese anio)
    energy_price_pp: float = 0.0  # shock_energia
    inflation_pp: float = 0.0  # shock_pi
    spread_pp: float = 0.0  # shock_spread
    investment_log: float = 0.0  # shock_I
    foreign_demand_log: float = 0.0  # desviacion transitoria de la demanda exterior
    productivity_log: float = 0.0  # shock_A
    hours_fraction: float = 0.0  # shock_h
    unemployment_pp: float = 0.0  # shock_u
    labour_force_fraction: float = 0.0  # shock_LF
    permanent_fraction: float = 0.0  # cicatriz sobre un shock de demanda negativo

    def __post_init__(self) -> None:
        for item in fields(self):
            require_number(getattr(self, item.name), f"shock.{item.name}")

    @property
    def active(self) -> bool:
        return self != NO_SHOCK


NO_SHOCK = Shock()


@dataclass(frozen=True)
class ExogenousInputs:
    scenario_id: str
    mode: Mode
    description: str
    series: Mapping[str, ExogenousSeries]
    #: Etiqueta visible de la naturaleza del escenario (p. ej. "SUPUESTO TECNICO").
    label: str = "escenario experimental"
    shocks: Mapping[str, Shock] = field(default_factory=lambda: MappingProxyType({}))  # periodo -> Shock
    #: Supuestos del bloque demografico y laboral, si el escenario lo declara.
    labour: LabourAssumptions | None = None
    #: Proyeccion de pensiones. None = prestaciones en un solo agregado ligado al potencial.
    pensions: PensionPlan | None = None
    #: Ingresos legislados de pensiones. None = tipos y tope de 2025 congelados.
    contributions: ContributionPlan | None = None

    def __post_init__(self) -> None:
        missing = sorted(set(REQUIRED_SERIES) - set(self.series))
        if missing:
            raise MissingValueError(f"faltan series exogenas: {missing}")
        unknown = sorted(set(self.series) - set(REQUIRED_SERIES) - set(OPTIONAL_SERIES))
        if unknown:
            raise ValidationError(f"series exogenas desconocidas: {unknown}")
        for name, item in self.series.items():
            if item.name != name:
                raise ValidationError(f"{name}: nombre incoherente ({item.name})")
            fictitious = item.series_type is SeriesType.FICTITIOUS
            if self.mode is Mode.TEST and not fictitious:
                raise ValidationError(f"{name}: el modo prueba solo admite series ficticio_prueba")
            if self.mode is Mode.EXPERIMENTAL and fictitious:
                raise ValidationError(f"{name}: una serie ficticia no puede usarse con anios naturales")
        object.__setattr__(self, "series", MappingProxyType(dict(self.series)))
        object.__setattr__(self, "shocks", MappingProxyType({str(k): v for k, v in self.shocks.items()}))

    def with_series(self, *replacements: ExogenousSeries) -> "ExogenousInputs":
        series = dict(self.series)
        series.update({r.name: r for r in replacements})
        return replace(self, series=series)

    def with_shocks(self, shocks: Mapping[str, Shock]) -> "ExogenousInputs":
        return replace(self, shocks=dict(shocks))


def series_from_dict(name: str, item: Mapping) -> ExogenousSeries:
    if item.get("rule") is None:
        raise MissingValueError(f"{name}: serie nula, pendiente de dato o supuesto")
    return ExogenousSeries(
        name=name, series_type=SeriesType(item["type"]), basis=item["basis"], rule=item["rule"],
        amount=item.get("amount"), values=tuple(item.get("values", ())), source=item.get("source"))


def _read_scenario(path: Path, seen: tuple[Path, ...] = ()) -> dict:
    """Lee un escenario. Con "extends" hereda otro y sustituye solo las series declaradas."""
    path = Path(path).resolve()
    if path in seen:
        raise ValidationError(f"herencia circular de escenarios en {path.name}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if "extends" not in data:
        return data
    parent = _read_scenario(path.parent / data["extends"], (*seen, path))
    for key in ("id", "description", "label"):
        if key not in data:
            raise MissingValueError(f"{path.name}: un escenario derivado debe declarar {key!r}")
    return {**parent, **data, "series": {**parent["series"], **data.get("series", {})},
            "shocks": {**parent.get("shocks", {}), **data.get("shocks", {})}}


def load_exogenous(path: Path) -> ExogenousInputs:
    """Con "labour_block", activos, horas y poblacion salen del bloque demografico.

    Sustituyen a las series heredadas; el resto del escenario no cambia.
    """
    data = _read_scenario(Path(path))
    base = ExogenousInputs(
        scenario_id=data["id"], mode=Mode(data["mode"]), description=data["description"],
        label=data.get("label", "escenario experimental"),
        series={n: series_from_dict(n, item) for n, item in data["series"].items()},
        shocks={k: Shock(**v) for k, v in data.get("shocks", {}).items()})
    if "contribution_block" in data:
        base = replace(base, contributions=build_contribution_plan(
            contribution_assumptions_from_dict(data["contribution_block"])))
    if "labour_block" not in data:
        if "pension_block" in data:
            raise ValidationError("el bloque de pensiones necesita el bloque demografico (labour_block)")
        return base
    pensions = data.get("pension_block")
    return apply_blocks(base, assumptions_from_dict(data["labour_block"]),
                        None if pensions is None else pension_assumptions_from_dict(pensions))


def apply_blocks(exogenous: ExogenousInputs, labour: LabourAssumptions,
                 pensions: PensionAssumptions | None = None) -> ExogenousInputs:
    """Construye de forma coherente las series laborales y, si procede, las pensiones."""
    moves = pensions is not None and pensions.retirement_age_moves_activity
    labour = replace(labour, retirement=pensions.retirement_age if moves else None)
    items = exogenous_series_items(build_labour_path(labour))
    result = exogenous.with_series(*(series_from_dict(n, item) for n, item in items.items()))
    plan = None if pensions is None else build_pension_plan(pensions, labour)
    return replace(result, labour=labour, pensions=plan)


# --- politicas --------------------------------------------------------------------
@dataclass(frozen=True)
class Instrument:
    minimum: float
    maximum: float
    lags: tuple[float, ...]  # lambda para t, t+1, t+2
    description: str
    #: Guarda tecnica: entre el limite validado y ella solo se entra declarando la extrapolacion.
    guard_minimum: float
    guard_maximum: float

    def limits(self, extrapolate: bool) -> tuple[float, float]:
        return (self.guard_minimum, self.guard_maximum) if extrapolate else (self.minimum, self.maximum)


#: spec 5.2. z es la desviacion frente al statu quo de 2025, en pp. Guardas: docs/DISENO_FASE_3.md §5.
INSTRUMENTS: Mapping[str, Instrument] = MappingProxyType({
    "iva": Instrument(-2.0, 2.0, (1.0,), "recaudacion ex ante IVA, pp PIB_d", -6.77, 10.0),
    "irpf": Instrument(-3.0, 3.0, (1.0,), "recaudacion ex ante IRPF, pp PIB_d", -9.55, 10.0),
    "is": Instrument(-1.5, 1.5, (0.5, 0.5), "recaudacion ex ante Sociedades, pp PIB_d", -3.17, 10.0),
    "g": Instrument(-2.0, 2.0, (0.8, 0.2), "consumo publico, pp del potencial", -10.0, 10.0),
    "cot_trab": Instrument(-2.0, 2.0, (1.0,), "cuotas de trabajadores y autonomos, pp PIB_d", -2.2, 10.0),
    "cot_emp": Instrument(-2.0, 2.0, (1.0,), "cuotas de empleadores privados, pp PIB_d", -8.5, 10.0),
    "ig": Instrument(-1.5, 2.0, (0.4, 0.4, 0.2), "inversion publica, pp del potencial", -2.99, 10.0),
})


@dataclass(frozen=True)
class PolicyChange:
    """Nivel decidido desde `period` durante `duration` periodos (None = hasta otro cambio)."""

    instrument: str
    period: str
    value: float
    duration: int | None = None
    #: Admite niveles hasta la guarda tecnica. Los paquetes de programas no lo usan.
    extrapolate: bool = False

    def __post_init__(self) -> None:
        if self.instrument not in INSTRUMENTS:
            raise ValidationError(f"instrumento desconocido: {self.instrument!r}")
        object.__setattr__(self, "period", str(self.period))
        value = require_number(self.value, f"politica.{self.instrument}")
        low, high = INSTRUMENTS[self.instrument].limits(self.extrapolate)
        if not low <= value <= high:
            raise ValidationError(f"{self.instrument}={value}: fuera de [{low}, {high}]")
        if self.duration is not None and self.duration < 1:
            raise ValidationError("duration debe ser al menos 1")


@dataclass(frozen=True)
class PolicyInputs:
    """Cambios de politica de un pais. Sin cambios = escenario neutral (statu quo 2025).

    `label` es un metadato libre: ninguna ecuacion lo recibe.
    """

    label: str = "neutral"
    changes: tuple[PolicyChange, ...] = ()

    def with_change(self, *changes: PolicyChange, label: str | None = None) -> "PolicyInputs":
        """Devuelve una rama nueva; el objeto original no cambia."""
        return PolicyInputs(label=label or self.label, changes=self.changes + changes)

    def decided_path(self, periods: Iterable[str], first_policy_index: int) -> dict[str, tuple[float, ...]]:
        """z_dec por instrumento. Entre cambios del mismo instrumento manda el anio mas reciente."""
        labels = list(periods)
        path = {name: [0.0] * len(labels) for name in INSTRUMENTS}
        for change in self.changes:
            if change.period not in labels:
                raise ValidationError(f"politica en {change.period}: periodo fuera del horizonte")
        ordered = sorted(self.changes, key=lambda c: labels.index(c.period))  # estable
        for change in ordered:
            start = labels.index(change.period)
            if start < first_policy_index:
                raise ValidationError(
                    f"politica en {change.period}: el anio puente no admite cambios "
                    f"(primer periodo: {labels[first_policy_index]})")
            end = len(labels) if change.duration is None else min(len(labels), start + change.duration)
            for k in range(start, len(labels)):
                path[change.instrument][k] = change.value if k < end else 0.0
        return {name: tuple(values) for name, values in path.items()}


def effective_path(decided: Mapping[str, tuple[float, ...]]) -> tuple[Mapping[str, float], ...]:
    """z_ef[t] = suma_s lambda_s * z_dec[t-s], con z_dec = 0 antes del primer periodo."""
    length = len(next(iter(decided.values())))
    result = []
    for t in range(length):
        result.append(MappingProxyType({
            name: sum(weight * decided[name][t - s] for s, weight in enumerate(spec.lags) if t - s >= 0)
            for name, spec in INSTRUMENTS.items()}))
    return tuple(result)


ZERO_POLICY: Mapping[str, float] = MappingProxyType({name: 0.0 for name in INSTRUMENTS})
