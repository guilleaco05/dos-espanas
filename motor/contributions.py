"""Ingresos legislados de pensiones: MEI, cuota de solidaridad y tope maximo.

El motor base proyecta las cotizaciones (D61) con las reglas de 2025 congeladas:
tipos de 2025 y tope fijo respecto del salario medio. Aqui se anade SOLO el
incremento legal respecto de esas reglas, de modo que nada se cuenta dos veces:

  MEI          (tipo[t] - tipo[2025]) x base[2025] x g[t]
  tope maximo  base cotizada adicional x (tipos generales + tipo MEI[t]) x g[t]
  solidaridad  cuota(tipos[t], tope relativo[t]) x g[t] - cuota(tipos 2025, tope 2025) x g[t]

con g[t] = remuneracion de asalariados[t] / la de 2025 (simulada) y
tope relativo = (tope[t] / tope[2025]) / (salario por ocupado[t] / el de 2025).

PARAMETROS LEGALES (data/processed/ingresos_pensiones_v1/parametros_legales.json):
tipos, calendarios y regla del tope. ESTIMACIONES: base del MEI y masa salarial por
encima del tope. HIPOTESIS DE COMPORTAMIENTO: ver ContributionAssumptions y la
incidencia (todo el incremento reduce la renta disponible de los hogares con la
remuneracion de asalariados de la ecuacion salarial: no cambian salarios, empleo
ni precios de forma directa).
"""

from __future__ import annotations

import csv
import io
import json
import math
from collections.abc import Mapping
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType

from nucleo_contable.init_state import BASE_YEAR
from nucleo_contable.schema import MissingValueError, ReferenceDataError, ValidationError, require_number

from .demography import ROOT, normalised_sha256

DATASET = Path("data/processed/ingresos_pensiones_v1")
MEASURES = ("mei", "solidaridad", "base_maxima")
FIRST_YEAR_OF_CHANGE = BASE_YEAR + 1
LAST_LEGAL_MEI_YEAR = 2050


@dataclass(frozen=True)
class SalaryTail:
    """Masa salarial anual por encima de un umbral (distribucion AEAT 2024).

    En cada limite de tramo es exacta: exceso(b) = masa(>b) - b x asalariados(>b).
    Entre limites se interpola en logaritmos (exacto si la cola es de Pareto).
    """

    knots: tuple[tuple[float, float], ...]  # (umbral en EUR de 2024, exceso en EUR)
    total_eur: float

    def excess(self, threshold_eur: float) -> float:
        for (x0, e0), (x1, e1) in zip(self.knots, self.knots[1:]):
            if x0 <= threshold_eur <= x1:
                weight = math.log(threshold_eur / x0) / math.log(x1 / x0)
                return math.exp(math.log(e0) + weight * math.log(e1 / e0))
        raise ValidationError(
            f"umbral salarial {threshold_eur:,.0f} EUR fuera de la parte interpolable de la distribucion "
            f"({self.knots[0][0]:,.0f} - {self.knots[-1][0]:,.0f})")

    def share(self, threshold_eur: float) -> float:
        return self.excess(threshold_eur) / self.total_eur


def salary_tail(rows: list[tuple[float, float, float]], smi_eur: float) -> SalaryTail:
    """rows = (limite inferior en SMI, asalariados, masa salarial en EUR), en orden creciente."""
    total = sum(r[2] for r in rows)
    knots = []
    for i, (bound, _, _) in enumerate(rows):
        if bound <= 0:
            continue
        people = sum(r[1] for r in rows[i:])
        mass = sum(r[2] for r in rows[i:])
        knots.append((bound * smi_eur, mass - bound * smi_eur * people))
    return SalaryTail(tuple(knots), total)


