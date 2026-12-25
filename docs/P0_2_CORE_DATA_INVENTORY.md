# P0.2 — Inventario del núcleo de datos

> **Aviso (24-12-2026): documento histórico.** No recoge los derivados posteriores (`exterior_v1`, `demografia_v1`, `pensiones_v1`, `ingresos_pensiones_v1`, `cohortes_v1` y `v2`, `pib_nominal_v1`). Las fichas de programas ya existen.

**Fecha:** 28-11-2026 (usos revisados en P0.2.1; datos sin cambios) · **Estado:** núcleo suficiente para el núcleo contable. Vivienda y pensiones quedan fuera del MVP inicial ([especificación](P0_2_MVP_MODEL_SPEC.md)).

## 1. Qué usar

| Elemento | Ruta |
|---|---|
| Panel anual (ancho y largo) | `data/processed/core_v2/core_annual_wide.csv`, `core_annual_long.csv` |
| Catálogo por variable (definición, código, URL, fechas, hash, marcas por año) | `data/processed/core_v2/core_catalog.json` |
| Validación | `data/processed/core_v2/validation_report.json` |
| Series trimestrales (PIB nominal, deuda, población, hogares) | `data/processed/core/core_quarterly_long.csv` (salida v1) |
| Originales | `data/raw/{pilot,core,core_ext}/`, cada grupo con `manifest.json` y sidecars |

El panel v2 contiene **83 columnas: 58 series observadas y 25 derivadas**, incluidos los grupos de edad. No son 83 variables del modelo: muchas son contraste o descomposición contable. El núcleo funcional son las 28 variables objetivo de la tabla siguiente.

Reproducción (solo biblioteca estándar de Python):

```powershell
python scripts/p0_2_ext_descarga.py        # no sobrescribe originales existentes
python scripts/p0_2_core_build_v2.py
python -m unittest discover -s tests -v
python scripts/p0_2_diagnostico.py         # regresiones de diagnóstico
```

La descarga principal es `scripts/p0_2_core_descarga.ps1`. **No la vuelvas a ejecutar sobre los originales:** ese script reescribe los ficheros de `data/raw/core/`.

## 2. Cobertura de las variables objetivo

Calidad: **A** = apta para el MVP; **B** = apta con salvedad; **C** = solo parcial o proxy; **X** = carencia. Es una valoración de este proyecto, no una calificación del organismo. «2026» se refiere a lo que hay **descargado**; no se ha comprobado qué más publica cada fuente sobre 2026. Todas las series estaban ya descargadas al iniciar esta sesión salvo las marcadas con **(nueva)**.

