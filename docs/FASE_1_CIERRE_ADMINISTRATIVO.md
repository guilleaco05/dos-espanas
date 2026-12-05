# Fase 1 — Cierre administrativo

**Fecha:** 28-11-2026 · Sin commits, sin ficheros eliminados y sin iniciar la Fase 2.

## 1. README

Actualizado: núcleo contable funcional, lo que no existe, uso, estructura y limitaciones.

## 2. Finales de línea y `.gitattributes`

### Diagnóstico

- `core.autocrlf=true`, definido en la configuración **del sistema** (`C:/Program Files/Git/etc/gitconfig`). No había `core.eol`, `.gitattributes` ni `.git/info/attributes`.
- Los ficheros ya versionados están en LF en Git y en CRLF en disco.
- En `data/raw/` solo está versionado `README.md`. El resto está sin seguimiento: el riesgo aparecería en el primer commit y su recuperación.
- Varios originales del INE y del Banco de España usan LF; la mayoría de los de Eurostat no tienen saltos de línea.

### Verificación previa

Se simularon `git add` y la recuperación con `git checkout-index` en **copias temporales** del repositorio, con `autocrlf` en `true` y `false`, comparando SHA-256 byte a byte. No se creó ningún commit.

| Variante | Con `autocrlf=true` | Con `autocrlf=false` | `data/raw/README.md` (+ −) |
|---|---|---|---|
| Sin protección | **10 originales con huella alterada** | 35 sidecars y manifiestos cambian | +8 −4 |
| `data/raw/** -text` | 0 de 67 | 0 de 67 | **+23 −19** (aparece reescrito) |
| **Aplicada:** además `data/raw/**/*.md !text` | **0 de 67** | **0 de 67** | +8 −4 (sin cambios) |

«67» son los ficheros no Markdown de `data/raw/`: originales, sidecars y manifiestos.

Tras crear `.gitattributes` en el repositorio, ningún fichero existente cambió de huella, el diff previo quedó igual y la simulación se repitió con el fichero definitivo.

### Alcance y pendientes

- La protección vale para lo que se añada **después**. `.gitattributes` debe entrar en el mismo commit que los originales o en uno anterior.
- La simulación reproduce la conversión de Git en este equipo. No es un clon en otro sistema operativo.
- **No protegidos** (fuera del encargo): con `autocrlf=false` cambiarían los bytes de 8 de 10 ficheros de `data/processed/`, el de `data/validation/` y el baseline; con `true`, 2 de `data/processed/`. El sello del núcleo ignora CRLF/LF, así que no se ve afectado. Extender la protección es opcional; en el baseline, que ya está versionado en LF y está en disco en CRLF, `-text` lo mostraría como modificado.

## 3. Fechas de publicación

Registro: [`data/trazabilidad/fechas_publicacion.json`](../data/trazabilidad/fechas_publicacion.json), generado por `scripts/trazabilidad_fechas.py`. Es un fichero aparte: no se han modificado originales ni panel.

| Concepto | Resultado |
|---|---|
| Difusión de la **versión del conjunto** descargada | Verificada para los **21** originales de Eurostat, con la marca `DISSEMINATION_TIMESTAMP_DATA` incluida en cada fichero. Desconocida para los 11 de INE y BdE (incluidos catálogos y metadatos) |
| Fecha de publicación de una observación, verificada | **3** observaciones |
| Observaciones de `core_v2` con fecha de publicación verificada | **0 de 1.691** (58 series) |

La difusión del conjunto **no** es la fecha de primera publicación de cada año: en esa fecha se difundió la versión que contiene la serie.

### Verificadas

