"""Paquetes de programa como sendas de instrumentos (protocolo 1.3, apartado 4.2).

No sabe qué partido hay detrás: recibe componentes ya traducidos.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from motor.engine import NoSolutionError
from nucleo_contable.schema import AccountingError, ValidationError

from .escenarios import PERIODS, Environment, World, policy_from_path, run_world
from .laboratorio import MAX_PASADAS, TOLERANCIA_PP
from .pib_nominal import load_path
from .ramas import IMPUESTOS, Decision, niveles

PAIS = "pais"
MODALIDADES = ("A", "B1", "B0")
LECTURAS = ("temporal", "permanente")
#: B1: un solo periodo de decisión documentado.
FIN_MANDATO = 2030


class Inviable(ValidationError):
    pass


def _importes(c: Mapping, modalidad: str, lectura: str, inicio: int | None) -> dict[int, float | None]:
    """año -> valor en los años en que el componente rige.

    Millones en un importe fijo, None en un cambio paramétrico y pp del PIB en un importe acumulado.
    """
    # La capa común (con financiación propia) es base: también rige en B0.
    if modalidad == "B0" and "financiacion" not in c:
        return {}
    if c["forma"] == "importe_fijo":
        # La fuente da su calendario: `inicio` (sensibilidad de fecha) no lo mueve.
        years = {int(y): float(v) for y, v in c["importes_meur"].items()}
        # Gasto presupuestario sin continuidad legal: en B1 no pasa del mandato.
        last = FIN_MANDATO if modalidad == "B1" else int(PERIODS[-1])
    elif c["forma"] == "parametrico":
        end = c["lecturas_duracion"][lectura]
        last = int(PERIODS[-1]) if end is None else end
        years = {y: None for y in range(inicio or c["inicio"], last + 1)}
    elif c["forma"] == "acumulado_pct_senda":
        # Sobre la senda común central; tras el último año con cifra se mantiene la proporción [S].
        gdp = load_path()
        known = {int(y): 100.0 * v / float(gdp[int(y)]["pib_nominal_meur"]) for y, v in c["importes_meur"].items()}
        # `congela_b1`: desde 2031 B1 no decide de nuevo, y lo ya hecho se queda en la proporción de ese año.
        top = (c.get("congela_b1") if modalidad == "B1" else None) or max(known)
        last = int(PERIODS[-1])
        years = {y: known[min(y, top)] for y in range(min(known), last + 1)}
    else:
        raise ValidationError(f"forma desconocida: {c['forma']!r}")
    return {y: v for y, v in years.items() if y <= last}


def _niveles(componentes: Sequence[Mapping], amounts: Sequence[Mapping], financiacion: str,
             denominators: Mapping[str, Mapping[int, float]], rho: Sequence[float], fixed_euros: bool) -> dict:
    decisions = []
    for c, years in zip(componentes, amounts):
        kind = "impuesto" if c["instrumento"] in IMPUESTOS else "gasto"
        for year, amount in years.items():
            if c["forma"] == "acumulado_pct_senda":
                value = amount
            elif amount is None and not fixed_euros:
                value = 100.0 * c["importe_meur"] / c["pib_anio_cifra_meur"]
            else:
                value = 100.0 * (c["importe_meur"] if amount is None else amount) / denominators[kind][year]
            decisions.append(Decision(
                f"{c['ficha']}-{year}", c["instrumento"], c["signo"] * value, year, year,
                c.get("financiacion", financiacion)))
    return niveles(decisions, rho)


def _nominal(world: World) -> dict[str, dict[int, float]]:
    """Denominador propio: PIB sin cuña de IVA (impuestos) y potencial nominal (gasto)."""
    records = world[PAIS].records
    return {"impuesto": {int(r.period): r.state.pd * r.state.gdp for r in records},
            "gasto": {int(r.period): r.state.pd * r.state.potential for r in records}}


def _simulate(env: Environment, path: Mapping) -> World:
    try:
        return run_world(env, {PAIS: policy_from_path(path, "paquete")})
    except (NoSolutionError, AccountingError, ValidationError) as error:
        raise Inviable(str(error)) from error


def ejecutar(env: Environment, componentes: Sequence[Mapping], *, modalidad: str = "A",
             lectura: str = "temporal", financiacion: str = "F0", conversion: str = "propio",
             inicio: int | None = None) -> tuple[World, dict]:
    """(mundo, niveles decididos). `conversion`: propio, neutral, senda_<variante> o euros_fijos.

    Sin componentes devuelve la base común. Lanza Inviable si no converge o sale de la zona validada.
    """
    if modalidad not in MODALIDADES or lectura not in LECTURAS:
        raise ValidationError(f"modalidad o lectura desconocida: {modalidad}, {lectura}")
    amounts = [_importes(c, modalidad, lectura, inicio) for c in componentes]
    zero = niveles((), (1.0,) * len(PERIODS))
    neutral = _simulate(env, zero)
    if not any(amounts):
        return neutral, zero
    fixed = None
    if conversion == "neutral":
        fixed = _nominal(neutral)
    elif conversion.startswith("senda_"):
        common = {y: float(r["pib_nominal_meur"]) for y, r in load_path(conversion[len("senda_"):]).items()}
        fixed = {"impuesto": common, "gasto": common}
    elif conversion not in ("propio", "euros_fijos"):
        raise ValidationError(f"conversión desconocida: {conversion!r}")

    common = {y: float(r["pib_nominal_meur"]) for y, r in load_path().items()}
    denominators = fixed or {"impuesto": common, "gasto": common}
    rho = (1.0,) * len(PERIODS)
    previous = None
    for _ in range(MAX_PASADAS):
        path = _niveles(componentes, amounts, financiacion, denominators, rho, conversion == "euros_fijos")
        if previous is not None and max(abs(a - b) for n in path for a, b in zip(path[n], previous[n])) <= TOLERANCIA_PP:
            return world, previous
        world = _simulate(env, path)
        previous = path
        rho = tuple(1.0 + gap / 100.0 for gap in world[PAIS].series("output_gap_pct"))
        denominators = fixed or _nominal(world)
    raise Inviable(f"no converge en {MAX_PASADAS} pasadas")
