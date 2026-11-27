# Dos Españas — Registro inicial de fuentes

**Corte de revisión:** 27-11-2026.  
Este registro identifica fuentes primarias para construir la base de datos. No todas las series tienen la misma fecha de referencia. No se debe presentar este conjunto como una fotografía estadística simultánea.

## 1. Datos macroeconómicos y demográficos

| Variable / uso | Fuente oficial | Último dato identificado en esta revisión | Periodo / publicación | Observaciones |
|---|---|---:|---|---|
| Población, estructura por edad y nacionalidad | [INE — Censo Anual de Población 2026](https://www.ine.es/dyngs/Prensa/es/Censo22026.htm) | 49.618.622 habitantes | 01-01-2026; publicado 24-11-2026 | Censo anual; usar como stock demográfico de referencia. |
| PIB nominal y composición sectorial | [INE — Contabilidad Nacional Anual 2023–2025](https://www.ine.es/dyngs/Prensa/CNA2025.htm) | PIB 2025: 1.690.012 millones € | 2025 avance; publicado 18-09-2026 | El INE cifra crecimiento real de 2025 en 2,6%. No confundir PIB con RNB. |
| Coyuntura del PIB | [INE — Contabilidad Nacional Trimestral, T3 2026](https://www.ine.es/dyngs/Prensa/avCNTR3T26.htm) | +2,7% interanual real; +0,6% intertrimestral | T3 2026; publicado 30-10-2026 | Avance, sujeto a revisión. Incluye demanda, empleo, remuneraciones y productividad. |
| Mercado laboral | [INE — EPA T3 2026](https://www.ine.es/dyngs/Prensa/EPA3T26.htm) | Paro 10,18%; 22.852.600 ocupados | T3 2026; publicado 27-10-2026 | Guardar también activos, horas, sexo, edad y CCAA cuando se usen. |
| Inflación | [INE — IPC octubre 2026](https://www.ine.es/dyngs/Prensa/IPC1026.htm) | IPC anual 4,9%; subyacente 3,1% | Oct-2026; publicado 13-11-2026 | Diferenciar IPC nacional de IAPC armonizado. |
| Coste laboral y salarios | [INE — ETCL T2 2026](https://www.ine.es/dyngs/Prensa/ETCL2T26.htm) | Coste laboral 3.388,15 €/trabajador/mes; +4,0% anual | T2 2026; publicado 17-09-2026 | Añadir series históricas, desestacionalizadas y por actividad. |
| Hogares | [INE — Estadística Continua de Población T3 2026](https://www.ine.es/dyngs/Prensa/es/ECP3T26.htm) | 19.953.529 hogares | 01-10-2026; publicado nov-2026 | Dato provisional. No sustituye a la población censal. |
| Proyección demográfica de hogares | [INE — Proyección de hogares 2026–2041](https://www.ine.es/dyngs/Prensa/PROH20262041.htm) | +2,18 millones de hogares proyectados 2026–2041 | Publicado 17-06-2026 | Es una proyección condicional a tendencias actuales, no una predicción segura. |
| Pobreza y condiciones de vida | [INE — Encuesta de Condiciones de Vida 2025](https://www.ine.es/dyngs/Prensa/es/ECV2025.htm) | AROPE 25,7%; ingreso medio por persona 15.620 € (dato de renta 2024) | ECV 2025; publicado 05-02-2026 | AROPE y renta tienen periodos de referencia distintos; conservar metadatos. |

## 2. Finanzas públicas y marco macroeconómico

| Variable / uso | Fuente oficial | Último dato identificado | Periodo / publicación | Observaciones |
|---|---|---:|---|---|
| Deuda pública | [Banco de España — Deuda AAPP T2 2026](https://www.bde.es/wbe/es/noticias-eventos/actualidad-banco-espana/deuda-aapp-2026t2.html) | 101,4% del PIB | T2 2026; publicado 30-09-2026 | Usar definición PDE y desagregación por subsectores. |
| Previsiones macroeconómicas | [Banco de España — Proyecciones T3 2026](https://www.bde.es/wbe/es/publicaciones/analisis-economico-investigacion/proyecciones-macro-informe-trimestral/proyecciones-e-informe-trimestral-de-la-economia-espanola-tercer-trimestre-2026.html) | Proyección de crecimiento PIB 2026 2,6% y 2027 2,2% | T3 2026; publicado nov-2026 | Es una previsión oficial, no dato observado ni parámetro causal de política. |
| Sostenibilidad y reglas fiscales | [AIReF — Ejecución presupuestaria, deuda y regla de gasto 2026](https://www.airef.es/es/centro-documental/informes/informe-sobre-la-ejecucion-presupuestaria-la-deuda-publica-y-la-regla-de-gasto-de-las-aapp-2026/) | Gasto neto de medidas de ingresos estimado en 6,4%, frente al 3,5% de la senda comprometida, según el informe | 15-07-2026 | Supervisor fiscal independiente. Descargar informe y anexos para parámetros y riesgos. |
| Presupuestos iniciales | [AIReF — Presupuestos iniciales AAPP 2026](https://www.airef.es/es/centro-documental/informes/informe-sobre-los-presupuestos-iniciales-de-las-aapp-2026/) | Previsión AIReF de déficit 2,6% PIB en 2026 en ese informe | 15-04-2026 | Previsión más antigua que la del informe de julio; no mezclar sin marcar vintage. |
| Cuentas AAPP | [IGAE — Operaciones no financieras anuales](https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadNacional/Publicaciones/paginas/informeoperacionestadisticaanual.aspx) y [serie trimestral](https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadNacional/Publicaciones/paginas/itnofinancierastotal.aspx) | 2025 avance: recursos 724.554 M€, empleos 764.884 M€, déficit 40.330 M€ | 2025(A), página consultada nov-2026 | Fuente primaria para recursos, gastos, déficit/superávit y subsectores. Verificar vintage y SEC 2010. |
| Recaudación tributaria | [AEAT — Informe anual de recaudación 2025](https://sede.agenciatributaria.gob.es/Sede/estadisticas/recaudacion-tributaria/informe-anual/ejercicio-2025/resumen.html) | Ingresos tributarios 325.356 M€ (+10,4%) | 2025; publicación 2026 | No equiparar directamente a ingresos consolidados SEC de AAPP; útil para bases, tipos e impuestos por figura.

## 3. Vivienda

| Variable / uso | Fuente oficial | Último dato identificado | Periodo / publicación | Observaciones |
|---|---|---:|---|---|
| Precio de compraventa | [INE — Índice de Precios de Vivienda T2 2026](https://www.ine.es/dyngs/Prensa/IPV2T26.htm) | +12,2% interanual | T2 2026; publicado 07-09-2026 | Distinguir vivienda nueva y usada. Índice de precios, no nivel absoluto de mercado. |
| Precio del alquiler habitual | [INE — Índice de Precios de Vivienda en Alquiler 2024](https://www.ine.es/dyngs/Prensa/IPVA2024.htm) | +3,5% total; nuevos contratos +8,8%; contratos existentes +2,8% | Año 2024; publicado 11-05-2026 | Índice experimental basado en datos tributarios; no equivale a anuncios de portales inmobiliarios. |
| Oferta y construcción | [Ministerio de Transportes y Movilidad Sostenible — Observatorio de Vivienda y Suelo](https://observatoriovivienda.transportes.gob.es/) | Pendiente de extracción | Series periódicas | Recopilar visados, vivienda iniciada/terminada, stock y transacciones con sus definiciones. |
| Proyección de demanda | [INE — Proyección de hogares 2026–2041](https://www.ine.es/dyngs/Prensa/PROH20262041.htm) | 21,94 millones de hogares en 2041 en escenario tendencial | Publicado 17-06-2026 | Utilizar como escenario demográfico, no como objetivo de política. |

## 4. Servicios públicos, energía y medioambiente

| Área | Fuente oficial | Último dato identificado | Observaciones |
|---|---|---|---|
| Sanidad — gasto | [Ministerio de Sanidad — Estadística de Gasto Sanitario Público](https://www.sanidad.gob.es/estadEstudios/estadisticas/inforRecopilaciones/gastoSanitario2005/home.htm) | 101.739 millones €; 6,4% PIB; 2.084 €/habitante en 2024 | Publicado 13-05-2026. El 93,6% del gasto está gestionado por CCAA, dato relevante para las competencias descentralizadas. |
| Sanidad — listas de espera | [Ministerio de Sanidad — Estadísticas y recopilaciones del SNS](https://www.sanidad.gob.es/estadEstudios/estadisticas/sisInfSanSNS/home.htm) | Pendiente de identificar el último corte homologable de listas de espera | Medir por especialidad, cirugía, demora y metodología; no comparar cortes distintos.
| Educación — gasto | [Ministerio de Educación — Gasto público en educación 2024](https://www.educacionfpydeportes.gob.es/servicios-al-ciudadano/estadisticas/economicas/gasto/2024.html) | 71.348,8 millones € en 2024 | Publicado 18-03-2026. Desagregar por administración, nivel y capítulo. |
| Energía | [MITECO — Balance energético](https://www.miteco.gob.es/es/ministerio/servicios/estadisticas/estadisticas-de-energia/balance-energetico.html) | Balance provisional 2025 y serie 1990–2024 disponibles | Fuente para dependencia energética, mezcla, importaciones y consumo. |
| Sistema eléctrico | [Red Eléctrica — Publicaciones estadísticas](https://www.ree.es/es/datos/publicaciones) y [resumen del sistema eléctrico 2025](https://www.ree.es/es/sala-de-prensa/actualidad/nota-de-prensa/2026/03/el-sistema-electrico-espanol-en-2025-aumenta-la-demanda-de-electricidad-la-generacion-y-la-potencia-instalada) | Informe del año 2025 publicado en 2026 | Consultado 27-11-2026 | Complementa el balance energético con producción, demanda, capacidad, interconexiones y renovables.

## 5. Ideario, propuestas y dinámica democrática

| Uso | Fuente primaria | Estado / precaución |
|---|---|---|
| Programa PSOE | [Página oficial de programas electorales del PSOE](https://www.psoe.es/transparencia/informacion-politica-organizativa/programa/) y [PDF del programa generales 29N 2026](https://www.psoe.es/media-content/2026/11/PROGRAMAPSOE29N26.pdf) | La página oficial lista el programa de noviembre de 2026. Extraer propuestas por área; registrar página exacta del PDF. |
| Programa PP | [Página del PP para el programa electoral 2026](https://www.pp.es/programa-electoral-pp-2026/) y [programa PDF enlazado desde la web oficial](https://programaelectoralpp.com/programa-electoral.pdf) | El sitio del PP enlaza al micrositio oficial de su programa. Registrar fecha, página y literal resumido de cada propuesta. |
| Resultados electorales | [Ministerio del Interior — Datos abiertos electorales](https://infoelectoral.interior.gob.es/es/elecciones-celebradas/datos-abiertos/) | Fuente para resultados históricos y participación; incorporar resultados definitivos cuando se publiquen. |
| Convocatoria 29N 2026 | [BOE — Real Decreto 806/2026](https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-20742) | Fuente jurídica de convocatoria; los resultados de 29-11-2026 aún no están disponibles en el corte documental. |

## 6. Fuentes internacionales oficiales para shocks comunes y contraste

- [Eurostat](https://ec.europa.eu/eurostat): comparabilidad europea, cuentas nacionales, desempleo, precios, gasto social y vivienda.
- [Banco Central Europeo](https://www.ecb.europa.eu/): tipos oficiales, condiciones monetarias y estadísticas del área euro.
- [Comisión Europea — Previsiones económicas](https://economy-finance.ec.europa.eu/economic-forecast-and-surveys/economic-forecasts_en): demanda externa y escenarios de la UE.
- [OCDE — Data Explorer](https://data-explorer.oecd.org/): comparación estructural y productividad.
- [FMI — Data](https://www.imf.org/en/Data): shocks y contexto global; contrastar definiciones con INE/Eurostat.

## 7. Protocolo de calidad de datos

Para cada serie guardar como mínimo:
- `indicator_id`, nombre, definición, unidad y ámbito;
- valor, periodo de referencia y frecuencia;
- organismo productor y URL exacta;
- fecha de publicación/descarga;
- estado: observado definitivo, observado provisional, previsión oficial, estimación propia o supuesto;
- metodología, base estadística, revisiones y notas de comparabilidad;
- transformación aplicada y código que la reproduce.

No promediar fuentes distintas sin documentar diferencias. No interpolar silenciosamente. No usar datos de prensa como sustituto de la serie descargable si existe una tabla oficial. Comprobar licencias y condiciones de reutilización antes de redistribuir datasets.

## 8. Hallazgos de la primera revisión — no son todavía el baseline completo

A fecha 27-11-2026, la revisión localizó estos datos de referencia:
- población: 49.618.622 a 01-01-2026;
- PIB nominal 2025: 1.690.012 millones € y crecimiento real anual 2,6%;
- PIB real T3 2026: +2,7% interanual;
- paro EPA T3 2026: 10,18%;
- IPC anual octubre 2026: 4,9%;
- deuda AAPP T2 2026: 101,4% del PIB;
- precio de compraventa de vivienda T2 2026: +12,2% interanual;
- IPVA alquiler 2024: +3,5% total, +8,8% nuevos contratos y +2,8% contratos existentes;
- AROPE 2025: 25,7%;
- hogares: 19.953.529 a 01-10-2026 (dato provisional).

Estos valores tienen periodos de referencia diferentes y no deben copiarse como si constituyeran una instantánea única. La cifra del prototipo narrativo anterior para el impacto de la crisis energética y los efectos de política eran parámetros inventados para ilustrar el formato: quedan expresamente descartados.