| Serie | Periodo y cifra | Fecha | Comunicado |
|---|---|---|---|
| INE `ECP355533` | 1-10-2026: 19.953.529 hogares | 12-11-2026 | [ECP 3T26](https://www.ine.es/dyngs/Prensa/es/ECP3T26.htm) |
| INE `ECP320` | 1-10-2026: 49.935.642 habitantes | 12-11-2026 | mismo |
| INE `IPVA5016` | 2024: 3,5 % | 11-05-2026 | [IPVA 2024](https://www.ine.es/dyngs/Prensa/IPVA2024.htm) |

Ninguna de las tres forma parte de las series de `core_v2`. El baseline anota solo «2026-11» para los hogares; no se ha modificado.

### Relacionadas o no verificadas (la fecha de publicación queda en `null`)

| Serie | Motivo |
|---|---|
| PIB 2025 (`gdp_nominal_meur`) | El [INE](https://www.ine.es/dyngs/Prensa/CNA2025.htm) publicó la misma cifra, como avance, el 18-09-2026. El panel usa Eurostat |
| IPVA 2024, índice (`rent_index_ipva`) | El comunicado del 11-05-2026 cita la variación, no el nivel del índice |
| Deuda 2.º trimestre 2026 (BdE) | La fecha candidata, 30-09-2026, solo apareció en un resumen automático y la cifra exacta no figura. **No verificada** |
| Todo lo demás | Desconocida |

**Método y límites:** las páginas se leyeron el 28-11-2026 con una herramienta automatizada de lectura web, mediante un subagente. No se han archivado, por lo que la evidencia no es reproducible sin conexión. El script comprueba cada cifra contra el original guardado, pero no vuelve a consultar las páginas. No se buscaron sistemáticamente comunicados para el resto de series: «desconocida» significa **no establecida en esta revisión**, no que sea imposible recuperarla.

**Hallazgo:** en `gov_10a_exp`, el campo `updated` (21-10-2026 23:00), que `core_v2` guarda como actualización de la fuente, difiere de la difusión de los datos (13:00). El panel no se ha modificado; el registro usa la marca de datos.

**Estado de la regla 3 de `AGENTS.md`:** sigue **incumplida en parte**. Debe resolverse antes de publicar resultados.

## 4. Integridad

Comprobación reproducible: `python scripts/verificar_integridad.py`.

| Objeto | Resultado | Qué demuestra y qué no |
|---|---|---|
| 32 originales | Coinciden byte a byte con manifiestos y sidecars (y tamaño, cuando consta) | No han cambiado desde que se registró la huella; no que la fuente no haya revisado después |
| `core_v2`, sello | Correcto para el panel ancho y el catálogo | El sello cubre solo esos dos ficheros |
| `core_v2`, reconstrucción | Los 4 ficheros reconstruidos desde los originales tienen el mismo contenido (ignorando CRLF/LF) | El panel es reproducible con el script actual |
| Baseline | Mismo contenido que en `HEAD` (commit `ab3d416`) | **No tenía SHA-256 registrado.** La referencia es Git; las huellas de abajo se registran ahora |

## 5. Cambios y estado de Git

### Hechos en este cierre

| Fichero | Cambio |
|---|---|
| `.gitattributes` | Nuevo |
| `README.md` | Reescrito |
| `data/trazabilidad/fechas_publicacion.json` | Nuevo |
| `scripts/trazabilidad_fechas.py`, `scripts/verificar_integridad.py` | Nuevos |
| `tests/test_trazabilidad.py` | Nuevo (7 pruebas) |
| `docs/FASE_1_CIERRE_ADMINISTRATIVO.md` | Nuevo |
| `docs/FASE_1_NUCLEO_CONTABLE.md`, `docs/P0_2_CORE_DATA_INVENTORY.md`, `docs/P0_2_DECISIONS_AND_OPEN_QUESTIONS.md` | Trazabilidad y pendientes actualizados |

El código de `nucleo_contable/` no ha cambiado. Pasan **79 pruebas**.

### Estado de Git

Rama `main`; último commit `ab3d416`; nada preparado (*staged*).

- **Versionados y modificados (6):** `.gitignore`, `AGENTS.md`, `README.md`, `data/raw/README.md`, `data/source_registry.json`, `docs/REGISTRO_FUENTES.md`. `README.md` se cambió en este cierre y `AGENTS.md` al autorizar la Fase 1. Los otros cuatro ya estaban modificados antes de P0.2.
- **Sin seguimiento:** `.gitattributes`, `nucleo_contable/`, `scripts/`, `tests/`, `data/processed/`, `data/raw/{pilot,core,core_ext}/`, `data/trazabilidad/`, `data/validation/`, los documentos nuevos de `docs/` y `.opencode/`.
- Git avisa de que convertirá `README.md` de LF a CRLF la próxima vez que lo escriba. Es el comportamiento normal con `autocrlf=true` y no afecta a las huellas de datos.

### Antes de un commit (si lo autorizas)

1. Decidir sobre `.opencode/` (22 ficheros de herramientas, ajenos a estas tareas y no revisados). No conviene incluirlo sin revisarlo.
2. Incluir `.gitattributes` antes o junto con `data/raw/`.
3. Revisar los cuatro cambios anteriores a P0.2.
4. Tras el commit, ejecutar `python scripts/verificar_integridad.py` sobre un clon nuevo.

## 6. Huellas SHA-256

### Baseline y `core_v2` (finales de línea normalizados a LF)

| Fichero | SHA-256 |
|---|---|
| `data/baseline_2026-11-27.json` | `35d3c591b37dfa9b8d5c1c8f4c5400c09ccdb3ff0b20b9278eb55460b2105eec` |
| `data/processed/core_v2/core_annual_long.csv` | `1e54902f70f7c5b4712e43480b4405fddfd8afc9efea93d683da3900947b7213` |
| `data/processed/core_v2/core_annual_wide.csv` | `765cc1135484a8be31c6b390de7777d1aa1ce7ce3d77322ff16467604f496326` |
| `data/processed/core_v2/core_catalog.json` | `0d0bdfe4b052d3b29dc7b77ed40d1da7d8ef3dd6ad12b90ed95f4d27f3ac323b` |
| `data/processed/core_v2/validation_report.json` | `90a168b44040ce3db9a085f39fb57ffef58de6b835d302c08860ee16a05dc72f` |

Baseline, bytes en disco (CRLF): `5a13e75c0c627b92209196a4c9669750f923c8b2ee4a10f837e58a83c59a2c6a`

### 32 originales (byte a byte)

| Fichero | SHA-256 |
|---|---|
| `data/raw/pilot/ine/ine_CNTR6548_pib_nominal_trimestral.json` | `d289a98fd48a0c2199031a88657403a6ad26d42f63d3d1c800bd630375d1ae8b` |
| `data/raw/pilot/ine/ine_tabla_67823_metadatos_series.json` | `aa77d6e5d7f8f9f1a823adb3a40f95ee1ba357319b41dbbf0aa1b5dfee1a7e0c` |
| `data/raw/pilot/ine/ine_catalogo_unidades.json` | `ae6988892bad98952e75c5c959d95ffba74030687ebd1acbd501881235cb06a4` |
| `data/raw/pilot/ine/ine_catalogo_escalas.json` | `e7e560879f7c220c210f6055f12832d4ae3e7dab8e37c126377c168074beb830` |
| `data/raw/pilot/bde/bde_DANPDE2010_P00000_PS_APU_deuda_pde_anual.json` | `1616bc2eda2ff6e1b8dcd6c64d810b0bbfe26417a11b9cefef89aec3c65c6bcc` |
| `data/raw/pilot/bde/bde_DTNPDE2010_P00000_PS_APU_deuda_pde_trimestral.json` | `16d6b221c8021d63aedebc33b17a9507c5b8aef3e6ba53c31c4e57db203a353a` |
| `data/raw/pilot/eurostat/eurostat_namq_10_gdp_ES_B1GQ_CP_MEUR_NSA.json` | `f25be11a635590ab792699e78c4687e34dec43fe92ca585975af397c451b526c` |
| `data/raw/pilot/eurostat/eurostat_gov_10dd_edpt1_ES_S13_GD_MIO_EUR.json` | `33c429faf146ca392cd31d311c9a757c82265f8e37b675e91935475f32e015bf` |
| `data/raw/core/eurostat/eurostat_nama_10_gdp_ES_CP_MEUR.json` | `063875113f1273d1aed15290fbeee54a3081c4f9a0d354cfdd4c2492cfb5a286` |
| `data/raw/core/eurostat/eurostat_nama_10_gdp_ES_CLV20_MEUR.json` | `80ebece500262b15a9e24e1611ad0889409ee5fb937951613d5f94aebb04ba1f` |
| `data/raw/core/eurostat/eurostat_nama_10_gdp_ES_PD20_EUR.json` | `835cc04341989ad64d244c2f06808ed282b48de1a24c3f48444613524612ba22` |
| `data/raw/core/eurostat/eurostat_nama_10_lp_ulc_ES.json` | `df91e7da99493b788cd7c89aa2286bf430d97d1c02dce045686e0cac23c59806` |
| `data/raw/core/eurostat/eurostat_lfsi_emp_a_ES.json` | `574bbc57155781580d55e2df0f619206488d2a8b2094a0bad5aef33f55b0652a` |
| `data/raw/core/eurostat/eurostat_lfsa_egan_ES.json` | `85381b6165ac97c21034b2364e0b4122dd860059e3195e40322c8a2a1e5635bf` |
| `data/raw/core/eurostat/eurostat_une_rt_a_ES.json` | `4e9df4fa20bf4c9fc3bf0114dcac9625f03d0706a42e4e14bcaf0ae883210bb0` |
| `data/raw/core/eurostat/eurostat_prc_hicp_aind_ES.json` | `381ce82101b5f38e7bfbf9e8c9d1c76c73e70916a2800b1dbf74c3867a1d57c7` |
| `data/raw/core/eurostat/eurostat_gov_10a_main_ES_S13_MIO_EUR.json` | `524aff31ccbd8786863646c297ac12677851e0a145ed60e099ef9a62558f9d53` |
| `data/raw/core/eurostat/eurostat_nasa_10_nf_tr_ES_S14.json` | `0915ff8abab2cdd910d760719cf23705e1b069b71fa32a0f817590e6908d19b9` |
| `data/raw/core/eurostat/eurostat_demo_pjan_ES.json` | `bafa2e92690e64eedf50ea386f6e01869773ff88624fd18c54247835f5fc1bcf` |
| `data/raw/core/eurostat/eurostat_demo_gind_ES.json` | `86087b1cc987a49568a5ac19400be643c3c2fa993acfbd3b3349857ab9344eca` |
| `data/raw/core/eurostat/eurostat_lfst_hhnhtych_ES.json` | `3ae376ba987cc6fe27c0e91929c592c83499499313b970a9ea6f3a94677eb3d7` |
| `data/raw/core/eurostat/eurostat_prc_hpi_a_ES.json` | `7a2b563af439a61a0c9a2d45efeaa1c58631d65d5f9a46621937fcca717f06d6` |
| `data/raw/core/eurostat/eurostat_sts_cobp_a_ES.json` | `2dafb8f74b5e8daf4eb64328f0fe2efebe72d4d9293ab4943e787e404fe86ef4` |
| `data/raw/core/eurostat/eurostat_irt_lt_mcby_a_ES.json` | `e33e084d3cbc58020c9fc23f40fe62aa2dbd4d626a7f351b34d3e2408aa26b0b` |
| `data/raw/core/ine/ine_ECP355533_hogares_trimestral.json` | `fae5690b3b17ec058e3755ab2b049be7a95f51d82cdd969b1b1d220c1a7d20b1` |
| `data/raw/core/ine/ine_ECP320_poblacion_trimestral.json` | `4f39910737006ce6c7e32584572335711f0e6b7787e9d4b3b5e94506690f1251` |
| `data/raw/core/ine/ine_IPVA4962_indice_alquiler.json` | `e80610653b12753f8fc2027c3c702be49c4d6c5125d73e31040673dab3198de4` |
| `data/raw/core/ine/ine_IPVA5016_variacion_anual_alquiler.json` | `e29ea2eb34453eb98151e362097a5fde7b5b7811424575a3db832afd8dd83b07` |
| `data/raw/core/ine/ine_CENSO1527219_viviendas_censo_2011.json` | `dd95f7ead48f12f05652d80518a0654ff245f0c3f140e2aea44beae6072e2e51` |
| `data/raw/core_ext/eurostat/eurostat_gov_10a_exp_ES_S13_TE_MIO_EUR.json` | `8911cee0a42d4d099bffcbe3b224f050e2ca31bf7000ac082739d20014a158e1` |
| `data/raw/core_ext/eurostat/eurostat_gov_10a_taxag_ES_S13_MIO_EUR.json` | `964305d295e0ea7df57f54ba556e2e1f81633669fd6fd175b6fb3c22d2fefe72` |
| `data/raw/core_ext/eurostat/eurostat_nama_10_gdp_ES_P3S13_P5G.json` | `942d451cceb08b844b4cdb8a763ba3a03d502a945f14aa2c362fa25f81c9917b` |