@dataclass(frozen=True)
class ContributionData:
    legal: Mapping
    calibration: Mapping
    tail: SalaryTail
    manifest: Mapping

    @property
    def wage_growth_2025(self) -> float:
        """Remuneracion por ocupado 2025/2024 (aproximacion: incluye autonomos en el denominador)."""
        c = self.calibration
        pay, jobs = c["remuneracion_asalariados_meur"], c["ocupados_miles"]
        return (pay["2025"] / jobs["2025"]) / (pay["2024"] / jobs["2024"])

    @property
    def salary_mass_growth_2025(self) -> float:
        pay = self.calibration["remuneracion_asalariados_meur"]
        return pay["2025"] / pay["2024"]

    @property
    def public_wage_share(self) -> float:
        c = self.calibration
        return c["remuneracion_publica_2025_meur"] / c["remuneracion_asalariados_meur"][str(BASE_YEAR)]

    def employer_share(self, year: int) -> float:
        """Parte patronal. La ley reparte MEI y solidaridad como las contingencias comunes."""
        split = self.legal["mei"]["por_anio"][str(year)]
        return split["empresa"] / split["total"]

    def mei_rate(self, year: int) -> float:
        if year > LAST_LEGAL_MEI_YEAR:
            raise ValidationError(f"la ley fija el MEI hasta {LAST_LEGAL_MEI_YEAR}")
        return self.legal["mei"]["por_anio"][str(year)]["total"]

    def solidarity_rates(self, year: int) -> tuple[float, float, float]:
        table = self.legal["solidaridad"]
        return tuple(table["por_anio"].get(str(year)) or table["desde_2046"]) if year >= BASE_YEAR else (0, 0, 0)

    @property
    def mei_accrual_rate_2025_pct(self) -> float:
        """Tipo medio de lo reconocido en 2025: la nomina de diciembre de 2024 se liquida en enero."""
        return (self.mei_rate(2024) + 11 * self.mei_rate(BASE_YEAR)) / 12


@lru_cache(maxsize=4)
def load_contribution_data(root: Path = ROOT) -> ContributionData:
    manifest = json.loads((root / DATASET / "manifest.json").read_text(encoding="utf-8"))

    def read(name: str) -> str:
        path = root / DATASET / name
        if normalised_sha256(path) != manifest["ficheros_sha256"][name]:
            raise ReferenceDataError(f"{name} no coincide con el manifiesto de ingresos_pensiones_v1")
        return path.read_text(encoding="utf-8")

    calibration = json.loads(read("calibracion_2025.json"))
    rows = [(float(r["desde_smi"]), float(r["asalariados"]), float(r["masa_salarial_eur"]))
            for r in csv.DictReader(io.StringIO(read("distribucion_salarial_2024.csv")))]
    return ContributionData(
        legal=json.loads(read("parametros_legales.json")), calibration=calibration,
        tail=salary_tail(rows, calibration["aeat_smi_2024_eur"]), manifest=MappingProxyType(manifest))


def data_fingerprint(root: Path = ROOT) -> dict[str, str]:
    names = ("manifest.json", "parametros_legales.json", "calibracion_2025.json", "distribucion_salarial_2024.csv")
    return {(DATASET / n).as_posix(): normalised_sha256(root / DATASET / n) for n in names}


# --- hipotesis --------------------------------------------------------------------
@dataclass(frozen=True)
class ContributionAssumptions:
    """Nada de lo que hay aqui es un parametro legal."""

    basis: str
    #: Medidas legales que se aplican (sirve para descomponer; la ley vigente son las tres).
    measures: tuple[str, ...] = MEASURES
    #: Fraccion del incremento legal que se recauda. 1 = sin respuesta de las bases.
    collection_ratio: float = 1.0
    #: Factor sobre la masa salarial por encima del tope estimada con la AEAT.
    excess_mass_scale: float = 1.0
    #: Tipo con el que se deduce la base del MEI de su recaudacion. None = devengo (0,792 %).
    mei_calibration_rate_pct: float | None = None
    #: Cuenta como gasto la cuota patronal que pagan las propias administraciones.
    public_employer_cost: bool = False
    #: Parte publica de la masa salarial afectada. None = remuneracion publica / total 2025 (cota
    #: superior: parte de los funcionarios no cotiza a la Seguridad Social).
    public_wage_share: float | None = None

    def __post_init__(self) -> None:
        if not self.basis.strip():
            raise ValidationError("bloque de ingresos: falta la justificacion")
        unknown = set(self.measures) - set(MEASURES)
        if unknown:
            raise ValidationError(f"medidas desconocidas: {sorted(unknown)}")
        object.__setattr__(self, "measures", tuple(self.measures))
        if not 0.0 <= require_number(self.collection_ratio, "ingresos.collection_ratio") <= 1.0:
            raise ValidationError("collection_ratio debe estar entre 0 y 1")
        if require_number(self.excess_mass_scale, "ingresos.excess_mass_scale") <= 0:
            raise ValidationError("excess_mass_scale debe ser positivo")
        if self.mei_calibration_rate_pct is not None and require_number(
                self.mei_calibration_rate_pct, "ingresos.mei_calibration_rate_pct") <= 0:
            raise ValidationError("mei_calibration_rate_pct debe ser positivo")
        if self.public_wage_share is not None and not 0.0 <= require_number(
                self.public_wage_share, "ingresos.public_wage_share") <= 1.0:
            raise ValidationError("public_wage_share debe estar entre 0 y 1")