| Variable objetivo | Fuente y código | Frec. / unidad | Histórico | 2026 descargado | Cal. | Comparabilidad |
|---|---|---|---|---|---|---|
| PIB real | Eurostat `nama_10_gdp` B1GQ CLV20 | A, M€ encadenados | 1995–2025 | No | A | 2024–25 provisionales. Los volúmenes encadenados no suman |
| PIB nominal | Eurostat `nama_10_gdp` B1GQ; INE `CNTR6548` (T) | A y T, M€ | 1995–2025 | T3 | A | 2025 coincide con el baseline |
| Consumo privado | `nama_10_gdp` P31_S14_S15 (nominal y real) | A, M€ | 1995–2025 | No | A | Incluye ISFLSH |
| Consumo público **(real: nueva)** | `nama_10_gdp` P3_S13 | A, M€ | 1995–2025 | No | A | Cuadra con `gov_10a_main` P3 |
| Formación bruta de capital **(P5G: nueva)** | `nama_10_gdp` P51G y P5G | A, M€ | 1995–2025 | No | A | P5G incluye existencias y objetos valiosos. No separa inversión residencial |
| Exportaciones e importaciones | `nama_10_gdp` P6, P7 | A, M€ | 1995–2025 | No | A | Las reales se extraen en v2 |
| Productividad | `nama_10_lp_ulc` RLPR_HW | A, índice 2020 | 1995–2025 | No | A | Concepto de Contabilidad Nacional |
| Ocupación | `lfsa_egan` EMP 15–74 | A, miles | 1995–2025 | No (solo baseline) | B | Ruptura y diferencias de definición marcadas desde 2021 |
| Desempleo (nivel y tasa) | `une_rt_a` 15–74 | A, miles y % | **2009**–2025 | No (solo baseline) | B | No es la tasa EPA 16+ del INE: no empalmar |
| Población activa | Derivada: ocupados + parados | A, miles | 2009–2025 | No | B | Derivada de dos tablas distintas |
| Salarios | `nama_10_lp_ulc` D1_SAL_PER | A, € | 1995–2025 | No | B | Remuneración por asalariado, con cotizaciones; no es salario bruto |
| Horas trabajadas | `nama_10_lp_ulc` HW_EMP | A, horas/ocupado | 1995–2025 | No | B | Ocupados de Contabilidad Nacional ≠ EPA |
| IPC | Eurostat `prc_hicp_aind` CP00 (**IAPC**) | A, % | 1996–2025 | No (solo baseline, IPC INE) | B | IAPC ≠ IPC del INE |
| Inflación subyacente | `prc_hicp_aind` TOT_X_NRG_FOOD_NP | A, % | 2002–2025 | No | B | Definición europea |
| Tipos de interés | `irt_lt_mcby_a` (10 años); implícito derivado | A, % | 1995–2025 | No | B | Sin tipo BCE ni Euríbor |
| Ingresos y gastos públicos | `gov_10a_main` TR, TE y componentes | A, M€ | 1995–2025 | No | A | Revisión posterior al avance IGAE del baseline (§5) |
| IRPF, Sociedades, IVA, cotizaciones **(nueva)** | `gov_10a_taxag` D51A_C1, D51B_C2, D211, D61 | A, M€ | 1995–2025 | No | A | Conceptos de Contabilidad Nacional, no recaudación de caja |
| Déficit/superávit | `gov_10a_main` B9 | A, M€ | 1995–2025 | No | A | B9 = TR − TE verificado |
| Deuda pública | BdE `DANPDE2010_P00000_PS_APU` (y `DTN…` T) | A y T, M€ | 1995–2025 | T2 | A | PDE |
| Intereses | `gov_10a_main` D41PAY | A, M€ | 1995–2025 | No | A | Devengo |
| Saldo primario | Derivado: B9 + D41PAY | A, M€ | 1995–2025 | No | A | |
| Gasto por función: vejez, defensa, salud, educación **(nueva)** | `gov_10a_exp` GF1002, GF02, GF07, GF09, GF10 | A, M€ | 1995–**2024** | No | C | **Solo informativo en el motor.** No se resta de `D62PAY`: clasificaciones distintas. Vejez ≠ pensiones contributivas. Defensa COFOG ≠ definición OTAN |
| Renta disponible de hogares | `nasa_10_nf_tr` S14 B6G, B8G | A, M€ | 1995–2025 | No | B | S14; el consumo del panel es S14+S15. `1 − consumo/B6G` (10,05 % en 2025) **no** equivale a `B8G/B6G` (11,94 %): ver especificación §3.8 |
| Población total | Eurostat `demo_gind` JAN; INE `ECP320` (T) | A y T, personas | 1995–2026 | 1-oct (provisional) | A | Ver §5 |
| Estructura por edad | `demo_pjan` edades simples | A, personas | 1995–2025 | No extraído | A | Los grupos suman el total todos los años |
| Número de hogares | `lfst_hhnhtych` (A); INE `ECP355533` (T) | A y T | 2010–2025; T desde 2021 | 1-oct (provisional) | B | Dos fuentes distintas; no empalmar. Ruptura 2021 |
| Precios de vivienda | `prc_hpi_a` | A, índice 2015 | 2006–2025 | No (solo baseline) | A | Serie corta |
| Alquileres | INE `IPVA4962`; `prc_hicp_aind` CP041 | A | IPVA 2011–**2024**; IAPC 1996–2025 | No | C | IPVA experimental; IAPC refleja sobre todo contratos vigentes |
| Construcción residencial | `sts_cobp_a` BPRM_DW | A, miles de viviendas | 2005–2025 | No | C | Licencias, no viviendas iniciadas ni terminadas |
| Stock u oferta de vivienda | INE `CENSO1527219` | censo | solo 2011 | No | **X** | No hay stock actual |

