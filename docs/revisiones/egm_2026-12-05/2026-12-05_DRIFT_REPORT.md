# Informe de desfase documentación-código (EGM drift report)

Fecha: 2026-12-05. Repositorio: `2Españas` (`motor` 0.8.3). Alcance: `README.md` y los documentos de primer nivel de `docs/`, salvo `docs/historico/`, `docs/README.md` y `docs/PROTOCOLO_COMPARACION_POLITICA_1.2_BORRADOR.md`. Solo lectura: se ejecutaron `python -m nucleo_contable`, `python -m motor` y los escenarios (salida a un directorio temporal), se regeneraron en memoria el catálogo y la comparación documental, y se pasó la batería `unittest`. Lo marcado en los propios documentos como limitación, pendiente o no autorizado no se cuenta como desfase.

Resumen: los documentos de bloque posteriores a la Fase 2.3 (exterior, demografía, pensiones, ingresos, cohortes, corrección 0.8.3) coinciden con el código y con las cifras que se reproducen. El desfase se concentra en la especificación P0.2, en los documentos de estado de las fases iniciales, en `README.md` y en la metodología del baseline.

## P0_2_MVP_MODEL_SPEC

- La especificación describe un modelo de brecha de producción con multiplicadores fiscales, `rho_x` y `g_X` de exportaciones. `motor/engine.py` (`step`, `simulate`) determina el PIB por demanda con una solución de punto fijo y un bloque exterior (`XMKT`, competitividad BCE, retardo de un año) y un bloque de pensiones. Esas ecuaciones y parámetros no existen como se describen.
- La especificación define los modos `prueba` y `prospectivo`. `motor/inputs.py` define `Mode.TEST = "prueba"` y `Mode.EXPERIMENTAL = "experimental"`; no existe `prospectivo`.
- El formato de choques en JSON y la estructura de laboratorio de §9 no se corresponden con `motor/inputs.py` (`Shock`, `INSTRUMENTS`) ni con la capa `comparacion/` (`Environment`, `run_world`, `override_years`).
- La cabecera indica que solo está implementada la Fase 1. `AGENTS.md` y el código (`motor/`, `comparacion/`) cubren hasta la Fase 1.1 y la extracción de programas.
- Los parámetros de `parametros/motor_parametros_v1.json` (referencia de desarrollo) difieren de los valores hipotéticos de la tabla de parámetros de la especificación.

## P0_2_DECISIONS_AND_OPEN_QUESTIONS

- El documento da la Fase 2 como no iniciada. `motor/` 0.8.3 existe, está probado y la Fase 2 está autorizada y cerrada (`AGENTS.md`).
- Las decisiones bloqueantes figuran como abiertas. El núcleo contable usa `data/processed/core_v2/` sellado en `nucleo_contable/core_v2_reference.json`, de modo que los bloqueos de datos descritos están resueltos.
- Declara que no hay commits ni repositorio con historia. `git log` muestra `ab3d416` y `0c72d4c`.

## P0_2_1_GEMINI_AUDIT_RESOLUTION

- Presenta como pendientes de implementación correcciones de la auditoría (identidades, estado de fases, separación de capas). Las identidades contables están en `nucleo_contable/` y `motor/checks.py` con pruebas en `tests/`, y la Fase 2 está ejecutada.
- El estado «Fase 2 no iniciada» y «sin commits» repite el desfase de `P0_2_DECISIONS_AND_OPEN_QUESTIONS`.

## P0_2_CORE_DATA_INVENTORY

- El inventario indica que las fichas de programas no existen y que la extracción no ha empezado. `politicas/perfiles/pp.json` y `politicas/perfiles/psoe.json` existen con 17 áreas y 168 y 302 medidas.
- El estado de Git (sin commits previos) no coincide con el historial actual.
- No recoge `data/processed/exterior_v1/`, `demografia_v1/`, `pensiones_v1/`, `ingresos_pensiones_v1/`, `cohortes_v1/`, `cohortes_v2/` ni `pib_nominal_v1/`, que el motor consume.

## FASE_1_NUCLEO_CONTABLE

- No se detecta desfase relevante: `python -m nucleo_contable` reproduce el cierre de 2025 descrito y la comprobación del sello de `core_v2`.
- Nota menor: la cuña del IVA que menciona el documento se trata con más detalle en `motor/engine.py` (incidencia del IVA de la Fase 2.1); el documento no la actualiza, lo cual es coherente con su alcance.

## FASE_1_CIERRE_ADMINISTRATIVO

