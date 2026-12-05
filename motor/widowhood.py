"""Altas de viudedad a partir de los fallecimientos de personas casadas (0.8.3).

  fallecidos casados[s, e, t] = poblacion[s, e, t] x riesgo de muerte[s, e, t] x casados[s, e]
  potencial[otro sexo, e', t] = fallecidos casados[s, e, t], con e' = e - dif (muere un hombre)
                                o e + dif (muere una mujer)
  altas[s, e', t]             = proporcion[s] x potencial[s, e', t]

Poblacion y riesgo de muerte: proyecciones del INE. casados[s, e]: Censo 2021
(casados o con pareja registrada), CONSTANTE: es un supuesto. dif: diferencia
media de edad al primer matrimonio 1990-2024, usada para todas las parejas.
proporcion[s] = altas observadas en 2025 / potencial de 2025: el UNICO ajuste.
Recoge quien tiene derecho y lo pide, parejas, separados con pension compensatoria
y los fallecidos que no generan pension en la Seguridad Social.

Las pensiones de viudedad ya concedidas solo salen por fallecimiento u otra baja,
con la mortalidad general escalada a las bajas observadas en 2025.

Este modulo tambien lee data/processed/cohortes_v2/.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType

from nucleo_contable.schema import ReferenceDataError, ValidationError

from .demography import ROOT, SEXES, normalised_sha256

DATASET = Path("data/processed/cohortes_v2")
MAX_AGE = 100
#: Edad minima de quien enviuda (las altas por debajo son despreciables).
MIN_SURVIVOR_AGE = 15
#: Anios con los que se estima el resto no explicado (la misma ventana que en 0.8.2).
RESIDUAL_YEARS = (2024, 2025)


@dataclass(frozen=True)
class CorrectionData:
    #: (sexo, edad de 0 a 100) -> proporcion casada o con pareja registrada (Censo 2021)
    married_share: Mapping[tuple[str, int], float]
    #: Diferencia media (hombre - mujer) de la edad al primer matrimonio, anios
    age_gap_years: float
    revaluation_pct: Mapping[int, float]
    #: (periodo, movimiento, sexo, clase) -> (numero, pension media mensual)
    flows: Mapping[tuple[str, str, str, str], tuple[float, float]]
    #: (fecha ISO, clase) -> (pensiones, nomina mensual en M EUR)
    payroll: Mapping[tuple[str, str], tuple[float, float]]
    principal_class: Mapping[str, float]
    december: Mapping[int, Mapping[str, float]]

    def residual_pct(self, years: tuple[int, ...] = RESIDUAL_YEARS) -> float:
        """Resto de diciembre a diciembre, con la definicion del modelo."""
        return sum(self.december[y]["resto_pct"] for y in years) / len(years)

    def observed_entries(self, year: int) -> dict[str, float]:
        """Altas de viudedad del anio por sexo, escaladas al total de ambos sexos."""
        by_sex = {s: self.flows[str(year), "alta", s, "viudedad"][0] for s in SEXES}
        total = self.flows[str(year), "alta", "T", "viudedad"][0]
        return {s: n * total / sum(by_sex.values()) for s, n in by_sex.items()}


@lru_cache(maxsize=4)
def load_correction_data(root: Path = ROOT) -> CorrectionData:
    manifest = json.loads((root / DATASET / "manifest.json").read_text(encoding="utf-8"))

    def table(name: str) -> list[dict[str, str]]:
        path = root / DATASET / name
        if normalised_sha256(path) != manifest["ficheros_sha256"][name]:
            raise ReferenceDataError(f"{name} no coincide con el manifiesto de cohortes_v2")
        return list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"))))

    share = {(s, a): 0.0 for s in SEXES for a in range(MAX_AGE + 1)}
    for r in table("estado_civil_2021.csv"):
        for age in range(int(r["edad_desde"]), int(r["edad_hasta"]) + 1):
            share[r["sexo"], age] = float(r["casados_o_pareja"]) / float(r["estado_conocido"])
    gaps = [float(r["diferencia"]) for r in table("edad_matrimonio.csv")]
    return CorrectionData(
        married_share=MappingProxyType(share), age_gap_years=sum(gaps) / len(gaps),
        revaluation_pct=MappingProxyType({int(r["anio"]): float(r["pct"])
                                          for r in table("revalorizacion_legal.csv")}),
        flows=MappingProxyType({(r["periodo"], r["movimiento"], r["sexo"], r["clase"]):
                                (float(r["pensiones"]), float(r["pension_media_eur_mes"]))
                                for r in table("movimientos_sexo.csv")}),
        payroll=MappingProxyType({(r["fecha"], r["clase"]): (float(r["pensiones"]), float(r["nomina_meur"]))
                                  for r in table("nomina_mensual.csv")}),
        principal_class=MappingProxyType({r["clase_principal"]: float(r["pensionistas"])
                                          for r in table("clase_principal.csv")}),
        december=MappingProxyType({int(r["anio"]): MappingProxyType({k: float(v) for k, v in r.items()})
                                   for r in table("resto_diciembre.csv")}))


def data_fingerprint(root: Path = ROOT) -> dict[str, str]:
    manifest = json.loads((root / DATASET / "manifest.json").read_text(encoding="utf-8"))
    names = ("manifest.json", *manifest["ficheros_sha256"])
    return {(DATASET / n).as_posix(): normalised_sha256(root / DATASET / n) for n in names}


def survivor_potential(married_deaths: Callable[[str, int], float], gap_years: float
                       ) -> dict[str, list[float]]:
    """married_deaths(sexo, edad) -> fallecidos casados. Devuelve {sexo superviviente: [por edad]}.

    La diferencia de edad fraccionaria se reparte entre las dos edades enteras
    vecinas; los extremos se acumulan en 15 y en 100 y mas. No se pierde nadie.
    """
    if abs(gap_years) > 15:
        raise ValidationError(f"diferencia de edad fuera de rango: {gap_years}")
    result = {s: [0.0] * (MAX_AGE + 1) for s in SEXES}
    for deceased in SEXES:
        survivor = "F" if deceased == "M" else "M"
        shift = -gap_years if deceased == "M" else gap_years
        for age in range(MAX_AGE + 1):
            deaths = married_deaths(deceased, age)
            if deaths == 0:
                continue
            exact = age + shift
            low = int(exact // 1)
            for target, weight in ((low, 1 - (exact - low)), (low + 1, exact - low)):
                if weight:
                    result[survivor][min(MAX_AGE, max(MIN_SURVIVOR_AGE, target))] += deaths * weight
    return result