### Series descargadas el 28-11-2026 en esta sesión

| Consulta | Motivo | Resultado |
|---|---|---|
| `gov_10a_taxag` | IRPF y Sociedades llegaban vacíos desde `gov_10a_main` | 4 códigos, 31 años cada uno |
| `gov_10a_exp` | Pensiones (proxy), defensa y otras funciones | 6 códigos, 30 años cada uno |
| `nama_10_gdp` P3_S13 y P5G | Cerrar la identidad de demanda y tener consumo público real | 2 códigos × 2 unidades × 31 años |

## 3. Validación

Se verifican **32 SHA-256** de los tres manifiestos y se superan las comprobaciones siguientes.

| Comprobación | Error máximo |
|---|---|
| PIB = C + G + FBC + X − M (nominal, 31 años) | 0,1 M€ |
| Consumo total = hogares + AAPP | 0,1 M€ |
| `gov_10a_main` P3 = consumo final de las AAPP | 0,1 M€ |
| B9 = ingresos − gastos | < 0,001 M€ |
| Grupos de edad = población total | 0 |
| Tasa de paro derivada vs. oficial | 0,047 pp |
| Total COFOG vs. gasto total (30 años) | 121 M€ |

Además, 10 tests unitarios cubren transformaciones, identidades de deuda y saldo primario, y que un valor ausente siga vacío. La identidad de deuda del test se cumple **por construcción**, porque el ajuste déficit-deuda se calcula como residuo; no es una validación independiente.

## 4. Carencias

| Carencia | Efecto en el MVP | ¿Bloquea? |
|---|---|---|
| Stock de vivienda actual y viviendas terminadas | Vivienda excluida del MVP inicial | No |
| Coste unitario de vivienda pública | No hay instrumento de vivienda en el MVP inicial | No |
| Proyección de población 15–74, actividad y horas 2026+ | No hay `LF_exo` ni `h`; el año puente no se puede ejecutar. Las edades simples descargadas terminan en 2025 | **Sí, para ejecutar 2026+**; no para el núcleo contable ni para tests con datos ficticios |
| Serie coherente de prestaciones contributivas | Pensiones aplazadas; `D62PAY` queda como agregado único | No para el núcleo; **sí para analizar pensiones o sostenibilidad** |
| Renta disponible de S14+S15 y ajuste `D8` | La tasa de ahorro del motor es una variable puente | No |
| Observaciones 2026 de PIB real, paro, IAPC y vivienda como ficheros originales | El año puente 2026 no se puede contrastar | No para construir el motor |
| Paro armonizado anterior a 2009 | Muestra corta para Okun y salarios | No; limita la calibración |
| Tipo BCE/Euríbor y vida media de la deuda | Transmisión de tipos basada en hipótesis | No |
| Inversión residencial | No se separa de la FBCF | No |
| Renta, pobreza y desigualdad como series (el baseline solo tiene AROPE 2025) | Fuera del MVP, aunque el plan maestro las incluye | No; requiere decisión |
| Stock de capital oficial | Se reconstruiría por inventario permanente | No |
| Parque, multiplicadores y elasticidades de política (literatura) | Parámetros como hipótesis | No para programar; **sí antes de publicar resultados** |

## 5. Salvedades de trazabilidad

- **Fecha de publicación:** desconocida para las observaciones del panel. La «actualización de la fuente» del catálogo es el campo `updated` de Eurostat. En `gov_10a_exp` (23:00) difiere de la marca de difusión de los datos (13:00 del 21-10-2026). El [registro de fechas](../data/trazabilidad/fechas_publicacion.json) distingue difusión del conjunto, publicación verificada y desconocida. Para BdE e INE el catálogo queda en `null`.
- **Estado:** `source_flag` vacío significa «sin marca en la respuesta», **no** «definitivo». `p` = provisional, `b` = ruptura, `d` = difiere la definición. Las marcas de `prc_hpi_a` se conservan tal como llegan.
- **Vintages distintos del baseline** (el baseline no se ha modificado):