def contribution_assumptions_from_dict(item: Mapping) -> ContributionAssumptions:
    if "basis" not in item:
        raise MissingValueError("bloque de ingresos: falta 'basis'")
    allowed = {"basis", "measures", "collection_ratio", "excess_mass_scale", "mei_calibration_rate_pct",
               "public_employer_cost", "public_wage_share"}
    if set(item) - allowed:
        raise ValidationError(f"bloque de ingresos: claves desconocidas {sorted(set(item) - allowed)}")
    return ContributionAssumptions(**dict(item))


# --- plan (predeterminado) --------------------------------------------------------
@dataclass(frozen=True)
class ContributionYear:
    year: int
    data: ContributionData
    assumptions: ContributionAssumptions

    @property
    def mei_base_2025_meur(self) -> float:
        rate = self.assumptions.mei_calibration_rate_pct or self.data.mei_accrual_rate_2025_pct
        return self.data.calibration["mei_recaudacion_2025_meur"] / (rate / 100.0)

    def cap_index(self, previous_index: float, previous_cpi_pct: float) -> float:
        """Tope maximo respecto del de 2025 segun la ley (predeterminado).

        2026 usa la cuantia publicada. Despues: revalorizacion (art. 58.2: inflacion del
        anio anterior, aqui la de consumo simulada, con suelo 0) mas 1,2 puntos.
        """
        cap = self.data.legal["tope_maximo"]
        if self.year == FIRST_YEAR_OF_CHANGE:
            published = cap["mensual_publicado_eur"]
            return published[str(self.year)] / published[str(BASE_YEAR)]
        extra = cap["puntos_adicionales_anuales"] if cap["desde"] <= self.year <= cap["hasta"] else 0.0
        return previous_index * (1.0 + (max(cap["suelo_revalorizacion_pct"], previous_cpi_pct) + extra) / 100.0)


@dataclass(frozen=True)
class ContributionPlan:
    assumptions: ContributionAssumptions
    years: tuple[ContributionYear, ...]  # 2026 .. ultimo anio

    def year(self, year: int | str) -> ContributionYear:
        index = int(year) - FIRST_YEAR_OF_CHANGE
        if not 0 <= index < len(self.years):
            raise MissingValueError(f"ingresos legislados: sin parametros para {year}")
        return self.years[index]


def build_contribution_plan(assumptions: ContributionAssumptions, last_year: int = 2046,
                            root: Path = ROOT) -> ContributionPlan:
    data = load_contribution_data(root)
    return ContributionPlan(assumptions, tuple(
        ContributionYear(y, data, assumptions) for y in range(FIRST_YEAR_OF_CHANGE, last_year + 1)))


