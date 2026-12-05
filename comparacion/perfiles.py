"""Fichas de medidas (perfil_v2) y validacion de los perfiles documentales.

Un perfil es un registro de EVIDENCIA, no una entrada del motor: aqui no hay
ninguna funcion que produzca un `PolicyInputs`. El esquema es el mismo para
todos los partidos y rechaza claves no previstas (incluidas etiquetas ideologicas).

Incompletitud: todas las claves son obligatorias. Un valor desconocido es `null`
y exige su motivo en `motivos_null`; no hay valores por defecto. Cero es un
dato y necesita fuente como cualquier otro.

La validacion comprueba forma y coherencia, NO que la evidencia sea cierta.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

from motor.inputs import INSTRUMENTS
from nucleo_contable.schema import MissingValueError, ValidationError, require_number

from .pib_nominal import SERIES_ID, VARIANTS
from .programas import load_registry

ROOT = Path(__file__).resolve().parents[1]
POLICIES = ROOT / "politicas"
CATALOG = POLICIES / "catalogo_v1.json"
SOURCES = POLICIES / "fuentes_documentales.json"
PROFILES = POLICIES / "perfiles"
SCHEMA = "perfil_v2"

EVIDENCE_TYPES = ("programa", "presupuesto", "legislacion", "ejecucion")
CONCRETENESS = ("specific_commitment", "directional_commitment", "aspiration")
AREA_STATES = ("pendiente_de_revision", "en_revision", "revisada")
STATES = ("vigente", "aprobada", "propuesta", "declaracion")
#: Nivel de representabilidad -> estados del protocolo (apartado 2) compatibles.
REPRESENTABILITY = {"completa": ("representada",), "parcial": ("parcial",),
                    "no_representable": ("excluida_motor", "excluida_sin_cifra", "excluida_rango")}
EVIDENCE = ("oficial", "independiente", "partido", "hipotesis")
#: Nivel de coste (protocolo 4.1) -> origen de la evidencia. E0 = lista de costes vacia.
COST_LEVELS = {"E1": ("independiente",), "E2": ("oficial",), "E3": ("oficial", "independiente"),
               "E4": ("partido",)}
#: Protocolo 1.1: solo E1/E2 de naturaleza estatica declarada pueden ser centrales.
CENTRAL_LEVELS = ("E1", "E2")
FORMS = ("importe_fijo", "intensidad_pct_pib", "parametrico_con_coste")
USES = ("central", "sensibilidad")
COST_UNITS = ("millones_eur", "pct_pib")
BALANCE_EFFECTS = ("aumenta_gasto", "reduce_gasto", "aumenta_ingresos", "reduce_ingresos")
PRICE_BASES = ("corrientes_del_anio", "otra")
COST_NATURE = ("estatico", "con_respuestas", "no_declarado")
FINANCING = {"identificada": ("identificada_representada", "identificada_no_representable"),
             "parcial": ("identificada_representada", "identificada_no_representable"),
             "sin_identificar": ("declarada_sin_cuantificar", "no_especificada")}
DURATION_TYPES = ("permanente", "temporal", "escalonada")
PERSISTENCE = ("permanente", "temporal", "ligada_a_mandato", "no_determinada")
#: Como se obtiene la proporcion de un cambio parametrico a partir de su coste.
DENOMINATORS = ("pct_pib_de_la_fuente", "pib_de_la_fuente", "senda_comun")

PROFILE_KEYS = ("schema", "partido_id", "nombre", "estado", "areas")
AREA_KEYS = ("estado", "nota_de_revision", "medidas")
MEASURE_KEYS = ("policy_id", "grupo_id", "titulo", "estado", "tipo_evidencia", "concrecion", "fuente",
                "gobierno_responsable", "vigencia", "representabilidad", "instrumento", "magnitud",
                "evidencia", "costes", "financiacion", "duracion", "retardo", "mecanismo",
                "efectos_no_representados", "motivo_exclusion", "cuantificacion", "revision", "motivos_null")
SOURCE_KEYS = ("documento_id", "documento_sha256", "url", "fecha_documento", "pagina_pdf",
               "pagina_impresa", "apartado", "texto_literal")
REPRESENTABILITY_KEYS = ("nivel", "estado_protocolo")
INSTRUMENT_KEYS = ("motor", "descripcion")
MAGNITUDE_KEYS = ("valor", "unidad", "texto_original")
EVIDENCE_KEYS = ("propuesta", "coste", "mecanismo")
COST_KEYS = ("nivel", "importe", "unidad", "efecto_saldo", "anio", "base_precios", "naturaleza",
             "base_comparacion", "fuente")
COST_SOURCE_KEYS = ("organismo", "url", "pagina_o_tabla")
FINANCING_KEYS = ("estado", "estado_protocolo", "texto", "importe_meur")
DURATION_KEYS = ("tipo", "persistencia", "inicio", "fin", "calendario")
DELAY_KEYS = ("inicio_aplicacion", "retardo_anios", "descripcion")
QUANTIFICATION_KEYS = ("instrumento_motor", "forma", "uso", "trayectoria_pp", "importes_meur",
                       "denominador_estimacion", "senda", "metodo", "indice_coste")
REVIEW_KEYS = ("extraida_por", "fecha_extraccion", "verificada_por", "fecha_verificacion")


def _exact_keys(item: object, keys: tuple[str, ...], where: str) -> None:
    if not isinstance(item, Mapping):
        raise ValidationError(f"{where}: se esperaba un objeto")
    missing, unknown = sorted(set(keys) - set(item)), sorted(set(item) - set(keys))
    if missing or unknown:
        raise ValidationError(f"{where}: faltan {missing}, sobran {unknown}")


def _choice(value: object, options, where: str) -> None:
    if value not in options:
        raise ValidationError(f"{where}: {value!r} no esta en {sorted(options)}")


def _text(value: object, where: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise MissingValueError(f"{where}: falta el texto")


def _year(value: object, where: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or not 1978 <= value <= 2100:
        raise ValidationError(f"{where}: anio no valido {value!r}")


def _amount(value: object, where: str, *, non_negative: bool) -> None:
    """Un numero o un rango [bajo, alto]. Nunca un punto medio implicito."""
    values = value if isinstance(value, list) else [value]
    if isinstance(value, list) and len(value) != 2:
        raise ValidationError(f"{where}: un rango tiene dos extremos")
    numbers = [require_number(v, where) for v in values]
    if numbers != sorted(numbers):
        raise ValidationError(f"{where}: rango desordenado")
    if non_negative and numbers[0] < 0:
        raise ValidationError(f"{where}: el importe es positivo; el signo lo da efecto_saldo")


def _required_reasons(m: Mapping) -> set[str]:
    """Rutas de los valores desconocidos, que deben tener motivo."""
    unknown = set()

    def mark(path: str, value: object) -> None:
        if value is None:
            unknown.add(path)

    mark("fuente.fecha_documento", m["fuente"]["fecha_documento"])
    for key in REPRESENTABILITY_KEYS:
        mark(f"representabilidad.{key}", m["representabilidad"][key])
    for key in ("instrumento", "magnitud", "mecanismo", "efectos_no_representados"):
        mark(key, m[key])
    mark("evidencia.coste", m["evidencia"]["coste"])
    mark("evidencia.mecanismo", m["evidencia"]["mecanismo"])
    if not m["costes"]:
        unknown.add("costes")
    for index, cost in enumerate(m["costes"]):
        for key in ("anio", "base_precios"):
            mark(f"costes.{index}.{key}", cost[key])
    mark("financiacion.estado", m["financiacion"]["estado"])
    duration = m["duracion"]
    for key in ("tipo", "persistencia", "inicio"):
        mark(f"duracion.{key}", duration[key])
    if duration["tipo"] == "temporal":
        mark("duracion.fin", duration["fin"])
    if duration["tipo"] == "escalonada":
        mark("duracion.calendario", duration["calendario"])
    for key in ("inicio_aplicacion", "retardo_anios"):
        mark(f"retardo.{key}", m["retardo"][key])
    return unknown


def _validate_source(m: Mapping, where: str, documents: Mapping, archive: Mapping, party: str) -> None:
    source = m["fuente"]
    _exact_keys(source, SOURCE_KEYS, f"{where}.fuente")
    for key in ("documento_id", "url", "apartado", "texto_literal"):
        _text(source[key], f"{where}.fuente.{key}")
    document = documents.get(source["documento_id"])
    if document is None:
        raise ValidationError(f"{where}: documento no registrado {source['documento_id']!r}")
    if document["partido_id"] not in (None, party):
        raise ValidationError(f"{where}: el documento es de otro partido")
    if source["pagina_pdf"] is not None and (not isinstance(source["pagina_pdf"], int) or source["pagina_pdf"] < 1):
        raise ValidationError(f"{where}: pagina_pdf no valida")
    if m["tipo_evidencia"] != "programa":
        return
    # Un programa solo se cita desde el original archivado, con pagina y huella.
    entry = archive.get(source["documento_id"])
    if entry is None or entry["estado"] != "archivado":
        raise MissingValueError(f"{where}: el programa no esta archivado")
    if entry["partido_id"] != party:
        raise ValidationError(f"{where}: programa archivado de otro partido")
    if source["pagina_pdf"] is None:
        raise MissingValueError(f"{where}: falta la pagina del PDF")
    if source["documento_sha256"] != entry["sha256"]:
        raise ValidationError(f"{where}: la huella no es la del programa archivado")
    if entry["paginas_pdf"] is not None and source["pagina_pdf"] > entry["paginas_pdf"]:
        raise ValidationError(f"{where}: pagina fuera del documento")


def _validate_state(m: Mapping, where: str) -> None:
    state, kind = m["estado"], m["tipo_evidencia"]
    _choice(state, STATES, f"{where}.estado")
    _choice(kind, EVIDENCE_TYPES, f"{where}.tipo_evidencia")
    _choice(m["concrecion"], CONCRETENESS, f"{where}.concrecion")
    legal = state in ("vigente", "aprobada")
    if legal == (kind == "programa"):
        raise ValidationError(f"{where}: estado {state!r} incompatible con evidencia {kind!r}")
    if kind == "ejecucion" and state != "vigente":
        raise ValidationError(f"{where}: una ejecucion se registra como vigente")
    if not legal and (state == "declaracion") != (m["concrecion"] == "aspiration"):
        raise ValidationError(f"{where}: declaracion y aspiration van juntas")
    if legal:
        for key in ("gobierno_responsable", "vigencia"):
            _text(m[key], f"{where}.{key}")


def _validate_costs(m: Mapping, where: str) -> None:
    if not isinstance(m["costes"], list):
        raise ValidationError(f"{where}.costes: se esperaba una lista")
    for index, cost in enumerate(m["costes"]):
        here = f"{where}.costes.{index}"
        _exact_keys(cost, COST_KEYS, here)
        _choice(cost["nivel"], COST_LEVELS, f"{here}.nivel")
        _amount(cost["importe"], f"{here}.importe", non_negative=True)
        _choice(cost["unidad"], COST_UNITS, f"{here}.unidad")
        _choice(cost["efecto_saldo"], BALANCE_EFFECTS, f"{here}.efecto_saldo")
        _choice(cost["naturaleza"], COST_NATURE, f"{here}.naturaleza")
        _text(cost["base_comparacion"], f"{here}.base_comparacion")
        if cost["anio"] is not None:
            _year(cost["anio"], f"{here}.anio")
        if cost["base_precios"] is not None:
            _choice(cost["base_precios"], PRICE_BASES, f"{here}.base_precios")
        _exact_keys(cost["fuente"], COST_SOURCE_KEYS, f"{here}.fuente")
        for key in COST_SOURCE_KEYS:
            _text(cost["fuente"][key], f"{here}.fuente.{key}")
    origin = m["evidencia"]["coste"]
    if not m["costes"]:
        if origin is not None:
            raise ValidationError(f"{where}: hay evidencia de coste sin ningun coste")
    elif origin is None or not any(origin in COST_LEVELS[c["nivel"]] for c in m["costes"]):
        raise ValidationError(f"{where}: evidencia.coste no corresponde a ningun coste listado")


def _validate_attributes(m: Mapping, where: str) -> None:
    instrument = m["instrumento"]
    if instrument is not None:
        _exact_keys(instrument, INSTRUMENT_KEYS, f"{where}.instrumento")
        _choice(instrument["motor"], (*INSTRUMENTS, "ninguno"), f"{where}.instrumento.motor")
        _text(instrument["descripcion"], f"{where}.instrumento.descripcion")
    magnitude = m["magnitud"]
    if magnitude is not None:
        _exact_keys(magnitude, MAGNITUDE_KEYS, f"{where}.magnitud")
        _amount(magnitude["valor"], f"{where}.magnitud.valor", non_negative=False)
        for key in ("unidad", "texto_original"):
            _text(magnitude[key], f"{where}.magnitud.{key}")

    evidence = m["evidencia"]
    _exact_keys(evidence, EVIDENCE_KEYS, f"{where}.evidencia")
    expected = "partido" if m["tipo_evidencia"] == "programa" else "oficial"
    if evidence["propuesta"] != expected:
        raise ValidationError(f"{where}: la evidencia de la propuesta debe ser {expected!r}")
    if evidence["coste"] is not None:
        _choice(evidence["coste"], ("oficial", "independiente", "partido"), f"{where}.evidencia.coste")
    if evidence["mecanismo"] is not None:
        _choice(evidence["mecanismo"], EVIDENCE, f"{where}.evidencia.mecanismo")

    financing = m["financiacion"]
    _exact_keys(financing, FINANCING_KEYS, f"{where}.financiacion")
    state, detail = financing["estado"], financing["estado_protocolo"]
    if state is None:
        if detail is not None or financing["importe_meur"] is not None:
            raise ValidationError(f"{where}: financiacion sin evaluar con detalle o importe")
    else:
        _choice(state, FINANCING, f"{where}.financiacion.estado")
        _choice(detail, FINANCING[state], f"{where}.financiacion.estado_protocolo")
        if state != "sin_identificar" or detail == "declarada_sin_cuantificar":
            _text(financing["texto"], f"{where}.financiacion.texto")
        if financing["importe_meur"] is not None:
            if state == "sin_identificar":
                raise ValidationError(f"{where}: sin identificar no admite importe")
            _amount(financing["importe_meur"], f"{where}.financiacion.importe_meur", non_negative=True)

    duration = m["duracion"]
    _exact_keys(duration, DURATION_KEYS, f"{where}.duracion")
    if duration["tipo"] is not None:
        _choice(duration["tipo"], DURATION_TYPES, f"{where}.duracion.tipo")
    if duration["persistencia"] is not None:
        _choice(duration["persistencia"], PERSISTENCE, f"{where}.duracion.persistencia")
    for key in ("inicio", "fin"):
        if duration[key] is not None:
            _year(duration[key], f"{where}.duracion.{key}")
    if duration["inicio"] and duration["fin"] and duration["fin"] < duration["inicio"]:
        raise ValidationError(f"{where}: la medida acaba antes de empezar")
    if duration["tipo"] == "permanente" and (
            duration["fin"] is not None or duration["persistencia"] not in (None, "permanente")):
        raise ValidationError(f"{where}: una medida permanente no tiene fin")
    if duration["tipo"] == "temporal" and duration["persistencia"] == "permanente":
        raise ValidationError(f"{where}: temporal con persistencia permanente")

    delay = m["retardo"]
    _exact_keys(delay, DELAY_KEYS, f"{where}.retardo")
    if delay["inicio_aplicacion"] is not None:
        _year(delay["inicio_aplicacion"], f"{where}.retardo.inicio_aplicacion")
    years = delay["retardo_anios"]
    if years is not None and (isinstance(years, bool) or not isinstance(years, int) or years < 0):
        raise ValidationError(f"{where}: retardo_anios no valido")

    effects = m["efectos_no_representados"]
    if effects is not None:
        if not isinstance(effects, list) or not effects:
            raise ValidationError(f"{where}: una lista vacia afirmaria que no hay efectos sin representar")
        for effect in effects:
            _text(effect, f"{where}.efectos_no_representados")


def _validate_representability(m: Mapping, where: str) -> None:
    item = m["representabilidad"]
    level, detail = item["nivel"], item["estado_protocolo"]
    if level is None:
        if detail is not None:
            raise ValidationError(f"{where}: estado del protocolo sin nivel")
    else:
        _choice(level, REPRESENTABILITY, f"{where}.representabilidad.nivel")
        _choice(detail, REPRESENTABILITY[level], f"{where}.representabilidad.estado_protocolo")
    if level in ("parcial", "no_representable"):
        _text(m["motivo_exclusion"], f"{where}.motivo_exclusion")
    elif m["motivo_exclusion"] is not None:
        raise ValidationError(f"{where}: motivo de exclusion sin exclusion")
    engine = None if m["instrumento"] is None else m["instrumento"]["motor"]
    if level in ("completa", "parcial"):
        if engine not in INSTRUMENTS:
            raise ValidationError(f"{where}: representable sin instrumento del motor")
        if m["cuantificacion"] is None:
            raise MissingValueError(f"{where}: sin cuantificacion es excluida_sin_cifra, no representada")
        if m["efectos_no_representados"] is None:
            raise MissingValueError(f"{where}: faltan los efectos que el motor no representa")
    if detail == "excluida_motor" and engine != "ninguno":
        raise ValidationError(f"{where}: excluida_motor exige instrumento 'ninguno'")


def _validate_quantification(m: Mapping, where: str) -> None:
    item = m["cuantificacion"]
    if item is None:
        return
    where = f"{where}.cuantificacion"
    _exact_keys(item, QUANTIFICATION_KEYS, where)
    if m["estado"] != "propuesta" or m["concrecion"] != "specific_commitment":
        raise ValidationError(f"{where}: solo se cuantifica una propuesta operativa "
                              "(lo vigente o aprobado va a la base comun)")
    if m["representabilidad"]["nivel"] not in ("completa", "parcial"):
        raise ValidationError(f"{where}: una medida no representable no tiene trayectoria")
    name = item["instrumento_motor"]
    if name not in INSTRUMENTS or name != m["instrumento"]["motor"]:
        raise ValidationError(f"{where}: instrumento no modelado o distinto del de la ficha: {name!r}")
    _text(item["metodo"], f"{where}.metodo")
    index = item["indice_coste"]
    if not isinstance(index, int) or not 0 <= index < len(m["costes"]):
        raise MissingValueError(f"{where}: la cifra no remite a ningun coste con fuente")
    cost = m["costes"][index]
    form, use = item["forma"], item["uso"]
    _choice(form, FORMS, f"{where}.forma")
    _choice(use, USES, f"{where}.uso")
    if cost["naturaleza"] == "con_respuestas":
        raise ValidationError(f"{where}: un coste con respuestas no es entrada del motor (doble contabilizacion)")
    if use == "central":
        if cost["nivel"] not in CENTRAL_LEVELS:
            raise ValidationError(f"{where}: {cost['nivel']} solo vale como sensibilidad")
        if cost["naturaleza"] != "estatico":
            raise ValidationError(f"{where}: naturaleza no declarada; solo sensibilidad")
    _validate_form(item, cost, name, where)


def _validate_path(path: object, where: str) -> None:
    if not isinstance(path, Mapping) or not path:
        raise MissingValueError(f"{where}: trayectoria vacia")
    for year, value in path.items():
        if not 2027 <= int(year) <= 2046:
            raise ValidationError(f"{where}: {year} fuera de 2027-2046")
        require_number(value, f"{where}.{year}")


def _validate_form(item: Mapping, cost: Mapping, name: str, where: str) -> None:
    form, denominator = item["forma"], item["denominador_estimacion"]
    unit = cost["unidad"]
    if form == "importe_fijo":
        # El motor recibe pp calculados al ejecutar con el PIB propio: aqui solo hay euros.
        if unit != "millones_eur" or item["trayectoria_pp"] is not None or denominator is not None:
            raise ValidationError(f"{where}: un importe fijo se guarda en euros, sin pp ni denominador")
        _validate_path(item["importes_meur"], f"{where}.importes_meur")
        if item["uso"] == "central" and (cost["anio"] is None or cost["base_precios"] != "corrientes_del_anio"):
            raise MissingValueError(f"{where}: sin anio y precios corrientes solo vale como sensibilidad")
    else:
        if item["importes_meur"] is not None:
            raise ValidationError(f"{where}: importes en euros solo en la forma importe_fijo")
        _validate_path(item["trayectoria_pp"], f"{where}.trayectoria_pp")
        limits = INSTRUMENTS[name]
        for year, value in item["trayectoria_pp"].items():
            if not limits.minimum <= value <= limits.maximum:
                raise ValidationError(f"{where}.{year}: {value} fuera de [{limits.minimum}, {limits.maximum}]")
    if form == "intensidad_pct_pib":
        if unit != "pct_pib" or denominator is not None:
            raise ValidationError(f"{where}: una intensidad se declara en % del PIB, sin conversion")
    if form == "parametrico_con_coste":
        _choice(denominator, DENOMINATORS, f"{where}.denominador_estimacion")
        if (denominator == "pct_pib_de_la_fuente") != (unit == "pct_pib"):
            raise ValidationError(f"{where}: el denominador no corresponde a la unidad del coste")
    if form == "parametrico_con_coste" and denominator == "senda_comun":
        _exact_keys(item["senda"], ("id", "variante"), f"{where}.senda")
        _choice(item["senda"]["id"], (SERIES_ID,), f"{where}.senda.id")
        _choice(item["senda"]["variante"], VARIANTS, f"{where}.senda.variante")
        if cost["anio"] is None:
            raise MissingValueError(f"{where}: sin anio la conversion queda pendiente")
        if item["uso"] == "central" and cost["base_precios"] != "corrientes_del_anio":
            raise MissingValueError(f"{where}: sin precios corrientes solo vale como sensibilidad")
    elif item["senda"] is not None:
        raise ValidationError(f"{where}: senda declarada sin usarla")


def validate_measure(m: Mapping, where: str, documents: Mapping, archive: Mapping, party: str) -> None:
    _exact_keys(m, MEASURE_KEYS, where)
    for key in ("policy_id", "titulo"):
        _text(m[key], f"{where}.{key}")
    _validate_state(m, where)
    _validate_source(m, where, documents, archive, party)
    _exact_keys(m["representabilidad"], REPRESENTABILITY_KEYS, f"{where}.representabilidad")
    _exact_keys(m["revision"], REVIEW_KEYS, f"{where}.revision")
    for key in ("extraida_por", "fecha_extraccion"):
        _text(m["revision"][key], f"{where}.revision.{key}")
    _validate_attributes(m, where)
    _validate_costs(m, where)
    _validate_representability(m, where)
    _validate_quantification(m, where)

    reasons = m["motivos_null"]
    if not isinstance(reasons, Mapping):
        raise ValidationError(f"{where}.motivos_null: se esperaba un objeto")
    required = _required_reasons(m)
    missing, surplus = sorted(required - set(reasons)), sorted(set(reasons) - required)
    if missing:
        raise MissingValueError(f"{where}: valores desconocidos sin motivo: {missing}")
    if surplus:
        raise ValidationError(f"{where}: motivos para valores que no faltan: {surplus}")
    for path, reason in reasons.items():
        _text(reason, f"{where}.motivos_null.{path}")


def protocol_class(measure: Mapping) -> str:
    """C1-C4 del apartado 2 del protocolo. Se deduce; no se escribe en la ficha."""
    if measure["estado"] in ("vigente", "aprobada"):
        return "C1"
    if measure["estado"] == "declaracion":
        return "C4"
    return "C2" if measure["cuantificacion"] is not None else "C3"


def validate_profile(profile: Mapping, areas: tuple[str, ...], documents: Mapping, archive: Mapping) -> None:
    party = profile.get("partido_id", "?")
    _exact_keys(profile, PROFILE_KEYS, party)
    if profile["schema"] != SCHEMA:
        raise ValidationError(f"{party}: se esperaba {SCHEMA}")
    _exact_keys(profile["areas"], areas, f"{party}.areas")
    seen: set[str] = set()
    for area, content in profile["areas"].items():
        where = f"{party}.{area}"
        _exact_keys(content, AREA_KEYS, where)
        _choice(content["estado"], AREA_STATES, f"{where}.estado")
        if content["estado"] == "pendiente_de_revision" and content["medidas"]:
            raise ValidationError(f"{where}: hay medidas en un area sin revisar")
        # "Revisada y sin medidas" (no especificado) no es lo mismo que "sin revisar".
        if content["estado"] == "revisada" and not content["medidas"] and not content["nota_de_revision"]:
            raise MissingValueError(f"{where}: 'no especificado' exige decir que material se reviso")
        for index, measure in enumerate(content["medidas"]):
            validate_measure(measure, f"{where}[{index}]", documents, archive, party)
            if measure["policy_id"] in seen:
                raise ValidationError(f"{where}: policy_id repetido {measure['policy_id']}")
            seen.add(measure["policy_id"])


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def catalog_areas(catalog: Mapping | None = None) -> tuple[str, ...]:
    return tuple(a["id"] for a in (catalog or _read(CATALOG))["areas"])


def load_documents() -> dict[str, dict]:
    return {d["id"]: d for d in _read(SOURCES)["documentos"]}


def load_profiles() -> dict[str, dict]:
    areas, documents, archive = catalog_areas(), load_documents(), load_registry()
    profiles = {}
    for path in sorted(PROFILES.glob("*.json")):
        profile = _read(path)
        validate_profile(profile, areas, documents, archive)
        profiles[profile["partido_id"]] = profile
    return profiles
