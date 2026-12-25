"""Ramas del laboratorio: datos y reglas de herencia. No simula (docs/DISENO_FASE_1.md §2-§5)."""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from types import MappingProxyType

from motor.inputs import INSTRUMENTS
from nucleo_contable.schema import ValidationError, require_number

from .escenarios import PERIODS
from .partidas import INSTRUMENTOS as CON_PARTIDA
from .partidas import nivel_observado, repartir

ROOT = Path(__file__).resolve().parents[1]
RAMAS = ROOT / "ramas"
SCHEMA = "rama_v1"
LEGISLATURAS = (2027, 2031, 2035, 2039, 2043)
ECONOMIAS = ("A", "B")
FIRST_YEAR, LAST_YEAR = LEGISLATURAS[0], int(PERIODS[-1])
TIPOS = ("sin_cambios", "usuario")
FINANCIACIONES = ("F0", "F1", "F2")
IMPUESTOS = ("iva", "irpf", "is", "cot_trab", "cot_emp")
#: La compensacion no puede ser el propio instrumento: la decision quedaria vacia.
# cot_trab actua como irpf: compensarla con IRPF se anula.
PROHIBIDAS = (("g", "F1"), ("irpf", "F2"), ("cot_trab", "F2"))
PARAMETROS = ("motor_parametros_v1", "motor_parametros_v3")
#: Procedencias admitidas: la interfaz muestra la divulgación de cada una.
PLANTILLAS = ("plantilla:pp", "plantilla:psoe")
_ID = re.compile(r"[a-z0-9_-]{1,64}")


def variantes() -> dict[str, str]:
    """id de cada variante de pensiones de la referencia -> fichero de escenario."""
    data = json.loads((ROOT / "comparacion" / "referencia_v3.json").read_text(encoding="utf-8"))
    return {s["id"]: s["fichero"] for s in data["escenarios"]}


@dataclass(frozen=True)
class Decision:
    id: str
    instrumento: str
    valor_pp: float
    inicio: int
    fin: int | None
    financiacion: str
    #: Rotulo de la partida de gasto. No entra en la huella.
    partida: str | None = None


def decisiones_partida(id: str, partida: str, valor_pp: float, inicio: int, fin: int | None,
                       financiacion: str) -> tuple[Decision, ...]:
    """Las decisiones `<id>-g` e `<id>-ig` de un cambio de `valor_pp` en una partida."""
    return tuple(Decision(f"{id}-{name}", name, value, inicio, fin, financiacion, partida)
                 for name, value in repartir(partida, valor_pp))


@dataclass(frozen=True)
class Revocacion:
    decision: str
    desde: int


@dataclass(frozen=True)
class Gobierno:
    legislatura: int
    tipo: str = "sin_cambios"
    nombre: str | None = None
    decisiones: tuple[Decision, ...] = ()
    revocaciones: tuple[Revocacion, ...] = ()


@dataclass(frozen=True)
class Rama:
    id: str
    nombre: str
    padre: Mapping[str, str] | None
    variante_pensiones: str
    parametros: str
    economias: Mapping[str, tuple[Gobierno, ...]]
    procedencia: tuple = ()

    @property
    def huella(self) -> str:
        """Solo el contenido economico: ni nombres, ni identificadores, ni padre."""
        content = {
            "schema": SCHEMA,
            "entorno": {"variante_pensiones": self.variante_pensiones, "parametros": self.parametros},
            "procedencia": list(self.procedencia),
            "economias": {e: sorted([d.instrumento, float(d.valor_pp), d.inicio, d.fin, d.financiacion]
                                    for d in vigentes(self, e)) for e in ECONOMIAS}}
        text = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(text.encode("utf-8")).hexdigest()


def vigentes(rama: Rama, economia: str) -> tuple[Decision, ...]:
    """Decisiones de una economia con `fin` efectivo: vencimiento o revocacion."""
    governments = rama.economias[economia]
    revoked = {r.decision: r.desde for g in governments for r in g.revocaciones}
    return tuple(
        replace(d, fin=min(LAST_YEAR if d.fin is None else d.fin, revoked.get(d.id, LAST_YEAR + 1) - 1))
        for g in governments for d in g.decisiones)