| 2025, M€ | Baseline (IGAE, 29-06-2026) | Panel (Eurostat, actualizado 21-10-2026) |
|---|---|---|
| Ingresos | 724.554 | 725.655 |
| Gastos | 764.884 | 766.296 |
| Saldo | −40.330 | −40.641 |

- **Población a 1-1-2026:** Eurostat 49.590.099; INE `ECP320` 49.618.622, igual que el censo del baseline. Diferencia: 0,06 %.
- **Errata en sidecars:** los dos ficheros IPVA son UTF-8, aunque sus metadatos dicen ISO-8859-1. No se han alterado. El lector v2 prueba UTF-8 primero.
- **Salidas v1 (`data/processed/core/`):** el panel anual, los metadatos y la validación están desactualizados. `scripts/p0_2_core_normaliza.py` falla al ejecutarse por las series vacías. Además llama «consumo intermedio» a `P3`, que es consumo final. Se conservan sin cambios. Su CSV trimestral sigue siendo el único producto trimestral; en esta sesión no se ha vuelto a generar ni a auditar.
- `data/source_registry.json` y `docs/REGISTRO_FUENTES.md` **no incluyen todavía** las fuentes P0.2. No se han editado porque tenían cambios tuyos sin confirmar.

## 6. Apéndice: URL exactas

Generado desde los sidecars. «Series v2» = columnas observadas o de grupo de edad que salen directamente del fichero; 0 = soporte, contraste o solo trimestral.

- **`data/raw/pilot/ine/ine_CNTR6548_pib_nominal_trimestral.json`** — INE · 2026-11-27T18:00:53Z · series v2: 0 · SHA-256 `d289a98fd48a0c2199031a88657403a6ad26d42f63d3d1c800bd630375d1ae8b`
  <https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/CNTR6548?nult=200>
- **`data/raw/pilot/ine/ine_tabla_67823_metadatos_series.json`** — INE · 2026-11-27T18:00:53Z · series v2: 0 · SHA-256 `aa77d6e5d7f8f9f1a823adb3a40f95ee1ba357319b41dbbf0aa1b5dfee1a7e0c`
  <https://servicios.ine.es/wstempus/js/ES/SERIES_TABLA/67823>
- **`data/raw/pilot/ine/ine_catalogo_unidades.json`** — INE · 2026-11-27T18:00:54Z · series v2: 0 · SHA-256 `ae6988892bad98952e75c5c959d95ffba74030687ebd1acbd501881235cb06a4`
  <https://servicios.ine.es/wstempus/js/ES/UNIDADES>
- **`data/raw/pilot/ine/ine_catalogo_escalas.json`** — INE · 2026-11-27T18:00:54Z · series v2: 0 · SHA-256 `e7e560879f7c220c210f6055f12832d4ae3e7dab8e37c126377c168074beb830`
  <https://servicios.ine.es/wstempus/js/ES/ESCALAS>
- **`data/raw/pilot/bde/bde_DANPDE2010_P00000_PS_APU_deuda_pde_anual.json`** — Banco de Espana · 2026-11-27T18:00:54Z · series v2: 1 · SHA-256 `1616bc2eda2ff6e1b8dcd6c64d810b0bbfe26417a11b9cefef89aec3c65c6bcc`
  <https://app.bde.es/bierest/resources/srdatosapp/listaSeries?idioma=es&series=DANPDE2010_P00000_PS_APU&rango=MAX>
- **`data/raw/pilot/bde/bde_DTNPDE2010_P00000_PS_APU_deuda_pde_trimestral.json`** — Banco de Espana · 2026-11-27T18:00:54Z · series v2: 0 · SHA-256 `16d6b221c8021d63aedebc33b17a9507c5b8aef3e6ba53c31c4e57db203a353a`
  <https://app.bde.es/bierest/resources/srdatosapp/listaSeries?idioma=es&series=DTNPDE2010_P00000_PS_APU&rango=MAX>
