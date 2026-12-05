"""Archiva un programa ya obtenido de su fuente oficial. No usa la red ni sortea restricciones.

Uso (desde la raiz):
  python scripts/programas_registra.py DOCUMENTO_ID RUTA.pdf --fecha-descarga AAAA-MM-DD
      --descargado-por NOMBRE --evidencia-convocatoria TEXTO [--paginas N] [--fecha-publicacion AAAA-MM-DD --evidencia-fecha TEXTO]

Despues, comprueba:  python scripts/verificar_integridad.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from comparacion.programas import METHODS, REGISTRY, archive  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("documento_id")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--fecha-descarga", required=True)
    parser.add_argument("--descargado-por", required=True)
    parser.add_argument("--metodo", choices=METHODS, default=METHODS[0])
    parser.add_argument("--evidencia-convocatoria", required=True,
                        help="donde consta en el documento que es de las generales del 29-11-2026")
    parser.add_argument("--paginas", type=int)
    parser.add_argument("--fecha-publicacion")
    parser.add_argument("--evidencia-fecha")
    args = parser.parse_args()
    entry = archive(REGISTRY, args.documento_id, args.pdf, downloaded_on=args.fecha_descarga,
                    method=args.metodo, downloaded_by=args.descargado_por, call_evidence=args.evidencia_convocatoria,
                    pages=args.paginas,
                    published_on=args.fecha_publicacion, published_evidence=args.evidencia_fecha)
    print(f"{entry['fichero']}\nSHA-256 {entry['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
