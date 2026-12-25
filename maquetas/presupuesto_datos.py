"""Rellena las cifras de maquetas/presupuesto.html: gasto observado y escenarios ya calculados con el motor.

Uso, desde la raiz: python -m maquetas.presupuesto_datos
Solo lee datos y motor. Los efectos son experimentales y no estan validados.
"""

from __future__ import annotations

import csv
import json
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from comparacion import laboratorio as lab
from comparacion import ramas

ROOT = Path(__file__).resolve().parents[1]
PAGINA = ROOT / "maquetas" / "presupuesto.html"
COFOG = ROOT / "data" / "raw" / "cofog_v1" / "eurostat" / "eurostat_gov_10a_exp_ES_S13_TE_MIO_EUR.json"
CORE = ROOT / "data" / "processed" / "core_v2" / "core_annual_long.csv"
ANIOS = [str(y) for y in range(2015, 2025)]
GRUPOS = (  # id, nombre, codigos que suman, codigos que restan
    ("vejez", "Pensiones de jubilación y viudedad, y cuidado de mayores", ("GF1002", "GF1003"), ()),
    ("sanidad", "Sanidad", ("GF07",), ()),
    ("educacion", "Educación", ("GF09",), ()),
    ("administracion", "Administración general", ("GF01",), ("GF0107",)),
    ("economia", "Ayudas a la economía, el campo y la energía", ("GF04",), ("GF0405",)),
    ("incapacidad", "Enfermedad y discapacidad", ("GF1001",), ()),
    ("deuda", "Intereses y gestión de la deuda", ("GF0107",), ()),
    ("familias", "Familias, exclusión y otras ayudas", ("GF1004", "GF1006", "GF1007", "GF1008", "GF1009"), ()),
    ("transporte", "Carreteras, trenes y transporte", ("GF0405",), ()),
    ("seguridad", "Policía, justicia, prisiones y bomberos", ("GF03",), ()),
    ("paro", "Paro", ("GF1005",), ()),
    ("cultura", "Cultura y deporte", ("GF08",), ()),
    ("ambiente", "Medio ambiente", ("GF05",), ()),
    ("defensa", "Defensa", ("GF02",), ()),
    ("urbanismo", "Urbanismo, agua y vivienda", ("GF06",), ()),
)
PARTIDAS = ("sanidad", "educacion", "defensa")
IMPORTES = (-10000, -5000, 5000, 10000, 15000, 20000)
INICIO, FIN = 2028, 2040
INDICADORES = ("gdp_real_meur_2025", "consumption_real_meur_2025", "employment_ths", "debt_gdp_pct")


def core() -> dict:
    with CORE.open(encoding="utf-8") as handle:
        return {(r["variable_id"], r["year"]): float(r["value"]) for r in csv.DictReader(handle) if r["value"]}


def gasto() -> list[dict]:
    d = json.loads(COFOG.read_text(encoding="utf-8"))
    assert all(n == 1 for k, n in zip(d["id"], d["size"]) if k not in ("cofog99", "time"))
    code, time = (d["dimension"][k]["category"]["index"] for k in ("cofog99", "time"))
    assert d["id"].index("cofog99") < d["id"].index("time")

    def value(c: str, y: str) -> float:
        return d["value"][str(code[c] * len(time) + time[y])]

    out = [{"id": i, "nombre": n, "serie": [sum(value(c, y) for c in plus) - sum(value(c, y) for c in minus)
                                             for y in ANIOS]} for i, n, plus, minus in GRUPOS]
    for k, y in enumerate(ANIOS):
        assert abs(sum(g["serie"][k] for g in out) - value("TOTAL", y)) < 20, y  # Eurostat redondea cada funcion
    return sorted(out, key=lambda g: -g["serie"][-1])


