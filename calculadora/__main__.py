"""Uso: python -m calculadora cambio.json

cambio.json: {"impuesto": "is", "categoria": "is_tipo",
              "antes": {"cifra_negocios_hasta_miles": 1000, "tipo": 0.25}, "despues": {"tipo": 0.23}}
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from nucleo_contable.schema import ValidationError

from . import _claves, efecto


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m calculadora", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cambio", type=Path)
    args = parser.parse_args(argv)
    try:
        peticion = json.loads(args.cambio.read_text(encoding="utf-8"))
        _claves(peticion, ("impuesto", "categoria", "antes", "despues"), "cambio")
        resultado = efecto(**peticion)
    except (OSError, ValueError, TypeError, ValidationError) as error:
        parser.error(str(error))
    print(f"Ejercicio de datos: {resultado.ejercicio}")
    print(f"Efecto estatico: {resultado.euros / 1e6:+,.0f} millones de euros ({resultado.pp_pib:+.3f} pp del PIB)")
    print("Sin banda de error validada: no se usa en los paquetes de programas. "
          "En el laboratorio, los pp son el valor de una decision del mismo impuesto.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
