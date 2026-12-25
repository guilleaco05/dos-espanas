"""Servidor local: traduce JSON a llamadas del laboratorio. No calcula indicadores.

Uso (desde la raiz): python -m interfaz [--puerto 8765]
"""

from __future__ import annotations

import argparse
import io
import json
import tempfile
import threading
import traceback
import zipfile
from collections.abc import Mapping
from dataclasses import replace
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from comparacion import laboratorio, partidas, plantillas, ramas
from motor.demography import LABOUR_COLUMNS
from motor.inputs import INSTRUMENTS
from motor.outputs import DISCLAIMER, UNITS, manifest
from motor.pensions import PENSION_COLUMNS
from nucleo_contable.schema import ValidationError

from . import juego

AQUI = Path(__file__).resolve().parent
ESTATICOS = {"/": ("juego.html", "text/html"), "/juego.js": ("juego.js", "text/javascript"),
             "/juego.css": ("juego.css", "text/css"), "/laboratorio": ("index.html", "text/html"),
             "/app.js": ("app.js", "text/javascript"),
             "/estilo.css": ("estilo.css", "text/css")}
MAX_CUERPO = 64 * 1024
RANGO_PARAMETROS = ramas.PARAMETROS
# Una sola simulacion a la vez: la cache del laboratorio no es para varios hilos.
_CERROJO = threading.Lock()


def _objeto(datos: object, claves: tuple[str, ...]) -> Mapping:
    ramas._keys(datos, claves, "peticion")
    return datos


def borrador(datos: object) -> ramas.Rama:
    ramas._keys(datos, ("id", "nombre", "padre", "entorno", "economias"), "peticion", ("procedencia",))
    return ramas.rama_desde_dict(
        {"schema": ramas.SCHEMA, "huella": None, "procedencia": [], **datos}, sellada=False)


def _neutral(rama: ramas.Rama) -> ramas.Rama:
    return ramas.neutral("neutral", "Neutral", rama.variante_pensiones, rama.parametros)


def _series(resultado, economia: str) -> dict:
    series: dict[str, list] = {}
    for row in laboratorio.comparar(resultado, economia, resultado, economia):
        series.setdefault(row["variable"], []).append(row["alternativa"])
    return series


def _diferencias(base, economia_base: str, otro, economia: str) -> dict | None:
    if base.economias[economia_base].world is None or otro.economias[economia].world is None:
        return None
    filas: dict[str, dict] = {}
    for row in laboratorio.comparar(base, economia_base, otro, economia):
        fila = filas.setdefault(row["variable"],
                                {"unidad": row["unidad_nivel"], "diferencia": [], "diferencia_pct": []})
        fila["diferencia"].append(row["diferencia"])
        fila["diferencia_pct"].append(row["diferencia_pct"])
    return filas


def _economia(resultado, nombre: str) -> dict:
    item = resultado.economias[nombre]
    salida = {"estado": item.estado, "detalle": item.detalle, "anio": item.anio, "pasadas": item.pasadas,
              "fuera_de_rango": [dict(zip(("instrumento", "anio", "nivel", "limite"), r))
                                 for r in item.fuera_de_rango],
              "extrapolacion": [dict(zip(("instrumento", "anio", "nivel", "limite"), r))
                                for r in item.extrapolacion],
              "financiacion": [dict(r) for r in item.financiacion], "series": None, "avisos": [],
              "definicion_sha256": None}
    if item.world is None:
        return salida
    trayectoria = item.world[laboratorio.PAIS]
    env = laboratorio.entorno(resultado.rama.variante_pensiones, resultado.rama.parametros, resultado.theta_ig,
                              resultado.rho_emp)
    salida["definicion_sha256"] = manifest(
        trayectoria, env.exogenous, item.world.policies[laboratorio.PAIS])["definicion_sha256"]
    salida["avisos"] = [{"periodo": w.period, "codigo": w.code, "mensaje": w.message} for w in trayectoria.warnings]
    # Una economia fuera de rango se informa, no se publica.
    if item.estado == "ejecutable":
        salida["series"] = _series(resultado, nombre)
    return salida