- Describe el diagnóstico de finales de línea de una máquina Windows (`core.autocrlf=true` del sistema, ficheros en CRLF en disco, sin `.gitattributes`). El repositorio ya tiene `.gitattributes` y en este entorno (macOS) el baseline está en LF; el diagnóstico queda como registro histórico, no describe el estado actual.
- Describe un árbol de Git sin commits (solo `README.md` de `data/raw/` versionado); hoy hay dos commits (`ab3d416`, `0c72d4c`).

## FASE_2_MOTOR_MVP

- Cifras históricas (30 identidades, 202 pruebas) no coinciden con el estado actual (`motor/checks.py` con más identidades; suite de 499 pruebas). El documento lo marca con un aviso de histórico; se anota solo como contexto.

## FASE_2_2_SECTOR_EXTERIOR

- Cifras históricas (31 identidades, 245 pruebas) no coinciden con el estado actual. El documento lo marca con aviso de histórico.

## FASE_2_3_COMERCIO_CORTO_LARGO

- Describe `motor_parametros_v3` como parámetros por defecto y pruebas `expectedFailure`. `CIERRE_BLOQUE_EXTERIOR` y `AGENTS.md` fijan `motor_parametros_v1` como referencia de desarrollo y `v3` como experimental. El documento lo advierte en su aviso de histórico.

## CIERRE_BLOQUE_EXTERIOR

No drift detected

## DATOS_SECTOR_EXTERIOR

No drift detected

## DEMOGRAFIA_Y_MERCADO_LABORAL

- Sin desfase en cifras ni ecuaciones (el escenario `laboral_central_v1` reproduce deuda 111,9 % y saldo -3,3 % en 2046).
- `LabourAssumptions.retirement` existe en `motor/demography.py` y no figura en el documento.

## PENSIONES_Y_SOSTENIBILIDAD

- Sin desfase en cifras: `pensiones_central_v1` reproduce deuda 160,2 % y saldo -10,5 % en 2046.
- El campo `pension_block.cohorts` (que desactiva `composition`) existe en el esquema de escenarios y no aparece en este documento; sí consta en `PENSIONES_POR_COHORTES`.

## INGRESOS_LEGISLADOS_PENSIONES

- El documento cita «45 identidades»; `motor/checks.py` ejecuta 46 con el bloque activado.
- Cifras reproducidas: `ingresos_legislados_v1` deuda 154,5 %, saldo -9,8 % en 2046.

## PENSIONES_POR_COHORTES

- Sin desfase en cifras: `cohortes_moderada_v1` deuda 148,8 %, saldo -8,8 %.
- El campo de escenario `delay_pension_pct_per_year` existe en el código y no está descrito aquí; se describe parcialmente en `CORRECCION_PENSIONES_0_8_3`.

## CORRECCION_PENSIONES_0_8_3

- Sin desfase en cifras: `cohortes_moderada_v2` deuda 145,2 %, saldo -8,2 %; `anterior_agregado` 155,5 % y -10,0 %.
- `delay_pension_pct_per_year` figura en el código; el documento trata el retraso de jubilación como rango sin nombrar este parámetro.

## REVISION_VALIDACION_PIB

No drift detected

## METODOLOGIA_BASELINE

- Describe capas de datos, un manifiesto y un procedimiento de nowcast. No existen en el código (`grep` en `motor/`, `nucleo_contable/`, `scripts/`) ni en el esquema de `data/baseline_2026-11-27.json`.
- El esquema de campos del baseline que describe el documento no coincide con el del fichero real.
- El README sitúa `data/baseline_2026-11-27.json` como «observaciones iniciales; no es la referencia del núcleo»; el documento lo presenta como base de la simulación.

## REGISTRO_FUENTES

- El documento dice derivarse de `data/source_registry.json`. El JSON contiene 7 entradas con `observations_downloaded_via_api` y 22 con `observations_not_downloaded`, y recoge fuentes que el documento no lista (p. ej. `oecd_eo119`, bloque exterior, descargada el 2026-11-28).
- La tabla marca la OCDE como «exportación pendiente» y no recoge BCE ni los orígenes de demografía, pensiones y cohortes; sus datos están descargados y documentados en otros documentos.
- Cita 8 descargas del piloto (P0.1.1); `data/raw/pilot/manifest.json` lista 8 descargas, coincide.
- `README.md` reconoce que el registro no recoge las fuentes del núcleo; no se cuenta como desfase.

## INFORME_ADQUISICION_PILOTO

