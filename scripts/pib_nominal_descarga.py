"""Originales de la senda comun de PIB nominal (Comision Europea).

Uso (desde la raiz):  python scripts/pib_nominal_descarga.py
Solo biblioteca estandar y curl.
"""

from __future__ import annotations

from descarga_comun import ROOT, save, write_manifest

BASE = ROOT / "data" / "raw" / "pib_nominal"
GROUP = "pib_nominal"
BODY = "Comision Europea (DG ECFIN)"
URL = "https://economy-finance.ec.europa.eu/document/download/"

#: (id, fichero, URL, firma exigida, fecha de publicacion verificada o None, motivo)
SOURCES = (
    ("ec_prevision_otonio_2026", "ec_ip348_prevision_otonio_2026.pdf",
     URL + "e6bb4d2e-5c46-44e6-a716-6624a57494f3_en?filename=ip348_en.pdf", b"%PDF", None,
     "PIB real y deflactor 2026-2028 (tabla III.7.1, pagina 137 del PDF). Portada: noviembre de 2026."),
    ("ec_ageing_report_2027_supuestos", "ec_ip347_ageing_report_2027_supuestos.pdf",
     URL + "65373d1f-3667-4326-ae65-644f740fd67d_en?filename=ip347_en.pdf", b"%PDF", "2026-11-04",
     "Metodologia de los supuestos de largo plazo."),
    ("ec_ageing_report_2027_fichas", "ec_ageing_report_2027_country_fiches.xlsx",
     URL + "856f1862-1355-4868-83d1-3c9ac5f1f7b1_en?filename=2027%20Ageing%20Report%20-%20Country%20fiches.xlsx",
     b"PK", "2026-11-04", "Hoja ES: PIB potencial e IPCA anuales."),
)


def main() -> int:
    for ident, name, url, signature, published, reason in SOURCES:
        save(BASE, GROUP, "comision_europea", name, ident, url, BODY, signature, reason, published)
    write_manifest(BASE, GROUP, "scripts/pib_nominal_descarga.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