# --- cuentas anuales (las llama el motor) ----------------------------------------
@dataclass(frozen=True)
class ContributionAccounts:
    cap_index: float  # tope legal[t] / tope 2025
    relative_cap: float  # tope respecto del salario medio, 1 en 2025 (1 si no se aplica la medida)
    mei_rate_pct: float
    mei_base_meur: float  # base con el tope de las reglas de 2025
    cap_extra_base_meur: float  # base que se suma (o resta) al mover el tope
    solidarity_quota_meur: float  # cuota total simulada con las reglas del anio
    solidarity_frozen_meur: float  # parte ya incluida en las reglas congeladas
    #: Incrementos recaudados sobre las reglas de 2025.
    mei_meur: float
    solidarity_meur: float
    cap_pension_meur: float  # contingencias comunes + MEI: Seguridad Social
    cap_other_meur: float  # desempleo, FOGASA y formacion profesional
    #: Cotizaciones del motor con las reglas de 2025 (se rellena en el motor).
    frozen_rules_meur: float = 0.0
    #: Cuota patronal del incremento que pagan las propias AAPP: es a la vez ingreso y gasto.
    public_employer_meur: float = 0.0

    @property
    def system_meur(self) -> float:
        return self.mei_meur + self.solidarity_meur + self.cap_pension_meur

    @property
    def total_meur(self) -> float:
        return self.system_meur + self.cap_other_meur


def solidarity_quota_share(data: ContributionData, rates: tuple[float, float, float], relative_cap: float,
                           excess_scale: float = 1.0) -> float:
    """Cuota de solidaridad como fraccion de la masa salarial total."""
    legal = data.legal["solidaridad"]["tramos_sobre_tope"]
    caps = data.legal["tope_maximo"]["mensual_publicado_eur"]
    # Tope anual de 2025 expresado en euros de la distribucion de 2024.
    cap = caps[str(BASE_YEAR)] * 12 / data.wage_growth_2025 * relative_cap
    above = [data.tail.share(cap * (1.0 + step)) * excess_scale for step in legal]
    bands = (above[0] - above[1], above[1] - above[2], above[2])
    return sum(rate / 100.0 * band for rate, band in zip(rates, bands))


def contribution_accounts(item: ContributionYear, *, cap_index: float, wage_ratio: float,
                          compensation_ratio: float) -> ContributionAccounts:
    data, assumed = item.data, item.assumptions
    active = assumed.measures
    relative_cap = cap_index / wage_ratio if "base_maxima" in active else 1.0
    caps = data.legal["tope_maximo"]["mensual_publicado_eur"]
    base_threshold = caps[str(BASE_YEAR)] * 12 / data.wage_growth_2025
    # Masa salarial de 2025 (cobertura de la AEAT) en M EUR.
    salary_mass = data.tail.total_eur / 1e6 * data.salary_mass_growth_2025
    scale = assumed.excess_mass_scale
    extra_base = ((data.tail.share(base_threshold) - data.tail.share(base_threshold * relative_cap))
                  * scale * salary_mass * compensation_ratio)

    reference_rate = data.mei_rate(BASE_YEAR)
    mei_rate = data.mei_rate(item.year) if "mei" in active else reference_rate
    mei_base = item.mei_base_2025_meur * compensation_ratio
    collected = assumed.collection_ratio
    general = data.legal["tipos_generales_2026"]["pct"]
    pension_rate = general["contingencias_comunes"] + mei_rate
    other_rate = general["desempleo"] + general["fogasa"] + general["formacion_profesional"]

    rates_2025 = data.solidarity_rates(BASE_YEAR)
    rates = data.solidarity_rates(item.year) if "solidaridad" in active else rates_2025
    quota = solidarity_quota_share(data, rates, relative_cap, scale) * salary_mass * compensation_ratio
    frozen = solidarity_quota_share(data, rates_2025, 1.0, scale) * salary_mass * compensation_ratio
    accounts = ContributionAccounts(
        cap_index=cap_index, relative_cap=relative_cap, mei_rate_pct=mei_rate, mei_base_meur=mei_base,
        cap_extra_base_meur=extra_base, solidarity_quota_meur=quota, solidarity_frozen_meur=frozen,
        mei_meur=(mei_rate - reference_rate) / 100.0 * mei_base * collected,
        solidarity_meur=(quota - frozen) * collected,
        cap_pension_meur=extra_base * pension_rate / 100.0 * collected,
        cap_other_meur=extra_base * other_rate / 100.0 * collected)
    if not assumed.public_employer_cost:
        return accounts
    share = data.public_wage_share if assumed.public_wage_share is None else assumed.public_wage_share
    # Mismo reparto patronal para todas las cuotas (aproximacion en desempleo, FOGASA y FP).
    return replace(accounts, public_employer_meur=accounts.total_meur * share * data.employer_share(item.year))