- **`data/raw/pilot/eurostat/eurostat_namq_10_gdp_ES_B1GQ_CP_MEUR_NSA.json`** — Eurostat · 2026-11-27T18:00:54Z · series v2: 0 · SHA-256 `f25be11a635590ab792699e78c4687e34dec43fe92ca585975af397c451b526c`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/namq_10_gdp?format=JSON&lang=EN&geo=ES&na_item=B1GQ&unit=CP_MEUR&s_adj=NSA&sinceTimePeriod=2000-Q1>
- **`data/raw/pilot/eurostat/eurostat_gov_10dd_edpt1_ES_S13_GD_MIO_EUR.json`** — Eurostat · 2026-11-27T18:00:54Z · series v2: 0 · SHA-256 `33c429faf146ca392cd31d311c9a757c82265f8e37b675e91935475f32e015bf`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10dd_edpt1?format=JSON&lang=EN&geo=ES&na_item=GD&unit=MIO_EUR&sector=S13&sinceTimePeriod=2000>
- **`data/raw/core/eurostat/eurostat_nama_10_gdp_ES_CP_MEUR.json`** — Eurostat · 2026-11-28T11:04:40Z · series v2: 7 · SHA-256 `063875113f1273d1aed15290fbeee54a3081c4f9a0d354cfdd4c2492cfb5a286`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?format=JSON&lang=EN&geo=ES&na_item=B1GQ&na_item=P3&na_item=P31_S14_S15&na_item=P51G&na_item=P6&na_item=P7&na_item=D1&unit=CP_MEUR&sinceTimePeriod=1995>
- **`data/raw/core/eurostat/eurostat_nama_10_gdp_ES_CLV20_MEUR.json`** — Eurostat · 2026-11-28T11:04:40Z · series v2: 5 · SHA-256 `80ebece500262b15a9e24e1611ad0889409ee5fb937951613d5f94aebb04ba1f`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?format=JSON&lang=EN&geo=ES&na_item=B1GQ&na_item=P3&na_item=P31_S14_S15&na_item=P51G&na_item=P6&na_item=P7&unit=CLV20_MEUR&sinceTimePeriod=1995>
- **`data/raw/core/eurostat/eurostat_nama_10_gdp_ES_PD20_EUR.json`** — Eurostat · 2026-11-28T11:04:40Z · series v2: 1 · SHA-256 `835cc04341989ad64d244c2f06808ed282b48de1a24c3f48444613524612ba22`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?format=JSON&lang=EN&geo=ES&na_item=B1GQ&unit=PD20_EUR&sinceTimePeriod=1995>
- **`data/raw/core/eurostat/eurostat_nama_10_lp_ulc_ES.json`** — Eurostat · 2026-11-28T11:04:40Z · series v2: 3 · SHA-256 `df91e7da99493b788cd7c89aa2286bf430d97d1c02dce045686e0cac23c59806`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_lp_ulc?format=JSON&lang=EN&geo=ES&na_item=RLPR_HW&na_item=RLPR_PER&na_item=D1_SAL_PER&na_item=D1_SAL_HW&na_item=HW_EMP&na_item=HW_HAB&na_item=EMP_HAB&na_item=NULC_HW&sinceTimePeriod=1995>
- **`data/raw/core/eurostat/eurostat_lfsi_emp_a_ES.json`** — Eurostat · 2026-11-28T11:04:41Z · series v2: 0 · SHA-256 `574bbc57155781580d55e2df0f619206488d2a8b2094a0bad5aef33f55b0652a`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfsi_emp_a?format=JSON&lang=EN&geo=ES&indic_em=EMP_LFS&indic_em=ACT&sex=T&age=Y15-64&unit=THS_PER&sinceTimePeriod=1995>
- **`data/raw/core/eurostat/eurostat_lfsa_egan_ES.json`** — Eurostat · 2026-11-28T11:04:41Z · series v2: 1 · SHA-256 `85381b6165ac97c21034b2364e0b4122dd860059e3195e40322c8a2a1e5635bf`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfsa_egan?format=JSON&lang=EN&geo=ES&sex=T&age=Y15-74&citizen=TOTAL&unit=THS_PER&sinceTimePeriod=1995>
- **`data/raw/core/eurostat/eurostat_une_rt_a_ES.json`** — Eurostat · 2026-11-28T11:04:41Z · series v2: 2 · SHA-256 `4e9df4fa20bf4c9fc3bf0114dcac9625f03d0706a42e4e14bcaf0ae883210bb0`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/une_rt_a?format=JSON&lang=EN&geo=ES&age=Y15-74&sex=T&unit=PC_ACT&unit=THS_PER&sinceTimePeriod=1995>
- **`data/raw/core/eurostat/eurostat_prc_hicp_aind_ES.json`** — Eurostat · 2026-11-28T11:04:41Z · series v2: 3 · SHA-256 `381ce82101b5f38e7bfbf9e8c9d1c76c73e70916a2800b1dbf74c3867a1d57c7`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_aind?format=JSON&lang=EN&geo=ES&unit=RCH_A_AVG&coicop=CP00&coicop=TOT_X_NRG_FOOD_NP&coicop=CP041&sinceTimePeriod=1996>
- **`data/raw/core/eurostat/eurostat_gov_10a_main_ES_S13_MIO_EUR.json`** — Eurostat · 2026-11-28T11:04:41Z · series v2: 10 · SHA-256 `524aff31ccbd8786863646c297ac12677851e0a145ed60e099ef9a62558f9d53`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10a_main?format=JSON&lang=EN&geo=ES&sector=S13&na_item=B9&na_item=D41PAY&na_item=TR&na_item=TE&na_item=D211REC&na_item=D2REC&na_item=D5REC&na_item=D51A_C1REC&na_item=D51B_C2REC&na_item=D61REC&na_item=D1PAY&na_item=P3&na_item=D3PAY&na_item=D62PAY&na_item=P51G&unit=MIO_EUR&sinceTimePeriod=1995>
- **`data/raw/core/eurostat/eurostat_nasa_10_nf_tr_ES_S14.json`** — Eurostat · 2026-11-28T11:04:42Z · series v2: 2 · SHA-256 `0915ff8abab2cdd910d760719cf23705e1b069b71fa32a0f817590e6908d19b9`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nasa_10_nf_tr?format=JSON&lang=EN&geo=ES&sector=S14&unit=CP_MEUR&na_item=B6G&na_item=B8G&direct=RECV&sinceTimePeriod=1995>
- **`data/raw/core/eurostat/eurostat_demo_pjan_ES.json`** — Eurostat · 2026-11-28T11:04:42Z · series v2: 4 · SHA-256 `bafa2e92690e64eedf50ea386f6e01869773ff88624fd18c54247835f5fc1bcf`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_pjan?format=JSON&lang=EN&geo=ES&sex=T&unit=NR&sinceTimePeriod=1995>
- **`data/raw/core/eurostat/eurostat_demo_gind_ES.json`** — Eurostat · 2026-11-28T11:04:42Z · series v2: 4 · SHA-256 `86087b1cc987a49568a5ac19400be643c3c2fa993acfbd3b3349857ab9344eca`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_gind?format=JSON&lang=EN&geo=ES&indic_de=JAN&indic_de=LBIRTH&indic_de=DEATH&indic_de=CNMIGRAT&sinceTimePeriod=1995>
- **`data/raw/core/eurostat/eurostat_lfst_hhnhtych_ES.json`** — Eurostat · 2026-11-28T11:04:42Z · series v2: 1 · SHA-256 `3ae376ba987cc6fe27c0e91929c592c83499499313b970a9ea6f3a94677eb3d7`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfst_hhnhtych?format=JSON&lang=EN&geo=ES&phhcomp=TOTAL&n_child=TOTAL&agechild=TOTAL&unit=THS_HH&sinceTimePeriod=2010>
- **`data/raw/core/eurostat/eurostat_prc_hpi_a_ES.json`** — Eurostat · 2026-11-28T11:04:42Z · series v2: 2 · SHA-256 `7a2b563af439a61a0c9a2d45efeaa1c58631d65d5f9a46621937fcca717f06d6`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hpi_a?format=JSON&lang=EN&geo=ES&purchase=TOTAL&unit=I15_A_AVG&unit=I25_A_AVG&unit=RCH_A_AVG&sinceTimePeriod=2005>
- **`data/raw/core/eurostat/eurostat_sts_cobp_a_ES.json`** — Eurostat · 2026-11-28T11:04:42Z · series v2: 1 · SHA-256 `2dafb8f74b5e8daf4eb64328f0fe2efebe72d4d9293ab4943e787e404fe86ef4`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_cobp_a?format=JSON&lang=EN&geo=ES&indic_bt=BPRM_DW&cpa2_1=CPA_F41001_X_410014&unit=THS&s_adj=NSA&sinceTimePeriod=1995>
- **`data/raw/core/eurostat/eurostat_irt_lt_mcby_a_ES.json`** — Eurostat · 2026-11-28T11:04:43Z · series v2: 1 · SHA-256 `e33e084d3cbc58020c9fc23f40fe62aa2dbd4d626a7f351b34d3e2408aa26b0b`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/irt_lt_mcby_a?format=JSON&lang=EN&geo=ES&sinceTimePeriod=1995>
- **`data/raw/core/ine/ine_ECP355533_hogares_trimestral.json`** — INE · 2026-11-28T11:04:43Z · series v2: 0 · SHA-256 `fae5690b3b17ec058e3755ab2b049be7a95f51d82cdd969b1b1d220c1a7d20b1`
  <https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/ECP355533?nult=500>