def correr(caso: tuple) -> dict:
    """Todos los escenarios de un entorno; {clave: {indicador: [diferencia por anio]}}."""
    variante, parametros, theta, pib = caso
    base = lab.ejecutar_escenario(ramas.neutral("neutral", "Neutral", variante, parametros), theta)
    out = {}
    for partida in PARTIDAS:
        for importe in IMPORTES:
            for f in ramas.FINANCIACIONES:
                rama = ramas.derivar(base.rama, "maqueta", "Maqueta", "A", ramas.Gobierno(
                    2027, "usuario", None,
                    ramas.decisiones_partida("d", partida, 100 * importe / pib, INICIO, None, f)))
                r = lab.ejecutar_escenario(rama, theta)
                assert r.economias["A"].estado == "ejecutable", (partida, importe, f, r.economias["A"].detalle)
                rows = lab.comparar(base, "A", r, "A", INDICADORES)
                out[f"{partida}|{importe}|{f}"] = {
                    n: [row["diferencia"] for row in rows if row["variable"] == n
                        and INICIO - 1 <= int(row["periodo"]) <= FIN] for n in INDICADORES}
    levels = lab.comparar(base, "A", base, "A", INDICADORES)
    return {"escenarios": out, "base": {n: [row["base"] for row in levels if row["variable"] == n
                                             and INICIO - 1 <= int(row["periodo"]) <= FIN] for n in INDICADORES}}


def main() -> None:
    c = core()
    pib = c["gdp_nominal_meur", "2025"]
    variantes = [v for v in ramas.variantes() if not v.endswith("demanda_coherente_v2")]
    casos = [(v, p, t, pib) for v in variantes for p in ramas.PARAMETROS for t in (1.0, 0.0)]
    with ProcessPoolExecutor() as pool:
        runs = list(pool.map(correr, casos))
    escenarios = {k: {n: [[round(f(r["escenarios"][k][n][i] for r in runs), 4) for f in (min, max)]
                          for i in range(FIN - INICIO + 2)] for n in INDICADORES} for k in runs[0]["escenarios"]}
    y = "2024"
    ingresos = {n: c[v, y] for n, v in (("Cotizaciones sociales", "gov_social_contributions_meur"),
                                        ("IRPF", "gov_pit_meur"), ("IVA", "gov_vat_meur"),
                                        ("Impuesto de Sociedades", "gov_cit_meur"))}
    ingresos["Otros impuestos e ingresos"] = c["gov_revenue_meur", y] - sum(ingresos.values())
    ingresos["Dinero prestado"] = -c["gov_net_lending_meur", y]
    datos = {
        "anios": ANIOS, "gasto": gasto(), "ingresos": ingresos, "poblacion": c["population_jan", "2025"],
        "poblacion_2024": c["population_jan", y],
        "irpf_2025": c["gov_pit_meur", "2025"], "deuda_2025": c["gov_debt_gdp_pct", "2025"],
        "deflactor": [c["gdp_deflator_index_2020", a] for a in ANIOS], "pib_2025": pib,
        "partidas": PARTIDAS, "importes": IMPORTES, "periodos": list(range(INICIO - 1, FIN + 1)),
        "pruebas": len(casos), "base": {n: [[round(f(r["base"][n][i] for r in runs), 1) for f in (min, max)]
                                             for i in range(FIN - INICIO + 2)] for n in INDICADORES},
        "escenarios": escenarios}
    text = json.dumps(datos, ensure_ascii=False, separators=(",", ":"))
    page = PAGINA.read_text(encoding="utf-8")
    new, n = re.subn(r"(<script id=\"datos\" type=\"application/json\">).*?(</script>)",
                     lambda m: m[1] + text + m[2], page, flags=re.S)
    assert n == 1, "falta el hueco de datos en la pagina"
    PAGINA.write_text(new, encoding="utf-8")
    print(f"{len(escenarios)} escenarios x {len(casos)} pruebas; {len(text) // 1024} KB")


if __name__ == "__main__":
    main()
