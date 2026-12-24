"""Preparacion de la extraccion: fichas, archivo de programas, senda de PIB y legislacion comun.

Las medidas y documentos de estas pruebas son FICTICIOS: solo comprueban el validador.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from comparacion import citas, documental, perfiles, programas, segmentos
from comparacion.pib_nominal import VARIANTS, load_path, pct_of_gdp
from nucleo_contable.schema import MissingValueError, ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import comparacion_documental  # noqa: E402
import extraccion_construye as extraccion  # noqa: E402
import pib_nominal_construye as builder  # noqa: E402

ERRORS = (MissingValueError, ValidationError)
HASH = "a" * 64


def read(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


DOCUMENTS = {"doc_ficticio": {"id": "doc_ficticio", "partido_id": "pp"},
             "norma_ficticia": {"id": "norma_ficticia", "partido_id": None},
             "doc_ajeno": {"id": "doc_ajeno", "partido_id": "psoe"}}
ARCHIVE = {"doc_ficticio": {"estado": "archivado", "partido_id": "pp", "sha256": HASH, "paginas_pdf": 10}}


def complete() -> dict:
    """Medida ficticia con todos los datos."""
    return {
        "policy_id": "ficticia-1", "grupo_id": None, "titulo": "t",
        "estado": "propuesta", "tipo_evidencia": "programa", "concrecion": "specific_commitment",
        "fuente": {"documento_id": "doc_ficticio", "documento_sha256": HASH, "url": "https://example.org",
                   "fecha_documento": "2026-01-01", "pagina_pdf": 3, "pagina_impresa": None,
                   "apartado": "1.2", "texto_literal": "texto ficticio"},
        "gobierno_responsable": None, "vigencia": None,
        "representabilidad": {"nivel": "completa", "estado_protocolo": "representada"},
        "instrumento": {"motor": "iva", "descripcion": "ficticio"},
        "magnitud": {"valor": 1000, "unidad": "millones_eur", "texto_original": "t"},
        "evidencia": {"propuesta": "partido", "coste": "independiente", "mecanismo": "hipotesis"},
        "costes": [{"nivel": "E1", "importe": 1000, "unidad": "millones_eur", "efecto_saldo": "aumenta_ingresos",
                    "anio": 2027, "base_precios": "corrientes_del_anio", "naturaleza": "estatico",
                    "base_comparacion": "ficticia",
                    "fuente": {"organismo": "o", "url": "https://example.org", "pagina_o_tabla": "t1"}}],
        "financiacion": {"estado": "sin_identificar", "estado_protocolo": "no_especificada",
                         "texto": None, "importe_meur": None},
        "duracion": {"tipo": "permanente", "persistencia": "permanente", "inicio": 2027, "fin": None,
                     "calendario": None},
        "retardo": {"inicio_aplicacion": 2027, "retardo_anios": 0, "descripcion": None},
        "mecanismo": "catalogo: iva", "efectos_no_representados": ["ficticio"], "motivo_exclusion": None,
        "cuantificacion": {"instrumento_motor": "iva", "forma": "parametrico_con_coste", "uso": "central",
                           "trayectoria_pp": {"2027": 0.05}, "importes_meur": None,
                           "denominador_estimacion": "senda_comun",
                           "senda": {"id": "pib_nominal_v1", "variante": "central"},
                           "metodo": "m", "indice_coste": 0},
        "revision": {"extraida_por": "prueba", "fecha_extraccion": "2026-11-29",
                     "verificada_por": None, "fecha_verificacion": None},
        "motivos_null": {},
    }


def incomplete() -> dict:
    """Solo se conoce la cita. Nada se rellena: cada hueco lleva su motivo."""
    m = complete()
    m.update(concrecion="directional_commitment", instrumento=None, magnitud=None, costes=[], mecanismo=None,
             efectos_no_representados=None, cuantificacion=None,
             representabilidad={"nivel": None, "estado_protocolo": None},
             evidencia={"propuesta": "partido", "coste": None, "mecanismo": None},
             financiacion={"estado": None, "estado_protocolo": None, "texto": None, "importe_meur": None},
             duracion={"tipo": None, "persistencia": None, "inicio": None, "fin": None, "calendario": None},
             retardo={"inicio_aplicacion": None, "retardo_anios": None, "descripcion": None})
    m["fuente"]["fecha_documento"] = None
    m["motivos_null"] = {path: "no consta en el texto ficticio" for path in (
        "fuente.fecha_documento", "representabilidad.nivel", "representabilidad.estado_protocolo",
        "instrumento", "magnitud", "mecanismo", "efectos_no_representados", "evidencia.coste",
        "evidencia.mecanismo", "costes", "financiacion.estado", "duracion.tipo", "duracion.persistencia",
        "duracion.inicio", "retardo.inicio_aplicacion", "retardo.retardo_anios")}
    return m


def check(measure: dict, archive: dict = ARCHIVE) -> None:
    perfiles.validate_measure(measure, "prueba", DOCUMENTS, archive, "pp")


def changed(base=complete, /, **paths) -> dict:
    """changed(**{"fuente.url": None}) cambia solo esa ruta."""
    measure = base()
    for path, value in paths.items():
        target = measure
        *parents, leaf = path.split(".")
        for part in parents:
            target = target[int(part)] if isinstance(target, list) else target[part]
        target[leaf] = value
    return measure


class Fichas(unittest.TestCase):
    def reject(self, *measures: dict) -> None:
        for number, measure in enumerate(measures):
            with self.subTest(caso=number), self.assertRaises(ERRORS):
                check(measure)

    def test_acepta_ficha_completa_e_incompleta(self) -> None:
        check(complete())
        check(incomplete())
        self.assertEqual(perfiles.protocol_class(complete()), "C2")
        self.assertEqual(perfiles.protocol_class(incomplete()), "C3")

    def test_ninguna_clave_se_puede_omitir_ni_anadir(self) -> None:
        for key in perfiles.MEASURE_KEYS:
            measure = complete()
            del measure[key]
            self.reject(measure)
        self.reject({**complete(), "ideologia": "x"}, {**complete(), "multiplicador": 1.2},
                    changed(**{"fuente.extra": 1}))

    def test_cada_hueco_exige_motivo_y_no_sobran_motivos(self) -> None:
        for path in incomplete()["motivos_null"]:
            measure = incomplete()
            del measure["motivos_null"][path]
            with self.subTest(path=path), self.assertRaises(MissingValueError):
                check(measure)
        self.reject({**incomplete(), "motivos_null": {**incomplete()["motivos_null"], "magnitud": " "}},
                    {**complete(), "motivos_null": {"magnitud": "sobra"}})

    def test_la_cita_es_obligatoria(self) -> None:
        self.reject(*(changed(incomplete, **{f"fuente.{k}": None})
                      for k in ("documento_id", "url", "apartado", "texto_literal", "pagina_pdf",
                                "documento_sha256")))

    def test_un_programa_exige_el_original_archivado(self) -> None:
        pending = {"doc_ficticio": {**ARCHIVE["doc_ficticio"], "estado": "pendiente_de_archivo"}}
        for archive in ({}, pending):
            with self.assertRaises(MissingValueError):
                check(complete(), archive)
        self.reject(changed(**{"fuente.documento_sha256": "b" * 64}), changed(**{"fuente.pagina_pdf": 11}),
                    changed(**{"fuente.documento_id": "no_registrado"}),
                    changed(**{"fuente.documento_id": "doc_ajeno"}))

    def test_estado_y_evidencia_coherentes(self) -> None:
        law = changed(incomplete, estado="vigente", tipo_evidencia="legislacion", gobierno_responsable="g",
                      vigencia="v", **{"fuente.documento_id": "norma_ficticia", "evidencia.propuesta": "oficial"})
        check(law)
        self.assertEqual(perfiles.protocol_class(law), "C1")
        statement = changed(incomplete, estado="declaracion", concrecion="aspiration")
        check(statement)
        self.assertEqual(perfiles.protocol_class(statement), "C4")
        self.reject({**law, "gobierno_responsable": None}, {**law, "tipo_evidencia": "programa"},
                    changed(incomplete, estado="vigente"), changed(incomplete, estado="declaracion"),
                    changed(incomplete, concrecion="aspiration"),
                    changed(**{"evidencia.propuesta": "oficial"}), changed(estado="anunciada"))

    def test_una_norma_vigente_no_se_cuantifica_como_paquete(self) -> None:
        measure = changed(estado="aprobada", tipo_evidencia="legislacion", gobierno_responsable="g",
                          vigencia="v", **{"evidencia.propuesta": "oficial"})
        self.reject(measure)

    def test_coste_sin_fuente_o_con_signo_ambiguo(self) -> None:
        self.reject(changed(**{"costes.0.fuente": {"organismo": "o", "url": "", "pagina_o_tabla": "t"}}),
                    changed(**{"costes.0.importe": -5}), changed(**{"costes.0.importe": [3, 1]}),
                    changed(**{"costes.0.nivel": "E0"}), changed(**{"evidencia.coste": "partido"}),
                    changed(**{"evidencia.coste": "hipotesis"}),
                    changed(incomplete, **{"evidencia.coste": "oficial"}))

    def test_un_rango_se_admite_sin_punto_medio(self) -> None:
        check(changed(**{"costes.0.importe": [800, 1200], "magnitud.valor": [800, 1200]}))

    def test_solo_e1_y_e2_estaticos_son_centrales(self) -> None:
        for level, origin in (("E1", "independiente"), ("E2", "oficial")):
            check(changed(**{"costes.0.nivel": level, "evidencia.coste": origin}))
        for level, origin in (("E3", "oficial"), ("E4", "partido")):
            measure = changed(**{"costes.0.nivel": level, "evidencia.coste": origin})
            self.reject(measure)
            measure["cuantificacion"]["uso"] = "sensibilidad"
            check(measure)
        ambiguous = changed(**{"costes.0.naturaleza": "no_declarado"})
        self.reject(ambiguous)
        ambiguous["cuantificacion"]["uso"] = "sensibilidad"
        check(ambiguous)

    def test_un_coste_con_respuestas_nunca_entra(self) -> None:
        for use in ("central", "sensibilidad"):
            self.reject(changed(**{"costes.0.naturaleza": "con_respuestas", "cuantificacion.uso": use}))

    def test_el_coste_citado_debe_existir(self) -> None:
        self.reject(changed(**{"cuantificacion.indice_coste": 4}), changed(**{"costes.0.nivel": "E0"}))

    def test_importe_fijo_se_guarda_en_euros(self) -> None:
        fixed = {"cuantificacion.forma": "importe_fijo", "cuantificacion.trayectoria_pp": None,
                 "cuantificacion.denominador_estimacion": None, "cuantificacion.senda": None,
                 "cuantificacion.importes_meur": {"2027": 1000, "2046": 1000}}
        check(changed(**fixed))
        check(changed(**{**fixed, "cuantificacion.importes_meur": {"2035": 900000}}))  # el rango se mira al ejecutar
        undated = changed(**{**fixed, "costes.0.anio": None})
        undated["motivos_null"] = {"costes.0.anio": "la fuente no da el anio"}
        self.reject(undated)
        undated["cuantificacion"]["uso"] = "sensibilidad"
        check(undated)
        self.reject(changed(**{**fixed, "cuantificacion.trayectoria_pp": {"2027": 0.05}}),
                    changed(**{**fixed, "cuantificacion.importes_meur": {}}),
                    changed(**{**fixed, "costes.0.unidad": "pct_pib"}),
                    changed(**{"cuantificacion.importes_meur": {"2027": 1000}}))

    def test_intensidad_en_pct_del_pib_se_conserva(self) -> None:
        share = {"costes.0.unidad": "pct_pib", "cuantificacion.forma": "intensidad_pct_pib",
                 "cuantificacion.denominador_estimacion": None, "cuantificacion.senda": None}
        check(changed(**share))
        self.reject(changed(**{**share, "costes.0.unidad": "millones_eur"}),
                    changed(**{**share, "cuantificacion.denominador_estimacion": "pib_de_la_fuente"}))

    def test_conversion(self) -> None:
        self.reject(changed(**{"cuantificacion.trayectoria_pp": {"2027": 5.0}}),
                    changed(**{"cuantificacion.trayectoria_pp": {"2026": 0.5}}),
                    changed(**{"cuantificacion.trayectoria_pp": {}}),
                    changed(**{"cuantificacion.instrumento_motor": "irpf"}),
                    changed(**{"cuantificacion.denominador_estimacion": "pct_pib_de_la_fuente",
                               "cuantificacion.senda": None}),
                    changed(**{"cuantificacion.senda": None}),
                    changed(**{"cuantificacion.senda": {"id": "otra", "variante": "central"}}),
                    changed(concrecion="directional_commitment"))

    def test_protocolo_1_1_admite_la_senda_comun_hasta_2046(self) -> None:
        for year in (2028, 2029, 2046):
            check(changed(**{"costes.0.anio": year}))

    def test_representabilidad_y_motivo_de_exclusion(self) -> None:
        partial = changed(representabilidad={"nivel": "parcial", "estado_protocolo": "parcial"},
                          motivo_exclusion="un componente queda fuera")
        check(partial)
        excluded = changed(incomplete, instrumento={"motor": "ninguno", "descripcion": "alquiler"},
                           representabilidad={"nivel": "no_representable", "estado_protocolo": "excluida_motor"},
                           motivo_exclusion="sin palanca")
        for path in ("instrumento", "representabilidad.nivel", "representabilidad.estado_protocolo"):
            del excluded["motivos_null"][path]
        check(excluded)
        self.reject({**partial, "motivo_exclusion": None}, changed(motivo_exclusion="sin exclusion"),
                    {**excluded, "motivo_exclusion": None}, changed(cuantificacion=None),
                    changed(efectos_no_representados=[]),
                    changed(**{"representabilidad.estado_protocolo": "excluida_motor"}),
                    {**excluded, "instrumento": {"motor": "iva", "descripcion": "x"}},
                    {**excluded, "cuantificacion": complete()["cuantificacion"]})

    def test_financiacion_y_duracion(self) -> None:
        check(changed(financiacion={"estado": "parcial", "estado_protocolo": "identificada_no_representable",
                                    "texto": "t", "importe_meur": 100}))
        check(changed(**{"duracion.tipo": "escalonada", "duracion.calendario": "rampa ficticia"}))
        self.reject(changed(**{"financiacion.importe_meur": 100}),
                    changed(**{"financiacion.estado": "identificada"}),
                    changed(financiacion={"estado": "identificada", "estado_protocolo": "identificada_representada",
                                          "texto": None, "importe_meur": None}),
                    changed(**{"duracion.fin": 2030}), changed(**{"duracion.tipo": "temporal"}),
                    changed(**{"duracion.tipo": "escalonada"}), changed(**{"retardo.retardo_anios": -1}))


class Perfiles(unittest.TestCase):
    def test_los_dos_perfiles_se_extraen_con_las_mismas_areas_y_sin_cuantificar(self) -> None:
        loaded = perfiles.load_profiles()
        self.assertEqual(set(loaded), {"psoe", "pp"})
        self.assertEqual({p["schema"] for p in loaded.values()}, {"perfil_v2"})
        self.assertEqual(tuple(loaded["psoe"]["areas"]), tuple(loaded["pp"]["areas"]))
        for party, profile in loaded.items():
            self.assertEqual({a["estado"] for a in profile["areas"].values()}, {"revisada"})
            for area in profile["areas"].values():
                for measure in area["medidas"]:
                    self.assertTrue(measure["policy_id"].startswith(party + "-"))
                    self.assertEqual(measure["tipo_evidencia"], "programa")
                    # Extraer no es cuantificar ni dar por revisada una ficha.
                    self.assertIsNone(measure["cuantificacion"])
                    self.assertEqual(measure["revision"]["verificada_por"], extraccion.REVIEWER)
                    self.assertIn("no independiente", extraccion.REVIEWER)
                    self.assertIn(measure["representabilidad"]["nivel"], (None, "no_representable"))
                    for cost in measure["costes"]:
                        self.assertEqual((cost["nivel"], cost["naturaleza"]), ("E4", "no_declarado"))

    def test_no_especificado_exige_nota_y_pendiente_no_admite_medidas(self) -> None:
        for state, measures in (("revisada", []), ("pendiente_de_revision", [complete()])):
            profile = copy.deepcopy(perfiles.load_profiles()["pp"])
            profile["areas"]["iva"] = {"estado": state, "nota_de_revision": None, "medidas": measures}
            with self.assertRaises(ERRORS):
                perfiles.validate_profile(profile, perfiles.catalog_areas(), DOCUMENTS, ARCHIVE)


class ArchivoDeProgramas(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        self.registry = self.folder / "registro.json"
        data = read("politicas/programas_v1.json")
        for entry in data["programas"]:  # partir siempre de un registro sin archivar
            entry.update({key: None for key in (*programas.ARCHIVE_KEYS, "paginas_pdf", "evidencia_convocatoria")},
                         estado="pendiente_de_archivo")
        self.registry.write_text(json.dumps(data), encoding="utf-8")

    def store(self, document: str, content: bytes) -> dict:
        source = self.folder / "entrada.pdf"
        source.write_bytes(content)
        return programas.archive(self.registry, document, source, downloaded_on="2026-11-29",
                                 method="descarga_manual_navegador", downloaded_by="prueba",
                                 call_evidence="prueba", root=self.folder)

    def test_el_registro_real_es_de_la_misma_convocatoria(self) -> None:
        registry = programas.load_registry()
        self.assertEqual(sorted(e["partido_id"] for e in registry.values()), ["pp", "psoe"])
        for entry in registry.values():
            self.assertEqual(entry["convocatoria"], programas.CALL)
            self.assertTrue(entry["intentos_de_descarga"])
        self.assertTrue(set(registry) <= set(perfiles.load_documents()))

    def test_los_originales_archivados_coinciden_y_sin_ambos_no_se_extrae(self) -> None:
        registry = programas.load_registry()
        archived = [e for e in registry.values() if e["estado"] == "archivado"]
        if not all((ROOT / e["fichero"]).is_file() for e in archived):
            self.skipTest("los PDF originales no se versionan y no estan en este equipo")
        self.assertEqual(programas.verify_files(registry), [])
        if len(archived) < 2:
            with self.assertRaises(MissingValueError):
                programas.require_both_archived(registry)
            for profile in perfiles.load_profiles().values():
                self.assertFalse(any(a["medidas"] for a in profile["areas"].values()))

    def test_archiva_con_huella_y_exige_los_dos(self) -> None:
        content = b"%PDF-1.7 ficticio"
        entry = self.store("pp_programa_2026", content)
        self.assertEqual(entry["sha256"], hashlib.sha256(content).hexdigest())
        self.assertEqual((self.folder / entry["fichero"]).read_bytes(), content)
        self.assertIsNone(entry["fecha_publicacion"])
        with self.assertRaises(MissingValueError):
            programas.require_both_archived(programas.load_registry(self.registry), self.folder)
        self.store("psoe_programa_29n2026", content + b" 2")
        registry = programas.load_registry(self.registry)
        programas.require_both_archived(registry, self.folder)
        (self.folder / entry["fichero"]).write_bytes(b"%PDF alterado")
        self.assertEqual(programas.verify_files(registry, self.folder), ["pp_programa_2026"])
        with self.assertRaises(ValidationError):
            programas.require_both_archived(registry, self.folder)

    def test_rechaza_pagina_de_bloqueo_sobrescritura_y_documento_no_previsto(self) -> None:
        before = self.registry.read_bytes()
        with self.assertRaises(ValidationError):
            self.store("psoe_programa_29n2026", b"<html>Incapsula</html>")
        with self.assertRaises(ValidationError):
            self.store("otro", b"%PDF")
        other_call = json.loads(before)
        other_call["programas"][0]["convocatoria"]["denominacion"] = "Generales de 2023"
        with self.assertRaises(ValidationError):
            programas.validate_entry(other_call["programas"][0])
        self.assertEqual(self.registry.read_bytes(), before)
        self.store("pp_programa_2026", b"%PDF 1")
        with self.assertRaises(ValidationError):
            self.store("pp_programa_2026", b"%PDF 2")


class SendaDePib(unittest.TestCase):
    def test_se_reconstruye_desde_los_originales(self) -> None:
        stored = (builder.OUT / "senda_pib_nominal.csv").read_text(encoding="utf-8")
        self.assertEqual(builder.render_csv(builder.build_rows(1690012.0)), stored)
        manifest = read("data/processed/pib_nominal_v1/manifest.json")
        for path, digest in manifest["insumos_sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), digest, path)

    def test_ancla_observada_y_encadenamiento(self) -> None:
        path = load_path()
        self.assertEqual(sorted(path), list(range(2025, 2047)))
        self.assertEqual(float(path[2025]["pib_nominal_meur"]), 1690012.0)
        for year in range(2026, 2047):
            row = path[year]
            expected = float(path[year - 1]["pib_nominal_meur"]) * (
                1 + float(row["crecimiento_real_pct"]) / 100) * (1 + float(row["deflactor_pct"]) / 100)
            self.assertAlmostEqual(float(row["pib_nominal_meur"]), expected, delta=1.0)

    def test_naturaleza_declarada_y_sin_estimaciones_presentadas_como_oficiales(self) -> None:
        for variant in VARIANTS:
            for year, row in load_path(variant).items():
                if year == 2025:
                    continue
                self.assertNotIn("proyeccion_oficial", row["naturaleza_nivel"])
                self.assertEqual(row["naturaleza_nivel"], "estimacion_propia" if year >= 2029
                                 else "calculo_propio_sobre_prevision_oficial")
                self.assertEqual(row["naturaleza_deflactor"], "supuesto_propio" if year >= 2029
                                 else "prevision_oficial")

    def test_variantes_comparten_el_tramo_con_prevision(self) -> None:
        central = load_path()
        for variant in VARIANTS[1:]:
            other = load_path(variant)
            self.assertTrue(all(other[y]["pib_nominal_meur"] == central[y]["pib_nominal_meur"]
                                for y in range(2025, 2029)))
            self.assertNotEqual(other[2046]["pib_nominal_meur"], central[2046]["pib_nominal_meur"])

    def test_no_depende_del_motor_ni_de_la_politica(self) -> None:
        for path in ("scripts/pib_nominal_construye.py", "comparacion/pib_nominal.py"):
            source = (ROOT / path).read_text(encoding="utf-8")
            self.assertNotIn("from motor", source, path)
            self.assertNotIn("import motor", source, path)

    def test_conversion_y_errores(self) -> None:
        gdp = float(load_path()[2027]["pib_nominal_meur"])
        self.assertAlmostEqual(pct_of_gdp(gdp / 100, 2027, price_basis="corrientes_del_anio"), 1.0)
        for year, basis, variant in ((2047, "corrientes_del_anio", "central"), (2027, "otra", "central"),
                                     (2027, "corrientes_del_anio", "alta")):
            with self.assertRaises(ERRORS):
                pct_of_gdp(1.0, year, price_basis=basis, variant=variant)


class LegislacionComun(unittest.TestCase):
    LIST = read("politicas/legislacion_comun_v1.json")
    SCREEN = list(csv.DictReader((ROOT / "data/processed/legislacion_v1/criba_rdl.csv")
                                 .read_text(encoding="utf-8").splitlines()))
    ARCHIVED = {d["id"] for d in read("data/raw/legislacion/manifest.json")["descargas"]}

    def test_la_criba_esta_completa_y_dentro_del_corte(self) -> None:
        numbers = {r["numero"] for r in self.SCREEN}
        self.assertTrue({f"{n}/2026" for n in range(1, 46)} <= numbers)
        for row in self.SCREEN:
            self.assertLessEqual(row["fecha_boe"], self.LIST["fecha_corte"])
            self.assertLessEqual(row["fecha_acuerdo_boe"], self.LIST["fecha_corte"])

    def test_cada_rdl_esta_incluido_descartado_con_motivo_o_derogado(self) -> None:
        cited = {i for n in self.LIST["normas"] for i in n["boe_ids"]}
        included = {r["numero"] for r in self.SCREEN if r["boe_id"] in cited}
        self.assertTrue(all(n["relevancia"]["detalle"] for n in self.LIST["normas"]))
        skipped = [x["numero"] for x in self.LIST["rdl_no_seleccionados"]]
        repealed = {r["numero"] for r in self.SCREEN if r["acuerdo_congreso"] == "derogación"}
        self.assertEqual(len(skipped), len(set(skipped)))
        self.assertTrue(all(x["motivo"] for x in self.LIST["rdl_no_seleccionados"]))
        self.assertFalse(included & set(skipped) or included & repealed or set(skipped) & repealed)
        self.assertEqual(included | set(skipped) | repealed, {r["numero"] for r in self.SCREEN})

    def test_validacion_coincide_con_los_acuerdos_del_congreso(self) -> None:
        by_id = {r["boe_id"]: r for r in self.SCREEN}
        for norm in self.LIST["normas"]:
            states = {by_id[i]["acuerdo_congreso"] for i in norm["boe_ids"] if i in by_id}
            if states:
                expected = ("sin_acuerdo_publicado_al_corte" if norm["validacion"] == "pendiente"
                            else "convalidación")
                self.assertEqual(states, {expected}, norm["id"])
            else:
                self.assertEqual(norm["validacion"], "no_aplica", norm["id"])

    def test_seguimiento_de_los_rdl_42_a_45(self) -> None:
        tracked = {x["numero"]: x for x in self.LIST["seguimiento_rdl_pendientes"]}
        self.assertEqual(sorted(tracked), ["42/2026", "43/2026", "44/2026", "45/2026"])
        by_number = {r["numero"]: r for r in self.SCREEN}
        for number, item in tracked.items():
            self.assertEqual(item["boe_id"], by_number[number]["boe_id"])
            self.assertEqual(item["fecha_publicacion"], by_number[number]["fecha_boe"])
            self.assertEqual(by_number[number]["acuerdo_congreso"], "sin_acuerdo_publicado_al_corte")
            xml = (ROOT / f"data/raw/legislacion/boe/{item['boe_id']}.xml").read_text(encoding="utf-8")
            effective = re.search(r"<fecha_vigencia>(\d{8})</fecha_vigencia>", xml).group(1)
            self.assertTrue(item["entrada_en_vigor"].startswith(
                f"{effective[:4]}-{effective[4:6]}-{effective[6:]}"), number)
            self.assertTrue(item["efectos"] and item["situacion_parlamentaria"] and item["tratamiento"])

    def test_cada_norma_esta_archivada_y_no_trae_cifras(self) -> None:
        identifiers = [n["id"] for n in self.LIST["normas"]]
        self.assertEqual(len(identifiers), len(set(identifiers)))
        for norm in self.LIST["normas"]:
            self.assertTrue(set(norm["boe_ids"]) <= self.ARCHIVED, norm["id"])
            self.assertIn(norm["area"], ("fiscal", "laboral", "pensiones", "gasto"))
            self.assertIn(norm["estado"], ("vigente", "aprobada"))
            self.assertIn(norm["tratamiento"], ("ya_en_motor", "requiere_coste", "sin_canal",
                                                "vence_antes_de_2027"))
            self.assertIsNone(norm["coste"], norm["id"])
            self.assertEqual(norm["motivo_sin_coste"] is None,
                             norm["tratamiento"] in ("ya_en_motor", "vence_antes_de_2027"), norm["id"])
            if norm["tratamiento"] == "vence_antes_de_2027":
                self.assertFalse(norm["alcanza_2027"], norm["id"])
            if norm["estado"] == "aprobada":
                self.assertGreaterEqual(norm["efectos_desde"], "2027", norm["id"])


class Protocolo(unittest.TestCase):
    def test_la_version_vigente_coincide_con_su_huella_registrada(self) -> None:
        versions = {v["version"]: v for v in read("politicas/protocolo_registro.json")["versiones"]}
        for name, item in versions.items():
            content = (ROOT / item["fichero"]).read_bytes().replace(b"\r\n", b"\n")
            self.assertEqual(hashlib.sha256(content).hexdigest(), item["sha256_lf"], name)
        current = versions["protocolo-1.3"]
        self.assertEqual(current["estado"], "vigente")
        self.assertTrue(current["programas_leidos_al_registrar"])


def row_profile(party: str, *measures: dict, state: str = "revisada") -> dict:
    return {"partido_id": party, "areas": {"iva": {"estado": state, "nota_de_revision": "prueba",
                                                   "medidas": list(measures)}}}


class ComparacionDocumental(unittest.TestCase):
    def pair(self) -> dict:
        first, second, third = complete(), incomplete(), incomplete()
        second["policy_id"], third["policy_id"] = "ficticia-2", "ficticia-3"
        third.update(representabilidad={"nivel": "no_representable", "estado_protocolo": "excluida_motor"})
        return {"pp": row_profile("pp", first, second), "psoe": row_profile("psoe", third)}

    REVIEWED = {"estado": "revisada", "grupos": [
        {"id": "g1", "policy_ids": {"pp": ["ficticia-1"], "psoe": ["ficticia-3"]}, "justificacion": "prueba"}]}

    def test_no_compara_con_un_partido_a_medias(self) -> None:
        profiles = self.pair()
        profiles["psoe"] = row_profile("psoe", state="pendiente_de_revision")
        for case in (profiles, {"pp": self.pair()["pp"]}):
            with self.assertRaises(MissingValueError):
                documental.table(case, self.REVIEWED)

    def test_sin_equivalencias_revisadas_no_hay_diferencias(self) -> None:
        with self.assertRaises(MissingValueError):
            documental.table(self.pair(), {"estado": "pendiente", "grupos": []})

    def test_tabla_distingue_sin_evaluar_y_no_puntua(self) -> None:
        rows = {r["policy_id"]: r for r in documental.table(self.pair(), self.REVIEWED)}
        self.assertEqual((rows["ficticia-1"]["comparacion"], rows["ficticia-1"]["cuantificada"]), ("comun", "central"))
        self.assertEqual(rows["ficticia-2"]["comparacion"], "sin_equivalente_identificado")
        self.assertEqual((rows["ficticia-2"]["financiacion"], rows["ficticia-2"]["representabilidad"],
                          rows["ficticia-2"]["requiere_ampliar_motor"]), ("sin_evaluar",) * 3)
        gaps = documental.engine_gaps(list(rows.values()))
        self.assertEqual([r["policy_id"] for r in gaps], ["ficticia-3"])
        header = documental.render_csv(list(rows.values())).splitlines()[0]
        self.assertEqual(header.split(","), list(documental.COLUMNS))
        self.assertFalse({"puntuacion", "ganador", "indice"} & set(documental.COLUMNS))

    def test_una_medida_comun_exige_a_los_dos(self) -> None:
        for group in ({"pp": ["ficticia-1"], "psoe": []}, {"pp": ["ficticia-3"], "psoe": ["ficticia-1"]}):
            bad = {"estado": "revisada", "grupos": [{"id": "g", "policy_ids": group, "justificacion": "x"}]}
            with self.assertRaises(ValidationError):
                documental.table(self.pair(), bad)


class Citas(unittest.TestCase):
    PAGE = "Primera linea con una inver-\nsion    publica de 10 por ciento.\n\uFB01scal"

    def test_solo_deshace_la_maquetacion(self) -> None:
        self.assertTrue(citas.quote_on_page(self.PAGE, "una inversion publica de 10 por ciento."))
        self.assertTrue(citas.quote_on_page(self.PAGE, "fiscal"))
        for wrong in ("una inversion publica de 11 por ciento.", "una inversion de 10 por ciento", " "):
            self.assertFalse(citas.quote_on_page(self.PAGE, wrong), wrong)

    def test_la_cita_debe_estar_en_su_pagina(self) -> None:
        measure = complete()
        measure["fuente"].update(pagina_pdf=2, texto_literal="una inversion publica")
        self.assertEqual(citas.failed_quotes([measure], {"doc_ficticio": ["otra", self.PAGE]}), [])
        self.assertEqual(citas.failed_quotes([measure], {"doc_ficticio": [self.PAGE, "otra"]}), ["ficticia-1"])


class Segmentacion(unittest.TestCase):
    def test_une_guiones_de_corte_tambien_en_titulares(self) -> None:
        self.assertEqual(citas.normalise("ESPA-\nÑA y presupues-\n\nto"), "ESPAÑA y presupuesto")

    def test_la_cita_puede_continuar_en_la_pagina_siguiente_pero_no_empezar_en_ella(self) -> None:
        pages = segmentos.clean_pages(["uno dos\n12", "tres cuatro\n13"], segmentos.PP)
        self.assertEqual(pages, ["uno dos", "tres cuatro"])
        self.assertTrue(segmentos.quote_spans(pages, 1, "dos tres"))
        self.assertFalse(segmentos.quote_spans(pages, 1, "tres cuatro"))
        self.assertFalse(segmentos.quote_spans(pages, 1, "dos cuatro"))

    def test_un_artefacto_declarado_debe_existir(self) -> None:
        with self.assertRaises(ValidationError):
            segmentos.body("texto", ("no está",))

    def test_numeros_superpuestos(self) -> None:
        self.assertTrue(segmentos._decorated("11300", 130))
        self.assertTrue(segmentos._decorated("887", 87))
        self.assertFalse(segmentos._decorated("131", 130))
        self.assertFalse(segmentos._decorated("2026", 26))

    def test_ningun_punto_puede_quedar_sin_destino(self) -> None:
        codes = {"fichas": [{"number": 1}], "fuera": {2: "x"}, "repetidas": {}, "no_publicadas": []}
        extraccion._check_coverage(codes, 2, "prueba")
        for total, extra in ((3, {}), (2, {"fuera": {1: "x", 2: "x"}}), (2, {"repetidas": {3: 1}})):
            with self.assertRaises(ValidationError):
                extraccion._check_coverage({**codes, **extra}, total, "prueba")


#: Con esta version de poppler las fichas no se reconstruyen identicas (cambian apartados y paginas).
POPPLER_SIN_RECONSTRUCCION = "26.09.0"
#: Modo de pdftotext con el que esa version localiza todas las citas guardadas.
MODO_DE_CITAS = {"psoe": "-raw", "pp": "-layout"}


def archived_programs(case: unittest.TestCase) -> dict:
    registry = programas.load_registry()
    if shutil.which("pdftotext") is None or not all((ROOT / e["fichero"]).is_file() for e in registry.values()):
        case.skipTest("faltan pdftotext o los PDF originales, que no se versionan")
    programas.verify_files(registry)
    return registry


class CitasReales(unittest.TestCase):
    def test_cada_cita_guardada_esta_en_su_pagina(self) -> None:
        registry = archived_programs(self)
        for party, mode in MODO_DE_CITAS.items():
            profile = read(f"politicas/perfiles/{party}.json")
            measures = [m for area in profile["areas"].values() for m in area["medidas"]]
            self.assertTrue(measures, party)
            document = measures[0]["fuente"]["documento_id"]
            raw = subprocess.run(["pdftotext", "-enc", "UTF-8", mode, str(ROOT / registry[document]["fichero"]), "-"],
                                 capture_output=True, check=True).stdout.decode("utf-8")
            pages = [segmentos.body(page) for page in raw.split("\f")[:-1]]
            missing = [m["policy_id"] for m in measures if not segmentos.quote_spans(
                pages, m["fuente"]["pagina_pdf"], m["fuente"]["texto_literal"])]
            self.assertEqual(missing, [], party)


class ExtraccionReal(unittest.TestCase):
    """Reconstruye las fichas desde los PDF archivados y comprueba cada cita."""

    def test_las_fichas_y_la_comparacion_se_reproducen(self) -> None:
        archived_programs(self)
        version = subprocess.run(["pdftotext", "-v"], capture_output=True, text=True).stderr
        if POPPLER_SIN_RECONSTRUCCION in version:
            self.skipTest(f"poppler {POPPLER_SIN_RECONSTRUCCION} no reconstruye las fichas; ver CitasReales")
        self.reproduce()

    def test_las_fichas_se_reproducen_conservando_las_citas(self) -> None:
        archived_programs(self)
        self.reproduce(keep=True)

    def reproduce(self, keep: bool = False) -> None:
        files, _ = extraccion.outputs(keep)
        for path, content in files.items():
            self.assertEqual(path.read_text(encoding="utf-8"), content, path.name)
        for name, content in comparacion_documental.build().items():
            stored = comparacion_documental.OUTPUT / name
            self.assertEqual(stored.read_text(encoding="utf-8"), content, name)


if __name__ == "__main__":
    unittest.main()