def ejecutar(peticion: object) -> dict:
    peticion = _objeto(peticion, ("rama", "origen"))
    rama = borrador(peticion["rama"])
    resultado = laboratorio.ejecutar_escenario(rama)
    neutral = laboratorio.ejecutar_escenario(_neutral(rama))
    if peticion["origen"] is None:
        origen = neutral
    else:
        guardada = ramas.cargar(peticion["origen"], ramas.RAMAS)
        # La procedencia no se quita: comparar con una rama con plantilla arrastra su divulgacion.
        rama = replace(rama, procedencia=tuple(
            p for p in ramas.PLANTILLAS if p in (*rama.procedencia, *guardada.procedencia)))
        origen = laboratorio.ejecutar_escenario(replace(
            guardada, variante_pensiones=rama.variante_pensiones, parametros=rama.parametros))

    def si_ejecutable(base, economia_base, otro, economia):
        estados = (base.economias[economia_base].estado, otro.economias[economia].estado)
        return _diferencias(base, economia_base, otro, economia) if estados == ("ejecutable",) * 2 else None

    diferencias = {"B_A": si_ejecutable(resultado, "A", resultado, "B")}
    for nombre in ramas.ECONOMIAS:
        diferencias[f"{nombre}_origen"] = si_ejecutable(origen, nombre, resultado, nombre)
        if peticion["origen"] is not None:
            diferencias[f"{nombre}_neutral"] = si_ejecutable(neutral, "A", resultado, nombre)
    return {
        "divulgacion": plantillas.divulgacion(rama) if rama.procedencia else None,
        "huella": resultado.huella, "entorno_sha256": resultado.entorno_sha256,
        "estado": "experimental_no_validado", "aviso": DISCLAIMER, "segundos": round(resultado.segundos, 3),
        "comparable": resultado.comparable, "periodos": list(laboratorio.PERIODS),
        "theta_ig": resultado.theta_ig, "rho_emp": resultado.rho_emp, "avisos_laboratorio": list(resultado.avisos),
        "economias": {n: _economia(resultado, n) for n in ramas.ECONOMIAS},
        "neutral": _series(neutral, "A"), "diferencias": diferencias}


def rango(peticion: object) -> dict:
    return laboratorio.rango(borrador(_objeto(peticion, ("rama",))["rama"]))


def plantilla(peticion: object) -> dict:
    programa = _objeto(peticion, ("programa",))["programa"]
    if not plantillas.disponibles():
        raise ValidationError("las plantillas aparecen despues de ejecutar la bateria congelada")
    return {"procedencia": f"plantilla:{programa}", "decisiones": plantillas.decisiones(programa),
            "rotulo": plantillas.rotulo(programa)}


def guardar(peticion: object) -> dict:
    rama = borrador(_objeto(peticion, ("rama",))["rama"])
    if rama.padre is not None:
        padre = ramas.cargar(rama.padre["id"], ramas.RAMAS)
        if padre.huella != rama.padre["huella"]:
            raise ValidationError(f"padre: la huella no es la de la rama guardada {rama.padre['id']!r}")
        if set(padre.procedencia) - set(rama.procedencia):
            raise ValidationError("procedencia: una rama derivada conserva la de su origen")
    ramas.guardar(rama, ramas.RAMAS)
    return {"id": rama.id, "huella": rama.huella}


def exportar(peticion: object) -> tuple[str, bytes]:
    rama = borrador(_objeto(peticion, ("rama",))["rama"])
    resultado = laboratorio.ejecutar_escenario(rama)
    buffer = io.BytesIO()
    with tempfile.TemporaryDirectory() as temporal:
        carpeta = Path(temporal) / rama.id
        laboratorio.exportar(resultado, carpeta)
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archivo:
            for fichero in sorted(p for p in carpeta.rglob("*") if p.is_file()):
                archivo.write(fichero, fichero.relative_to(temporal).as_posix())
    return f"{rama.id}-{rama.huella[:8]}.zip", buffer.getvalue()


def config() -> dict:
    fichas = json.loads((AQUI / "indicadores.json").read_text(encoding="utf-8"))
    unidades = {**UNITS, **{n: u for n, u, _ in (*LABOUR_COLUMNS, *PENSION_COLUMNS)}}
    return {
        "aviso": DISCLAIMER, "desigualdades": fichas["desigualdades"], "no_evaluable": fichas["no_evaluable"],
        "indicadores": [{"clave": n, "unidad": unidades[n], **fichas["indicadores"][n]}
                        for n in laboratorio.INDICADORES],
        "instrumentos": {n: {"minimo": i.minimum, "maximo": i.maximum, "descripcion": i.description,
                             "guarda_minimo": i.guard_minimum, "guarda_maximo": i.guard_maximum}
                         for n, i in INSTRUMENTS.items()},
        "partidas": {n: {k: p[k] for k in ("s_g", "s_ig", "gasto_bienes_servicios_inversion_pct_pib")}
                     for n, p in partidas.PARTIDAS.items()},
        "partidas_no_evaluables": dict(partidas.NO_EVALUABLES),
        "plantillas": [{"id": k, "nombre": v} for k, v in plantillas.PROGRAMAS.items()]
                      if plantillas.disponibles() else [],
        "variantes": list(ramas.variantes()), "parametros": list(ramas.PARAMETROS),
        "legislaturas": list(ramas.LEGISLATURAS), "ultimo_anio": ramas.LAST_YEAR,
        "financiaciones": list(ramas.FINANCIACIONES), "prohibidas": [list(p) for p in ramas.PROHIBIDAS],
        "ramas": sorted(p.stem for p in ramas.RAMAS.glob("*.json"))}


