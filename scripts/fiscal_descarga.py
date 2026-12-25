"""Originales de la calculadora y del inventario de reformas (bloque 15, docs/DATOS_FISCALES.md)."""

from __future__ import annotations

from descarga_comun import save, write_manifest
from exterior_descarga import ROOT

BASE = ROOT / "data" / "raw" / "fiscal_v1"
AEAT = "https://sede.agenciatributaria.gob.es/AEAT/Contenidos_Comunes/La_Agencia_Tributaria/Estadisticas/Publicaciones/sites/"
MOTIVO = "Calculo propio de recaudacion (Fase 4)"

#: partida de la parte estatal -> pagina de la estadistica 2024
DEDUCCIONES = {
    "547": "jrubik56d32f5b8dbef553b8a74cb95d4e063fbbe271af",
    "552": "jrubik4accd3c5b6d94c8c68425380fe216c81a4aab493",
    "560": "jrubikf355ed965e08f07aa09ae3b59e6c8a116539c8b3f",
    "562": "jrubik7e6e45736458663a99da0364d84414544cff7b44",
    "549": "jrubik7d7140c8a3693ae48c78ec1d1566bfcd73134660",
    "567": "jrubikf3c1b915914010acbd47adaa37b915fb648d0f271",
    "607": "jrubikf39eaeb578567dc2cd2021a99ffdd9d3d3e35c054",
    "608": "jrubik75d28460d178d2b68f656ea54dfe681ddd45d672",
}
#: fichero -> (carpeta, organismo, url, texto exigido, fecha de publicacion)
OTROS = {
    "is_cifra_negocios_2024.html": (
        "aeat", "AEAT", AEAT + "sociedadesdc/2024/jrubikf30861914def8abeb5cacaca634cf84f197d0ced2.html",
        b"Cifra de Negocio", None),
    "iva_base_21_2024.html": (
        "aeat", "AEAT", AEAT + "ivapartidas/2024/jrubik52719b4226d7bc75bce2625cd17826639fd621c0.html",
        b"21%", None),
    "epf_73781_2025.json": (
        "ine", "INE", "https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/73781?nult=1", b"Precios corrientes", None),
    "boe_lirpf.html": ("boe", "BOE", "https://www.boe.es/buscar/doc.php?id=BOE-A-2006-20764",
                       b"Referencias posteriores", None),
    "boe_liva.html": ("boe", "BOE", "https://www.boe.es/buscar/doc.php?id=BOE-A-1992-28740",
                      b"Referencias posteriores", None),
    "boe_lis.html": ("boe", "BOE", "https://www.boe.es/buscar/doc.php?id=BOE-A-2014-12328",
                     b"Referencias posteriores", None),
    "hacienda_presentacion_2022-09-29.pdf": (
        "estimaciones", "Ministerio de Hacienda",
        "https://www.hacienda.gob.es/GabineteMinistro/notas%20prensa/2022/s.e.hacienda/"
        "29-09-22-presentacion-paquete-medidas-fiscales-2023.pdf", b"%PDF", "2022-09-29"),
    "pge2023_informe_economico_financiero.pdf": (
        "estimaciones", "Ministerio de Hacienda",
        "https://www.sepg.pap.hacienda.gob.es/Presup/PGE2023Proyecto/MaestroDocumentos/PGE-ROM/doc/3/1/3/2/"
        "N_23_A_A_1_3_2_3.PDF", b"%PDF", None),
}


def main() -> int:
    for code, page in DEDUCCIONES.items():
        save(BASE, "fiscal_v1", "aeat", f"irpf_deduccion_{code}_2024.html", f"irpf_{code}",
             AEAT + f"irpf/2024/{page}.html", "AEAT", b"Ejercicio 2024", MOTIVO)
    for name, (folder, body, url, required, published) in OTROS.items():
        save(BASE, "fiscal_v1", folder, name, name.rsplit(".", 1)[0], url, body, required, MOTIVO, published)
    write_manifest(BASE, "fiscal_v1", "scripts/fiscal_descarga.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