- **`data/raw/core/ine/ine_ECP320_poblacion_trimestral.json`** — INE · 2026-11-28T11:04:43Z · series v2: 0 · SHA-256 `4f39910737006ce6c7e32584572335711f0e6b7787e9d4b3b5e94506690f1251`
  <https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/ECP320?nult=500>
- **`data/raw/core/ine/ine_IPVA4962_indice_alquiler.json`** — INE · 2026-11-28T11:04:43Z · series v2: 1 · SHA-256 `e80610653b12753f8fc2027c3c702be49c4d6c5125d73e31040673dab3198de4`
  <https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/IPVA4962?nult=500>
- **`data/raw/core/ine/ine_IPVA5016_variacion_anual_alquiler.json`** — INE · 2026-11-28T11:04:43Z · series v2: 0 · SHA-256 `e29ea2eb34453eb98151e362097a5fde7b5b7811424575a3db832afd8dd83b07`
  <https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/IPVA5016?nult=500>
- **`data/raw/core/ine/ine_CENSO1527219_viviendas_censo_2011.json`** — INE · 2026-11-28T11:04:43Z · series v2: 0 · SHA-256 `dd95f7ead48f12f05652d80518a0654ff245f0c3f140e2aea44beae6072e2e51`
  <https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/CENSO1527219?nult=10>
