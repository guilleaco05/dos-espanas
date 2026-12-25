"""Plantillas «Programa PP» y «Programa PSOE» y la divulgación que heredan (protocolo 1.3, apartado 0).

Una plantilla copia en un gobierno de usuario los niveles del paquete de programa. El resultado es un escenario
de usuario: no recibe etiquetas y arrastra su procedencia.
"""

from __future__ import annotations

import csv
import json

from nucleo_contable.schema import AccountingError, ValidationError

from . import bateria, laboratorio, paquetes, ramas
from .escenarios import PERIODS

PROGRAMAS = {"pp": "Programa PP", "psoe": "Programa PSOE"}  # orden alfabético
PAQUETES = bateria.PAQUETES
CARPETA = PAQUETES.parent
PERFILES = ramas.ROOT / "politicas" / "perfiles"
PROTOCOLO = ramas.ROOT / "docs" / "PROTOCOLO_COMPARACION_POLITICA.md"


def disponibles() -> bool:
    """Las plantillas aparecen después de ejecutar la batería que está congelada ahora."""
    try:
        manifest = json.loads((bateria.SALIDA / "manifiesto.json").read_text(encoding="utf-8"))
        bateria.verify()
        return (manifest["registro"] == bateria._read(bateria.REGISTRO)
                and manifest["commit_congelado"] == bateria.commit_etiquetado())
    except (OSError, ValueError, KeyError, TypeError, AccountingError):
        return False


def _componentes(programa: str) -> list:
    if programa not in PROGRAMAS:
        raise ValidationError(f"programa desconocido: {programa!r}")
    package = json.loads(PAQUETES.read_text(encoding="utf-8"))["paquetes"][programa]
    return package["central"] + package["sensibilidad"]


def _fichas(programa: str) -> dict[str, str]:
    profile = json.loads((PERFILES / f"{programa}.json").read_text(encoding="utf-8"))
    return {m["policy_id"]: m["titulo"] for a in profile["areas"].values() for m in a["medidas"]}


def rotulo(programa: str) -> str:
    n, total = len(_componentes(programa)), len(_fichas(programa))
    share = f"{100 * n / total:.1f}".replace(".", ",")
    return (f"{PROGRAMAS[programa]}: escenario de usuario con plantilla de programa "
            f"(cobertura {share} %: {n} de {total} fichas)")


def decisiones(programa: str) -> list[dict]:
    """Decisiones F0 de la plantilla, con los niveles de la variante y los parámetros por defecto."""
    env = laboratorio.entorno("cohortes_moderada_v2", "motor_parametros_v1")
    _, path = paquetes.ejecutar(env, _componentes(programa))
    out = []
    for name, levels in path.items():
        for start in ramas.LEGISLATURAS:
            run = None
            for year in range(start, min(start + 4, ramas.LAST_YEAR + 1)):
                value = levels[PERIODS.index(str(year))]
                if run and value == run["valor_pp"]:
                    run["fin"] = year
                elif value:
                    run = {"id": f"{programa}-{name}-{year}", "instrumento": name, "valor_pp": value,
                           "inicio": year, "fin": year, "financiacion": "F0"}
                    out.append(run)
                else:
                    run = None
    return out


def _sin_canal(programas: list[str]) -> list[str]:
    """Indicadores que las plantillas solas no mueven en ninguna de sus ejecuciones."""
    moved = set()
    for programa in programas:
        base = ramas.neutral("neutral", "Neutral")
        governments = {}
        for d in decisiones(programa):
            start = max(y for y in ramas.LEGISLATURAS if y <= d["inicio"])
            governments.setdefault(start, []).append(ramas.Decision(**d))
        branch = ramas.derivar(base, "plantilla", "Plantilla", "A", *(
            ramas.Gobierno(start, "usuario", None, tuple(items)) for start, items in governments.items()))
        for name, limits in laboratorio.rango(branch, ramas.FINANCIACIONES)["economias"]["A"].items():
            if any(v is not None and abs(v) > bateria.CERO for v in limits["min"] + limits["max"]):
                moved.add(name)
    return [n for n in laboratorio.INDICADORES if n not in moved]


def _intacta(rama: ramas.Rama, programa: str) -> bool:
    """La plantilla está tal cual en alguna economía: sin decisiones añadidas, cambiadas ni quitadas."""
    wanted = sorted((d["instrumento"], d["valor_pp"], d["inicio"], d["fin"], "F0") for d in decisiones(programa))
    return any(sorted((d.instrumento, d.valor_pp, d.inicio, d.fin, d.financiacion)
                      for d in ramas.vigentes(rama, economia)) == wanted for economia in ramas.ECONOMIAS)


def divulgacion(rama: ramas.Rama) -> dict:
    """Los seis puntos del apartado 0 para una rama con plantilla."""
    programas = [p for p in PROGRAMAS if f"plantilla:{p}" in rama.procedencia]
    with (CARPETA / "matriz_canales.csv").open(encoding="utf-8") as handle:
        matrix = list(csv.DictReader(handle))
    titles = {p: _fichas(p) for p in programas}
    return {
        "estado": "experimental_no_validado",
        "rotulos": [rotulo(p) + ("" if _intacta(rama, p) else
                                 " · esta rama no coincide con la plantilla: tiene decisiones añadidas, "
                                 "cambiadas o quitadas") for p in programas],
        "cobertura": (CARPETA / "informe_cobertura.md").read_text(encoding="utf-8"),
        "exclusiones": [
            f"{PROGRAMAS[r['partido']]} · {r['policy_id']} · {titles[r['partido']][r['policy_id']]} · "
            f"efecto no evaluado (canal {'plausible' if r['canal'] == 'canal_plausible' else r['canal']})"
            for r in matrix if r["partido"] in programas],
        "desigualdades": PROTOCOLO.read_text(encoding="utf-8").split(
            "### Desigualdades conocidas del motor")[1].split("\n## ")[0].strip(),
        "sin_canal": _sin_canal(programas),
        "rango": laboratorio.rango(rama, ramas.FINANCIACIONES),
    }
