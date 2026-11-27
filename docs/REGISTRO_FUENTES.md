# Registro de fuentes oficiales P0.1

**Corte:** 27-11-2026. El registro legible se deriva de [`data/source_registry.json`](../data/source_registry.json), que es el artefacto estructurado de referencia. Una entrada `resource_verified` significa que se comprobó que la URL oficial describe el recurso indicado; no significa que se haya descargado ni que sus observaciones estén normalizadas.

## Resultado de la comprobación

| Organismo | Recursos localizados | Formato o acceso comprobado | Estado para `data/raw/` |
|---|---:|---|---|
| INE | 10 | INEbase, tablas, notas con anexos y metodología | Sin descarga: DNS de terminal bloqueado. |
| Banco de España | 2 | Catálogo de CSV/ZIP, Boletín Estadístico y nota PDE | Sin descarga: binario no recuperable desde entorno. |
| IGAE | 2 | Página de operaciones SEC y XLS mensuales | Sin descarga: binario no recuperable desde entorno. |
| AEAT | 1 | Informe anual y anexos | Sin descarga: binario no recuperable desde entorno. |
| AIReF | 1 | Datalab / observatorios | Localizado; separar estimación de observación. |
| Eurostat | 2 | Data Browser, códigos `nama_10_gdp` y `gov_10dd_edpt1` | Localizado; exportación pendiente. |
| Seguridad Social | 2 | PX-Web y XLS históricos | Localizado; descarga pendiente. |
| MITECO | 2 | Balance e inventario GEI | Localizado; balance no ofrece base online según metodología. |
| Vivienda | 1 | Portal del Observatorio de Vivienda y Suelo | Pendiente de confirmar tabla concreta. |
| Economía/Comercio | 1 | DataComex/DataInvex | Localizado; consulta/exportación pendiente. |
| Sanidad | 2 | Portal EGSP y PDF SISLE | PDF directo identificado; descarga fallida por DNS. |
| Educación | 2 | Portales de gasto y profesorado | Localizado; XLS pendiente. |
| OCDE | 1 | Data Explorer, `DSD_PDB@DF_PDB` | Localizado; exportación pendiente. |
| FMI | 1 | WEO octubre 2026 | Localizado; historia y previsión deben segregarse. |
| Comisión Europea | 1 | página país y PDF de previsión | PDF directo identificado; descarga fallida por DNS. |

## Recursos prioritarios y reproducibilidad

| Uso | Recurso oficial exacto | Identificador confirmado | Instrucción de obtención |
|---|---|---|---|
| PIB y demanda anual comparables | [Eurostat `nama_10_gdp`](https://ec.europa.eu/eurostat/databrowser/product/page/nama_10_gdp__custom_9746894) | `nama_10_gdp` | Seleccionar España, unidad, indicador SEC y periodo; exportar con metadatos y flags. |
| Déficit y deuda comparables | [Eurostat `gov_10dd_edpt1`](https://ec.europa.eu/eurostat/databrowser/bookmark/0651a76b-701a-4e85-8c0f-f08ba8fd98f1?lang=en) | `gov_10dd_edpt1` | Seleccionar S.13, B.9/deuda PDE, unidad y años; conservar flags. |
| Cuentas españolas | [INE CNTR](https://www.ine.es/dyngs/INEbase/es/operacion.htm?c=Estadistica_C&cid=1254736164439&idp=1254735576581&menu=resultados) | operación INEbase `1254736164439` | Descargar tablas detalladas originales y metodología; no usar solo la nota. |
| EPA | [INE EPA resultados](https://www.ine.es/dyngs/INEbase/operacion.htm?c=Estadistica_C&cid=1254736176918&idp=1254735976595&menu=resultados) | operación INEbase `1254736176918` | Elegir la serie vigente/recalculada; guardar metadatos de base poblacional y CNAE. |
| AAPP SEC | [IGAE — operaciones no financieras](https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadNacional/Publicaciones/paginas/datosadminestado.aspx) | SEC 2010 | Descargar las hojas de recursos, empleos y saldo por subsector; registrar vintage. |
| Series financieras y fiscales | [BdE — descargas completas](https://www.bde.es/webbe/es/estadisticas/recursos/descargas-completas.html) | catálogo del Boletín Estadístico | Descargar ZIP y catálogo CSV juntos; los códigos se toman del catálogo, no se adivinan. |
| Afiliación | [TGSS PX-Web](https://w6.seg-social.es/PXWeb/pxweb/ES/) | base PX-Web | Exportar consulta definida y su metadato; elegir media o último día, no mezclarlos. |
| Energía | [MITECO — balance](https://www.miteco.gob.es/es/energia/estrategia-normativa/balances/balances/informe-balance-energetico-de-espana.html) | no confirmado | Guardar PDF/tablas de la edición y su condición provisional/final. |
| GEI | [MITECO — Inventario GEI](https://www.miteco.gob.es/es/calidad-y-evaluacion-ambiental/temas/sistema-espanol-de-inventario-sei-/inventario-gases-efecto-invernadero.html) | edición 2026, serie 1990-2024 | Descargar CRT/tablas de una misma edición; no mezclar ediciones reestimadas. |
| Sanidad | [SISLE diciembre 2025 rectificado](https://vsf-iwsold-pro-portal.sanidad.gob.es/estadEstudios/estadisticas/inforRecopilaciones/docs/LISTAS_PUBLICACION_Dic_2025_rectificado.pdf) | SISLE-SNS | Guardar el PDF y el registro de rectificación; extraer solo variables comparables. |
| Educación | [Series de profesorado](https://www.educacionfpydeportes.gob.es/servicios-al-ciudadano/estadisticas/no-universitaria/profesorado/estadistica/series.html) | no confirmado | Descargar XLS de series y metodología; no confundir datos avance y detallados. |
| Productividad de contraste | [OCDE Productivity database](https://data-explorer.oecd.org/vis?df%5Bag%5D=OECD.SDD.TPS&df%5Bds%5D=dsDisseminateFinalDMZ&df%5Bid%5D=DSD_PDB%40DF_PDB&lc=en) | `DSD_PDB@DF_PDB` | Exportar selección explícita de España, medida, unidad y periodo. |

## Restricciones y decisiones

1. La terminal no resolvió `servicios.ine.es` ni el endpoint de Firecrawl. Por tanto, no se ha escrito ningún fichero de datos original ficticio ni se ha calculado hash alguno.
2. Las URLs de páginas con enlaces a XLS/ZIP no se presentan como URL directa de fichero: el binario permanece `null` hasta capturarlo desde la descarga real.
3. AIReF, FMI y Comisión Europea contienen previsiones y/o nowcasts. Se catalogan para documentación y puente temporal, nunca como observaciones sin marcar su tipo.
4. Los códigos Eurostat y OCDE incluidos se verificaron en los propios recursos. Los códigos de BdE, INE, IGAE y otros no se inventarán: se extraerán del catálogo o tabla que acompañe a la descarga.