def compensacion(decision: Decision, rho: float) -> tuple[str, float] | None:
    """(instrumento, pp) que compensa la decision ese anio. rho = PIB_d / potencial nominal."""
    if decision.financiacion == "F0":
        return None
    z = decision.valor_pp
    tax = decision.instrumento in IMPUESTOS
    balance = z * rho if tax else -z  # saldo ex ante, pp del potencial
    if decision.financiacion == "F1":
        return "g", balance
    return "irpf", -z if tax else z / rho


def niveles(decisiones: Sequence[Decision], rho: Sequence[float]) -> dict[str, tuple[float, ...]]:
    """Nivel decidido por instrumento y periodo. `decisiones` son las de `vigentes`."""
    path = {name: [[] for _ in PERIODS] for name in INSTRUMENTS}
    for d in decisiones:
        for k, period in enumerate(PERIODS):
            if not d.inicio <= int(period) <= (LAST_YEAR if d.fin is None else d.fin):
                continue
            path[d.instrumento][k].append(d.valor_pp)
            offset = compensacion(d, rho[k])
            if offset:
                path[offset[0]][k].append(offset[1])
    # fsum: el resultado no depende del orden en que se aprobaron las medidas.
    return {name: tuple(math.fsum(values) for values in years) for name, years in path.items()}


def _keys(item: object, keys: tuple[str, ...], where: str, optional: tuple[str, ...] = ()) -> None:
    if not isinstance(item, Mapping):
        raise ValidationError(f"{where}: se esperaba un objeto")
    missing, unknown = sorted(set(keys) - set(item)), sorted(set(item) - set(keys) - set(optional))
    if missing or unknown:
        raise ValidationError(f"{where}: faltan {missing}, sobran {unknown}")


def _choice(value: object, options, where: str) -> None:
    if value not in options:
        raise ValidationError(f"{where}: {value!r} no esta en {sorted(options)}")


