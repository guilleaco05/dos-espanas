"""Series exteriores observadas (exterior_model_v1): XMKT y competitividad del BCE.

Unico punto de entrada del motor a esos datos. Solo contienen historia
(2000-2025): sirven para calibrar el anio inicial y para el backtest. En una
simulacion hacia delante la competitividad la calcula el motor como Pd/Pf.

XMKT aproxima la demanda exterior, pero NO es del todo exogena: las
importaciones de cada socio incluyen sus compras a Espana.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from nucleo_contable.schema import MissingValueError, ValidationError

DATASET = Path("data") / "processed" / "exterior_model_v1"
PRINCIPAL, ALTERNATIVE = "NRD0", "NRC0"
#: medida -> columna. NRD0: deflactor del PIB; NRC0: precios de consumo.
MEASURES: Mapping[str, str] = MappingProxyType({PRINCIPAL: "reer_nrd0", ALTERNATIVE: "reer_nrc0"})
COMPETITIVENESS_LAG = 1


@dataclass(frozen=True)
class ExternalSeries:
    levels: Mapping[str, Mapping[int, float]]
    metadata: Mapping[str, Mapping[str, str]]
    sha256_lf: str

    def level(self, column: str, year: int) -> float:
        if year not in self.levels[column]:
            raise MissingValueError(f"{column} {year}: sin observacion exterior; no se rellena")
        return self.levels[column][year]

    def log_change(self, column: str, year: int) -> float:
        return math.log(self.level(column, year) / self.level(column, year - 1))

    def demand_growth_pct(self, year: int) -> float:
        """Crecimiento simple de XMKT, en %, que es la unidad de la serie exogena del motor."""
        return 100.0 * (self.level("xmkt", year) / self.level("xmkt", year - 1) - 1.0)

    def relative_price(self, measure: str, year: int, *, base_year: int) -> float:
        """q[year] con q[base_year] = 1. Subida = perdida de competitividad."""
        if measure not in MEASURES:
            raise ValidationError(f"medida de competitividad desconocida: {measure!r}")
        column = MEASURES[measure]
        return self.level(column, year) / self.level(column, base_year)


def load_external(root: Path) -> ExternalSeries:
    folder = Path(root) / DATASET
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    data = (folder / "annual.csv").read_bytes().replace(b"\r\n", b"\n")
    digest = hashlib.sha256(data).hexdigest()
    if digest != manifest["salida"]["sha256_lf"]:
        raise ValidationError("exterior_model_v1/annual.csv no coincide con su manifiesto")
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    columns = ("xmkt", *MEASURES.values())
    levels = {c: MappingProxyType({int(r["year"]): float(r[c]) for r in rows if r[c]}) for c in columns}
    return ExternalSeries(
        MappingProxyType(levels),
        MappingProxyType({c: MappingProxyType(manifest["series"][c]) for c in columns}), digest)
