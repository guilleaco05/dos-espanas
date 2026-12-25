"""Plantillas de programa con paquetes inventados: los reales no se ejecutan antes de la batería."""

import json
import sys
import tempfile
import unittest
import zipfile
import io
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from comparacion import bateria, laboratorio, plantillas, ramas  # noqa: E402
from interfaz import servidor  # noqa: E402
from nucleo_contable.schema import ValidationError  # noqa: E402

INVENTADOS = {"paquetes": {"pp": {"central": [], "sensibilidad": [
    {"ficha": "pp-180", "instrumento": "iva", "forma": "parametrico", "signo": -1, "importe_meur": 3000,
     "anio_cifra": 2023, "pib_anio_cifra_meur": 1500000, "inicio": 2027,
     "lecturas_duracion": {"temporal": 2030, "permanente": None}}]},
    "psoe": {"central": [], "sensibilidad": [
        {"ficha": "psoe-032", "instrumento": "ig", "forma": "importe_fijo", "signo": 1,
         "importes_meur": {"2027": 4000, "2031": 6000}}]}}}


def borrador(*programas):
    base = ramas.rama_a_dict(ramas.neutral("neutral", "Neutral"))
    economias = base["economias"]
    for programa, economia in zip(programas, ("A", "B")):
        for d in plantillas.decisiones(programa):
            government = [g for g in economias[economia] if g["legislatura"] <= d["inicio"]][-1]
            government["tipo"] = "usuario"
            government["decisiones"].append(d)
    return {"id": "con-plantilla", "nombre": "Prueba", "padre": None, "entorno": base["entorno"],
            "economias": economias, "procedencia": sorted(f"plantilla:{p}" for p in programas)}


class Plantillas(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = tempfile.TemporaryDirectory()
        path = Path(cls.folder.name) / "paquetes.json"
        path.write_text(json.dumps(INVENTADOS), encoding="utf-8")
        cls.patch = mock.patch.object(plantillas, "PAQUETES", path)
        cls.patch.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.patch.stop()
        cls.folder.cleanup()

    def test_no_aparecen_antes_de_ejecutar_la_bateria(self) -> None:
        with mock.patch.object(plantillas, "disponibles", lambda: False):
            self.assertEqual(servidor.config()["plantillas"], [])
            with self.assertRaises(ValidationError):
                servidor.plantilla({"programa": "pp"})

    def test_la_plantilla_copia_los_niveles_por_legislatura(self) -> None:
        levels = {(d["instrumento"], d["inicio"], d["fin"]) for d in plantillas.decisiones("pp")}
        self.assertEqual(levels, {("iva", 2027, 2030)})
        self.assertEqual([d["inicio"] for d in plantillas.decisiones("psoe")], [2027, 2031])
        self.assertIn("1 de ", plantillas.rotulo("psoe"))

    def test_un_resultado_con_plantilla_lleva_toda_la_divulgacion(self) -> None:
        answer = servidor.ejecutar({"rama": borrador("pp", "psoe"), "origen": None})
        shown = answer["divulgacion"]
        self.assertEqual(len(shown["rotulos"]), 2)
        for key in ("cobertura", "desigualdades", "exclusiones"):
            self.assertTrue(shown[key], key)
        self.assertEqual(shown["estado"], "experimental_no_validado")
        self.assertTrue(all("efecto no evaluado" in t for t in shown["exclusiones"]))
        # 3 variantes x 2 parámetros x 3 financiaciones, y la inversión pública en sus dos extremos.
        self.assertEqual(shown["rango"]["ejecutadas"] + len(shown["rango"]["excluidas"]), 18 * 2 * 2)
        self.assertNotIn("gdp_real_meur_2025", shown["sin_canal"])
        _, data = servidor.exportar({"rama": borrador("pp", "psoe")})
        names = {n.split("/", 1)[1] for n in zipfile.ZipFile(io.BytesIO(data)).namelist()}
        self.assertLessEqual({"divulgacion.json", "informe_cobertura.md", "matriz_canales.csv"}, names)

    def test_la_procedencia_no_se_pierde_al_derivar_ni_se_usa_en_la_consola(self) -> None:
        branch = servidor.borrador(borrador("pp"))
        child = ramas.derivar(branch, "hija", "Hija", "B", ramas.Gobierno(2027))
        self.assertEqual(child.procedencia, ("plantilla:pp",))
        self.assertNotEqual(branch.huella, ramas.rama_desde_dict(
            {**ramas.rama_a_dict(branch), "procedencia": [], "huella": None}, sellada=False).huella)
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(ramas, "RAMAS", Path(folder)):
            ramas.guardar(branch, Path(folder))
            with mock.patch.object(laboratorio, "cargar", lambda name: branch), self.assertRaises(SystemExit):
                laboratorio.main(["--rama", "con-plantilla"])
            hija = {**borrador(), "id": "sin-rastro", "padre": {"id": branch.id, "huella": branch.huella}}
            with self.assertRaises(ValidationError):
                servidor.guardar({"rama": hija})

    def test_un_manifiesto_ajeno_o_antiguo_no_habilita_las_plantillas(self) -> None:
        good = {"registro": {"ficheros": {}}, "commit_congelado": "abc"}
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(bateria, "SALIDA", Path(folder)), \
                mock.patch.object(bateria, "REGISTRO", Path(folder) / "registro.json"), \
                mock.patch.object(bateria, "commit_etiquetado", lambda: "abc"):
            bateria.REGISTRO.write_text(json.dumps(good["registro"]), encoding="utf-8")
            manifest = Path(folder) / "manifiesto.json"
            self.assertFalse(plantillas.disponibles())
            for content, expected in ((good, True), ({}, False), ({**good, "commit_congelado": "viejo"}, False),
                                      ({**good, "registro": {"ficheros": {"x": "0"}}}, False)):
                manifest.write_text(json.dumps(content), encoding="utf-8")
                self.assertIs(plantillas.disponibles(), expected, content)

    def test_el_rotulo_dice_si_la_plantilla_se_ha_modificado(self) -> None:
        intact = servidor.borrador(borrador("pp"))
        self.assertNotIn("no coincide", plantillas.divulgacion(intact)["rotulos"][0])
        invented = servidor.borrador({**borrador(), "procedencia": ["plantilla:pp"]})
        self.assertIn("no coincide", plantillas.divulgacion(invented)["rotulos"][0])

    def test_una_procedencia_inventada_se_rechaza(self) -> None:
        with self.assertRaises(ValidationError):
            servidor.borrador({**borrador(), "procedencia": ["plantilla:otra"]})


if __name__ == "__main__":
    unittest.main()