def _id(value: object, where: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValidationError(f"{where}: {value!r} no es un id valido (a-z, 0-9, '-', '_'; 1-64)")
    return value


def _year(value: object, first: int, last: int, where: str) -> int:
    if type(value) is not int or not first <= value <= last:
        raise ValidationError(f"{where}: {value!r} fuera de {first}-{last}")
    return value


def _list(value: object, where: str) -> list:
    if not isinstance(value, list):
        raise ValidationError(f"{where}: se esperaba una lista")
    return value


def _government(item: object, start: int, seen: dict[str, Decision], revoked: set[str], where: str) -> Gobierno:
    _keys(item, ("legislatura", "tipo", "nombre", "decisiones", "revocaciones"), where)
    if item["legislatura"] != start:
        raise ValidationError(f"{where}.legislatura: se esperaba {start}")
    _choice(item["tipo"], TIPOS, f"{where}.tipo")
    name = item["nombre"]
    if name is not None and not isinstance(name, str):
        raise ValidationError(f"{where}.nombre: se esperaba texto o null")
    raw_decisions = _list(item["decisiones"], f"{where}.decisiones")
    raw_revocations = _list(item["revocaciones"], f"{where}.revocaciones")
    if item["tipo"] == "sin_cambios" and (name is not None or raw_decisions or raw_revocations):
        raise ValidationError(f"{where}: un gobierno 'sin_cambios' no lleva nombre, decisiones ni revocaciones")
    end = min(start + 3, LAST_YEAR)
    decisions = []
    for index, raw in enumerate(raw_decisions):
        here = f"{where}.decisiones.{index}"
        _keys(raw, ("id", "instrumento", "valor_pp", "inicio", "fin", "financiacion"), here, ("partida",))
        key = _id(raw["id"], f"{here}.id")
        if key in seen:
            raise ValidationError(f"{here}.id: {key!r} repetido en la economia")
        _choice(raw["instrumento"], INSTRUMENTS, f"{here}.instrumento")
        value = require_number(raw["valor_pp"], f"{here}.valor_pp")
        if value == 0:
            raise ValidationError(f"{here}.valor_pp: una decision de 0 pp no decide nada")
        first = _year(raw["inicio"], start, end, f"{here}.inicio")
        last = None if raw["fin"] is None else _year(raw["fin"], first, LAST_YEAR, f"{here}.fin")
        _choice(raw["financiacion"], FINANCIACIONES, f"{here}.financiacion")
        item_partida = raw.get("partida")
        if item_partida is not None:
            _choice(raw["instrumento"], CON_PARTIDA, f"{here}.instrumento (con partida)")
            nivel_observado(item_partida, raw["instrumento"])  # rechaza partidas desconocidas o no evaluables
        # Con partida, F1 se admite: "mas de esto recortando otro gasto" es una pregunta legitima.
        if item_partida is None and (raw["instrumento"], raw["financiacion"]) in PROHIBIDAS:
            others = [f for f in FINANCIACIONES if (raw["instrumento"], f) not in PROHIBIDAS]
            raise ValidationError(f"{here}: {raw['instrumento']!r} no puede financiarse consigo mismo "
                                  "o con su equivalente "
                                  f"({raw['financiacion']}); usa {' o '.join(others)}")
        seen[key] = Decision(key, raw["instrumento"], value, first, last, raw["financiacion"], item_partida)
        decisions.append(seen[key])
    revocations = []
    for index, raw in enumerate(raw_revocations):
        here = f"{where}.revocaciones.{index}"
        _keys(raw, ("decision", "desde"), here)
        since = _year(raw["desde"], start, end, f"{here}.desde")
        target = seen.get(raw["decision"])
        if target is None:
            raise ValidationError(f"{here}: la decision {raw['decision']!r} no existe en esta economia")
        if target.id in revoked:
            raise ValidationError(f"{here}: {target.id!r} ya esta revocada")
        if not target.inicio < since <= (LAST_YEAR if target.fin is None else target.fin):
            raise ValidationError(f"{here}: {target.id!r} no esta vigente desde antes de {since}")
        revoked.add(target.id)
        revocations.append(Revocacion(target.id, since))
    return Gobierno(start, item["tipo"], name, tuple(decisions), tuple(revocations))


def rama_desde_dict(datos: Mapping, sellada: bool = True) -> Rama:
    """Con `sellada=False` es un borrador sin huella, que se calcula a partir del contenido."""
    _keys(datos, ("schema", "id", "nombre", "padre", "huella", "entorno", "economias", "procedencia"), "rama")
    _choice(datos["schema"], (SCHEMA,), "schema")
    _id(datos["id"], "id")
    if not isinstance(datos["nombre"], str) or not datos["nombre"].strip():
        raise ValidationError("nombre: falta el texto")
    parent = datos["padre"]
    if parent is not None:
        _keys(parent, ("id", "huella"), "padre")
        _id(parent["id"], "padre.id")
        parent = MappingProxyType(dict(parent))
    environment = datos["entorno"]
    _keys(environment, ("variante_pensiones", "parametros"), "entorno")
    _choice(environment["variante_pensiones"], variantes(), "entorno.variante_pensiones")
    _choice(environment["parametros"], PARAMETROS, "entorno.parametros")
    source = datos["procedencia"]
    if not isinstance(source, list) or source != [p for p in PLANTILLAS if p in source]:
        raise ValidationError(f"procedencia: solo se admiten, en orden y sin repetir, {list(PLANTILLAS)}")
    _keys(datos["economias"], ECONOMIAS, "economias")
    economies = {}
    for name in ECONOMIAS:
        items = _list(datos["economias"][name], f"economias.{name}")
        if len(items) != len(LEGISLATURAS):
            raise ValidationError(f"economias.{name}: hacen falta {len(LEGISLATURAS)} legislaturas")
        seen, revoked = {}, set()
        economies[name] = tuple(
            _government(item, start, seen, revoked, f"economias.{name}.{start}")
            for item, start in zip(items, LEGISLATURAS))
    rama = Rama(datos["id"], datos["nombre"], parent, environment["variante_pensiones"],
                environment["parametros"], MappingProxyType(economies), tuple(source))
    for name in ECONOMIAS:
        _limite_partidas(vigentes(rama, name), f"economias.{name}")
    if datos["huella"] != (rama.huella if sellada else None):
        raise ValidationError("huella: no coincide con el contenido de la rama")
    return rama


def _limite_partidas(decisiones: Sequence[Decision], where: str) -> None:
    """Los recortes acumulados de una partida no pueden superar lo que hoy se gasta en ella."""
    for key in sorted({(d.partida, d.instrumento) for d in decisiones if d.partida is not None}):
        same = [d for d in decisiones if (d.partida, d.instrumento) == key]
        limit = nivel_observado(*key)
        for year in range(FIRST_YEAR, LAST_YEAR + 1):
            total = math.fsum(d.valor_pp for d in same if d.inicio <= year <= d.fin)
            if total < -limit - 1e-9:
                raise ValidationError(f"{where}: {key[0]} ({key[1]}) en {year}: recorte de {-total:.3f} pp, "
                                      f"mayor que lo que se gasta ({limit:.3f} pp)")


def _decision_a_dict(decision: Decision) -> dict:
    data = asdict(decision)
    if decision.partida is None:
        del data["partida"]
    return data


def rama_a_dict(rama: Rama) -> dict:
    return {
        "schema": SCHEMA, "id": rama.id, "nombre": rama.nombre,
        "padre": None if rama.padre is None else dict(rama.padre), "huella": rama.huella,
        "entorno": {"variante_pensiones": rama.variante_pensiones, "parametros": rama.parametros},
        "economias": {name: [{**asdict(g), "decisiones": [_decision_a_dict(d) for d in g.decisiones],
                              "revocaciones": [asdict(r) for r in g.revocaciones]} for g in governments]
                      for name, governments in rama.economias.items()},
        "procedencia": list(rama.procedencia)}


def neutral(id: str, nombre: str, variante_pensiones: str = "cohortes_moderada_v2",
            parametros: str = "motor_parametros_v1") -> Rama:
    governments = tuple(Gobierno(year) for year in LEGISLATURAS)
    rama = Rama(id, nombre, None, variante_pensiones, parametros,
                MappingProxyType({name: governments for name in ECONOMIAS}))
    return rama_desde_dict(rama_a_dict(rama))


def derivar(origen: Rama, id: str, nombre: str, economia: str, *gobiernos: Gobierno) -> Rama:
    """Rama nueva que sustituye esas legislaturas de una economia; el origen no cambia."""
    _choice(economia, ECONOMIAS, "economia")
    if id == origen.id:
        raise ValidationError("una rama derivada necesita otro id")
    new = {g.legislatura: g for g in gobiernos}
    if len(new) < len(gobiernos):
        raise ValidationError("legislaturas repetidas: un solo gobierno por mandato")
    unknown = sorted(set(new) - set(LEGISLATURAS))
    if unknown:
        raise ValidationError(f"legislaturas desconocidas: {unknown}")
    governments = tuple(new.get(g.legislatura, g) for g in origen.economias[economia])
    rama = Rama(id, nombre, MappingProxyType({"id": origen.id, "huella": origen.huella}),
                origen.variante_pensiones, origen.parametros,
                MappingProxyType({**origen.economias, economia: governments}), origen.procedencia)
    return rama_desde_dict(rama_a_dict(rama))


def guardar(rama: Rama, carpeta: Path = RAMAS) -> Path:
    Path(carpeta).mkdir(parents=True, exist_ok=True)
    path = Path(carpeta) / f"{_id(rama.id, 'id')}.json"
    text = json.dumps(rama_a_dict(rama), indent=2, ensure_ascii=False) + "\n"
    try:
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    except FileExistsError:
        raise ValidationError(f"ya existe la rama {rama.id!r}: no se sobrescribe") from None
    return path


def cargar(id: str, carpeta: Path = RAMAS) -> Rama:
    path = Path(carpeta) / f"{_id(id, 'id')}.json"
    if not path.is_file():
        raise ValidationError(f"no existe la rama {id!r}")
    rama = rama_desde_dict(json.loads(path.read_text(encoding="utf-8")))
    if rama.id != id:
        raise ValidationError(f"el fichero {path.name} contiene la rama {rama.id!r}")
    return rama