ACCIONES = {"/api/ejecutar": ejecutar, "/api/rango": rango, "/api/guardar": guardar, "/api/plantilla": plantilla,
            "/api/presupuesto": juego.presupuesto}


class Manejador(BaseHTTPRequestHandler):
    timeout = 30
    server_version = "DosEspanas"
    sys_version = ""

    def log_message(self, format: str, *args) -> None:
        pass

    def _responder(self, estado: int, cuerpo: bytes, tipo: str, extra: Mapping[str, str] = {}) -> None:
        self.send_response(estado)
        self.send_header("Content-Type", f"{tipo}; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'")
        for nombre, valor in extra.items():
            self.send_header(nombre, valor)
        self.end_headers()
        self.wfile.write(cuerpo)

    def _json(self, estado: int, datos: object) -> None:
        self._responder(estado, json.dumps(datos, ensure_ascii=False, allow_nan=False).encode("utf-8"),
                        "application/json")

    def _host_local(self) -> bool:
        puerto = self.server.server_address[1]
        if self.headers.get("Host") in (f"127.0.0.1:{puerto}", f"localhost:{puerto}"):
            return True
        # Impide que una pagina ajena llegue al servidor cambiando su DNS.
        self._json(HTTPStatus.FORBIDDEN, {"error": "host no permitido"})
        return False

    def _atender(self, accion) -> None:
        try:
            with _CERROJO:
                accion()
        except ValidationError as error:
            self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
        except (ValueError, TypeError) as error:
            self._json(HTTPStatus.BAD_REQUEST, {"error": f"peticion no valida: {error}"})
        except Exception:
            traceback.print_exc()
            self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "error interno; ver la terminal"})

    def do_GET(self) -> None:
        if not self._host_local():
            return
        if self.path in ESTATICOS:
            nombre, tipo = ESTATICOS[self.path]
            self._responder(HTTPStatus.OK, (AQUI / "static" / nombre).read_bytes(), tipo)
        elif self.path == "/api/config":
            self._atender(lambda: self._json(HTTPStatus.OK, config()))
        elif self.path == "/api/juego":
            self._atender(lambda: self._json(HTTPStatus.OK, juego.config()))
        elif self.path.startswith("/api/rama/"):
            identificador = self.path.removeprefix("/api/rama/")
            self._atender(lambda: self._json(HTTPStatus.OK, ramas.rama_a_dict(ramas.cargar(identificador, ramas.RAMAS))))
        else:
            self._json(HTTPStatus.NOT_FOUND, {"error": "no existe"})

    def do_POST(self) -> None:
        if not self._host_local():
            return
        if self.path not in ACCIONES and self.path != "/api/exportar":
            return self._json(HTTPStatus.NOT_FOUND, {"error": "no existe"})
        # Un formulario de otra pagina no puede mandar este tipo sin permiso previo del navegador.
        if (self.headers.get("Content-Type") or "").split(";")[0].strip() != "application/json":
            return self._json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "se esperaba application/json"})
        largo = self.headers.get("Content-Length") or ""
        if not largo.isdigit() or int(largo) > MAX_CUERPO:
            return self._json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "cuerpo ausente o demasiado grande"})
        cuerpo = self.rfile.read(int(largo))

        def accion() -> None:
            peticion = json.loads(cuerpo)
            if self.path == "/api/exportar":
                nombre, datos = exportar(peticion)
                self._responder(HTTPStatus.OK, datos, "application/zip",
                                {"Content-Disposition": f'attachment; filename="{nombre}"'})
            else:
                self._json(HTTPStatus.OK, ACCIONES[self.path](peticion))

        self._atender(accion)


def crear(puerto: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", puerto), Manejador)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m interfaz", description=__doc__)
    parser.add_argument("--puerto", type=int, default=8765)
    args = parser.parse_args(argv)
    with crear(args.puerto) as servidor:
        print(f"Interfaz en http://127.0.0.1:{servidor.server_address[1]}/  (Ctrl+C para parar)")
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            print()
    return 0