- Documento fechado del 2026-11-27 y coherente con `data/raw/pilot/manifest.json` (8 descargas). Indica que el registro de fuentes y su documentación seguían obsoletos; `data/source_registry.json` sí marca 7 entradas como descargadas, por lo que esa observación ya está parcialmente resuelta (la aclaración está en `REGISTRO_FUENTES`).

## INFORME_CARencias_DATOS

- Lista como carencias de datos bloques que ya tienen datos descargados y procesados (sector exterior, demografía, pensiones, cohortes, ingresos legislados, PIB nominal propuesto).
- No registra el archivo local de programas `data/raw/programas/`.

## DICCIONARIO_INDICADORES

- Define los indicadores del baseline inicial. No incluye los indicadores y unidades que el motor emite (`motor/outputs.py` `UNITS`, columnas de `results.csv`) ni los de las capas de pensiones y demografía.

## CATALOGO_POLITICAS

No drift detected (regenerado en memoria desde `politicas/` y comparado: idéntico).

## FASE_0_9_PREPARACION_ESCENARIOS

- Describe los perfiles como «12 áreas, sin medidas». `comparacion/perfiles.py` usa `SCHEMA = "perfil_v2"` y las fichas tienen 17 áreas con 168 (PP) y 302 (PSOE) medidas.
- Indica que el PDF del PSOE estaba bloqueado. `data/raw/programas/` contiene ambos PDF con huellas que coinciden con `politicas/programas_v1.json`.
- Indica un único commit; `git log` muestra dos.

## PROTOCOLO_COMPARACION_POLITICA

- Texto congelado del protocolo 1.0 con referencias a `perfil_v1` y 12 áreas. El esquema vigente es `perfil_v2` (protocolo 1.1, con huella en `politicas/protocolo_registro.json`). Marcado como superado por 1.1 en `AGENTS.md`.

## PREPARACION_EXTRACCION_PROGRAMAS

- Declara que no hay medidas extraídas ni descarga posible de los programas. Las fichas `politicas/perfiles/{pp,psoe}.json` contienen medidas y los PDF están archivados.
- `politicas/legislacion_comun_v1.json` (19 normas, 23 RDL no seleccionados) coincide con lo descrito.

## FASE_1_1_PROTOCOLO_Y_EXTRACCION

- Afirma que la batería de 499 pruebas pasa. En esta ejecución: 499 pruebas, 1 error en `tests/test_extraccion_programas.py` (`ExtraccionReal.test_las_fichas_y_la_comparacion_se_reproducen`): `ValidationError: artefacto no encontrado: '11336 . 11337 .'`, lanzado desde `comparacion/segmentos.py` (`body()`) a través de `scripts/extraccion_construye.py`.
- Causa observada: en la página 49 del programa del PSOE, la salida de `pdftotext` 26.09.0 contiene `138. Limitar la privatización...` sin la cadena de marcadores de nota que espera `artefacts={49: ("11336 . 11337 .", "138."), ...}`. La reproducibilidad de la extracción depende de la versión de `pdftotext`, dependencia que ni este documento ni `README.md` declaran.

## COMPARACION_DOCUMENTAL_29N

No drift detected (regenerado en memoria con `scripts/comparacion_documental.py`: idéntico a lo versionado). La regeneración completa por `scripts/extraccion_construye.py` falla en esta máquina por el motivo descrito en `FASE_1_1_PROTOCOLO_Y_EXTRACCION`.

## README

- Línea 19: el protocolo de comparación figura «sin aplicar». El protocolo 1.1 está aplicado en la extracción (`politicas/protocolo_registro.json`).
- Línea 21: «sin medidas extraídas». Las fichas de ambos programas tienen 168 y 302 medidas (sin cuantificar).
- Línea 18: «perfiles sin completar» frente a fichas `perfil_v2` ya rellenadas con medidas (sin segunda revisión).
- Línea 3: describe 20 ejercicios 2027-2046 con cierre en 2047; el motor y los escenarios simulan 2026-2046 desde 2025 observado (línea 12 lo dice así), de modo que ambas descripciones coexisten sin conciliar.
- Línea 41: indica que `scripts/verificar_integridad.py` es de solo lectura y usa Git, lo cual coincide; no cita la dependencia de `pdftotext` de la prueba de extracción.
- Línea 84: «No hay políticas de pensiones de ningún partido». Las fichas `politicas/perfiles/{pp,psoe}.json` recogen medidas de pensiones de ambos programas (sin cuantificar ni conectadas al motor), por lo que la frase solo es cierta en el sentido de entradas del motor.
