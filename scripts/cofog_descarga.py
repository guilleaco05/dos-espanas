"""Descarga del gasto publico por funcion y operacion (bloque 12, docs/DATOS_COFOG.md)."""

from __future__ import annotations

from descarga_comun import save, write_manifest
from exterior_descarga import ROOT

BASE = ROOT / "data" / "raw" / "cofog_v1"
# D1, P2 y D632 van a consumo publico; P5 a inversion; TE es el total con el que se contrasta.
OPERACIONES = ("TE", "D1", "P2", "D632", "P5")
URL = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10a_exp"
       "?format=JSON&lang=EN&geo=ES&sector=S13&unit=MIO_EUR&sinceTimePeriod=2015&na_item=")


def main() -> int:
    for item in OPERACIONES:
        name = f"eurostat_gov_10a_exp_ES_S13_{item}_MIO_EUR.json"
        save(BASE, "cofog_v1", "eurostat", name, f"gov_10a_exp_{item}", URL + item, "Eurostat",
             b'"value":{"', "Composicion del gasto por partidas (Fase 3)")
    write_manifest(BASE, "cofog_v1", "scripts/cofog_descarga.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