# --- indicadores de una trayectoria -----------------------------------------------
CONTRIBUTION_COLUMNS: tuple[tuple[str, str, str], ...] = (
    ("tipo_mei_pct", "% de la base", "legal"),
    ("tipo_solidaridad_tramo_1_pct", "% del exceso", "legal"),
    ("tipo_solidaridad_tramo_2_pct", "% del exceso", "legal"),
    ("tipo_solidaridad_tramo_3_pct", "% del exceso", "legal"),
    ("tope_maximo_mensual_eur", "EUR al mes", "regla legal sobre inflacion simulada (2025-2026: publicado)"),
    ("tope_relativo_al_salario", "indice, 1 en 2025", "simulado"),
    ("base_mei_meur", "M EUR", "estimacion 2025 x remuneracion simulada"),
    ("base_adicional_por_tope_meur", "M EUR", "estimacion (AEAT) sobre simulacion"),
    ("cuota_solidaridad_total_meur", "M EUR", "estimacion (AEAT) sobre simulacion"),
    ("incremento_mei_meur", "M EUR sobre reglas 2025", "simulado"),
    ("incremento_solidaridad_meur", "M EUR sobre reglas 2025", "simulado"),
    ("incremento_tope_seguridad_social_meur", "M EUR sobre reglas 2025", "simulado"),
    ("incremento_tope_otras_cotizaciones_meur", "M EUR sobre reglas 2025", "simulado"),
    ("incremento_total_meur", "M EUR sobre reglas 2025", "simulado"),
    ("incremento_total_pct_pib", "% PIB", "simulado"),
    ("coste_aapp_empleadoras_meur", "M EUR de gasto publico", "estimacion"),
    ("mejora_directa_saldo_meur", "M EUR: incremento menos coste como empleadoras", "simulado"),
)


def contribution_table(trajectory, plan: ContributionPlan) -> list[dict]:
    rows = []
    for record in trajectory.records:
        item, accounts = plan.year(record.period), record.contribution_measures
        data, active = item.data, item.assumptions.measures
        rates = data.solidarity_rates(item.year if "solidaridad" in active else BASE_YEAR)
        cap_2025 = data.legal["tope_maximo"]["mensual_publicado_eur"][str(BASE_YEAR)]
        rows.append({
            "periodo": record.period, "tipo_mei_pct": accounts.mei_rate_pct,
            **{f"tipo_solidaridad_tramo_{k + 1}_pct": rate for k, rate in enumerate(rates)},
            # Sin la medida no se publica una cuantia legal del tope.
            "tope_maximo_mensual_eur": cap_2025 * accounts.cap_index if "base_maxima" in active else None,
            "tope_relativo_al_salario": accounts.relative_cap, "base_mei_meur": accounts.mei_base_meur,
            "base_adicional_por_tope_meur": accounts.cap_extra_base_meur,
            "cuota_solidaridad_total_meur": accounts.solidarity_quota_meur,
            "incremento_mei_meur": accounts.mei_meur, "incremento_solidaridad_meur": accounts.solidarity_meur,
            "incremento_tope_seguridad_social_meur": accounts.cap_pension_meur,
            "incremento_tope_otras_cotizaciones_meur": accounts.cap_other_meur,
            "incremento_total_meur": accounts.total_meur,
            "incremento_total_pct_pib": 100.0 * accounts.total_meur / record.state.nominal_gdp,
            "coste_aapp_empleadoras_meur": accounts.public_employer_meur,
            "mejora_directa_saldo_meur": accounts.total_meur - accounts.public_employer_meur})
    return rows


def contribution_csv(rows: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["periodo", "variable", "valor", "unidad", "naturaleza"])
    for item in rows:
        for name, unit, nature in CONTRIBUTION_COLUMNS:
            value = item[name]
            writer.writerow([item["periodo"], name, "" if value is None else format(value, ".10g"), unit, nature])
    return buffer.getvalue()