- **`data/raw/core_ext/eurostat/eurostat_gov_10a_exp_ES_S13_TE_MIO_EUR.json`** — Eurostat · 2026-11-28T11:14:04Z · series v2: 6 · SHA-256 `8911cee0a42d4d099bffcbe3b224f050e2ca31bf7000ac082739d20014a158e1`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10a_exp?format=JSON&lang=EN&geo=ES&sector=S13&unit=MIO_EUR&na_item=TE&cofog99=TOTAL&cofog99=GF02&cofog99=GF07&cofog99=GF09&cofog99=GF10&cofog99=GF1002&sinceTimePeriod=1995>
- **`data/raw/core_ext/eurostat/eurostat_gov_10a_taxag_ES_S13_MIO_EUR.json`** — Eurostat · 2026-11-28T11:14:04Z · series v2: 3 · SHA-256 `964305d295e0ea7df57f54ba556e2e1f81633669fd6fd175b6fb3c22d2fefe72`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10a_taxag?format=JSON&lang=EN&geo=ES&sector=S13&unit=MIO_EUR&na_item=D211&na_item=D51A_C1&na_item=D51B_C2&na_item=D61&sinceTimePeriod=1995>
- **`data/raw/core_ext/eurostat/eurostat_nama_10_gdp_ES_P3S13_P5G.json`** — Eurostat · 2026-11-28T11:14:05Z · series v2: 3 · SHA-256 `942d451cceb08b844b4cdb8a763ba3a03d502a945f14aa2c362fa25f81c9917b`
  <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?format=JSON&lang=EN&geo=ES&unit=CP_MEUR&unit=CLV20_MEUR&na_item=P3_S13&na_item=P5G&sinceTimePeriod=1995>
