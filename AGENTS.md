# AGENTS.md — Dos Españas

## Propósito

Este repositorio desarrolla un laboratorio económico reproducible: dos economías gemelas que parten de la España real (2025 observado, 2026 año puente) y se simulan hasta 2046 bajo distintas decisiones de gobierno, ya sean programas electorales o decisiones del usuario. Lee `PLAN_MAESTRO.md` y `FUENTES_OFICIALES.md` antes de trabajar.

## Reglas no negociables

1. Neutralidad: no favorecer ni penalizar a PSOE, PP, izquierda o derecha por diseño. Aplicar idénticas condiciones iniciales, restricciones y shocks externos emparejados.
2. Evidencia: no inventar datos, fuentes, parámetros, citas ni efectos causales. Si un dato no está disponible, marcarlo como `null`/pendiente y explicar qué hace falta.
3. Trazabilidad: cada observación debe almacenar URL, organismo, fecha de publicación, periodo observado, unidad, metodología/base y estado (provisional/definitivo/estimación).
4. Separación: distinguir dato observado, previsión oficial, supuesto del modelo, parámetro calibrado y salida simulada.
5. Causalidad: no inferir que una política causó un resultado por mera coincidencia histórica. Documentar mecanismo y evidencia.
6. Simetría: usar la misma ecuación, versión, parámetros generales para ambos países, salvo diferencias justificadas por decisiones o estados endógenos.
7. Contabilidad: validar identidades de cuentas nacionales y presupuestarias; impedir déficits/deuda incoherentes por errores de cálculo.
8. IA: los modelos generativos no calculan ni alteran indicadores cuantitativos. Solo pueden proponer acciones en un formato estructurado sujeto a validación y redactar explicaciones vinculadas a resultados registrados.
9. No construir un índice único de ganador. Presentar indicadores desglosados y distribuciones de incertidumbre.
10. No ejecutar despliegues, compras, llamadas de pago, crear credenciales, publicar datos ni modificar recursos externos sin autorización explícita.

## Flujo de trabajo

- Antes de modificar archivos, inspecciona el repositorio y explica el alcance propuesto.
- Trabaja por fases. No empieces una fase que no esté autorizada. Dentro de un plan aprobado, sigue su regla de continuidad entre bloques (`PLAN_MAESTRO.md` §3).
- Mantén separados los datos originales, los datos normalizados, los parámetros del modelo y los resultados simulados.
- Añade tests a cada ecuación o transformación nueva.
- El motor es determinista: no hay semilla. Registra la versión y la huella `definicion_sha256` para que una simulación se pueda reproducir.
- No sobrescribas los datos fuente originales.
- Actualiza documentación cuando cambie una definición, unidad, fuente o supuesto.

## Estándares técnicos

- Código Python tipado y modular para el motor.
- Funciones puras siempre que sea razonable.
- Unidades explícitas en nombres, esquemas o metadatos.
- Tests para identidades contables, límites, reproducibilidad y simetría inicial.
- Errores de validación claros; no sustituir silenciosamente valores ausentes por cero.
- Evitar dependencias e infraestructura que no sean necesarias para la fase aprobada.

## Estado actual

**Autorizada: Fase 1, núcleo contable** (autorización expresa del responsable del proyecto en la sesión fechada el 28-11-2026). Referencia de datos: `data/processed/core_v2/`, sellada en `nucleo_contable/core_v2_reference.json`. Metodología: `docs/P0_2_MVP_MODEL_SPEC.md` (spec-0.2).

Alcance de la autorización: estado contable de 2025, PIB y componentes, ingresos, gastos, déficit, deuda y pruebas automáticas. Documentación: `docs/FASE_1_NUCLEO_CONTABLE.md`.

Reglas específicas:

- El 10,05 % de `1 − consumo / renta disponible` es un **indicador operativo provisional**. No es una tasa de ahorro de los hogares comparable con estadísticas.
- El sello de `core_v2` solo se actualiza con aprobación explícita.

**Autorizada: Fase 2, motor económico MVP** (autorización expresa del responsable del proyecto en un encargo posterior de la sesión del 28-11-2026). Alcance: motor determinista 2025–2046 en `motor/`, incluidos consumo, inversión, sector exterior y tipos; trayectorias **experimentales** con supuestos explícitos. Documentación: `docs/FASE_2_MOTOR_MVP.md`.

- Toda salida del motor es experimental y no validada. No puede presentarse como proyección de España.
- No se activan comparaciones políticas como resultados validados ni se asignan políticas a partidos.

**Autorizada: Fase 2.1, estabilización económica** (encargo posterior de la misma sesión): sector exterior, incidencia del IVA, robustez fiscal y de deuda, supuestos configurables y un primer backtest histórico solo con observaciones ya descargadas. No se ajustan parámetros para reproducir el pasado. Sin interfaz ni commits.

**Autorizada: adquisición de datos del sector exterior** (encargo posterior): demanda de exportación y competitividad, 2000–2025, de fuentes oficiales (OCDE, BCE, Eurostat). Originales en `data/raw/exterior/`, derivados en `data/processed/exterior_v1/`, documentación en `docs/DATOS_SECTOR_EXTERIOR.md`. No se extiende a otros bloques de datos.

**Autorizada: integración del sector exterior** (encargo posterior): demanda `XMKT`, competitividad BCE `H03.NRD0` (sensibilidad `H03.NRC0`), retardo de un año, muestra 2000–2025 con robustez sin 2009 y 2020–2022, y revisión de `eps_xd`, `eta_x`, `eps_md`, `eta_m` e intensidades importadoras. La demanda exterior futura del 0,6 % sigue siendo un supuesto técnico. Sin datos nuevos, interfaz ni commits. Documentación: `docs/FASE_2_2_SECTOR_EXTERIOR.md`.

- Con una sola elasticidad (`motor_parametros_v2`) el modelo no tiene senda de crecimiento equilibrado; se conserva solo para comparar.

**Autorizada: comercio con elasticidades de corto y largo plazo** (encargo posterior). Corto plazo: estimaciones `v2`, **provisionales y no causales**. Largo plazo: elasticidades de demanda unitarias como **hipótesis**, con ajuste gradual. Solo el bloque exterior; sin datos nuevos ni commits. Documentación: `docs/FASE_2_3_COMERCIO_CORTO_LARGO.md`.

**Cerrado: bloque exterior** (decisión posterior del responsable del proyecto; `motor` 0.6.0). `motor_parametros_v1` es la **referencia de desarrollo** y `motor_parametros_v3` es experimental; se conservan todas las versiones. Las elasticidades unitarias son hipótesis, no estimaciones. No recalibrar sin nueva autorización. Documentación: `docs/CIERRE_BLOQUE_EXTERIOR.md`.

- **Limitación abierta:** si el objetivo interior y la inflación exterior difieren, el modelo no tiene estado estable; esos escenarios son solo exploratorios.

**Autorizada: demografía y mercado laboral** (encargo posterior; `motor` 0.7.0). Datos oficiales en `data/raw/demografia/` y `data/processed/demografia_v1/`; bloque en `motor/demography.py`; escenarios en `escenarios/laboral/`. Documentación: `docs/DEMOGRAFIA_Y_MERCADO_LABORAL.md`.

- Solo la población es proyección oficial. Activos y horas futuros son **supuestos** propios.
- La ecuación salarial es por hora.
- **Limitación abierta:** las prestaciones no responden al envejecimiento; déficit y deuda no valoran la sostenibilidad.
- La configuración PSOE–PP y la interfaz requieren su propio encargo.

**Autorizada: Bloque 2.8, envejecimiento y sostenibilidad fiscal** (encargo posterior; `motor` 0.8.0). Módulo de pensiones en `motor/pensions.py`; datos en `data/raw/pensiones/` y `data/processed/pensiones_v1/`; escenarios en `escenarios/pensiones/`. Documentación: `docs/PENSIONES_Y_SOSTENIBILIDAD.md`. Sustituye la limitación anterior sobre prestaciones solo en los escenarios con `pension_block`.

- Las pensiones se **separan** de D62; nunca se suman. COFOG no es fuente.
- El efecto composición es el supuesto decisivo. No ajustar el modelo para reproducir el Ageing Report o AIReF.
- **Limitación abierta:** sin reacción fiscal, sin ingresos nuevos posteriores a 2025 y sin envejecimiento en sanidad ni cuidados. No es una proyección de sostenibilidad.

**Autorizada: Bloque 0.8.1, ingresos legislados de pensiones** (encargo posterior; `motor` 0.8.1). MEI, cuota de solidaridad y subida legal del tope máximo en `motor/contributions.py`; datos en `data/raw/ingresos_pensiones/` y `data/processed/ingresos_pensiones_v1/`; escenarios en `escenarios/ingresos/`. Documentación: `docs/INGRESOS_LEGISLADOS_PENSIONES.md`.

- Solo se suma el incremento sobre las reglas de 2025. Los parámetros legales se extraen del BOE y no se modifican desde un escenario.
- No se modifican las reglas de gasto ni la evolución de la pensión media.
- **Limitación abierta:** bases estimadas (AEAT), incidencia supuesta y dos cotizaciones aplicables sin cuantificar. La subida condicional del MEI no está activada.

**Autorizada: Bloque 0.8.2, pensiones por cohortes** (encargo posterior; `motor` 0.8.2). Mecanismo en `motor/cohorts.py`; datos en `data/raw/cohortes/` y `data/processed/cohortes_v1/`; escenarios en `escenarios/cohortes/`. Documentación: `docs/PENSIONES_POR_COHORTES.md`.

- El modelo agregado se conserva. Con `cohorts` no se admite `composition`: la pensión media sale de los flujos.
- Ninguna variante se elige por la deuda que produce. Presentar las variantes como rango.
- El coste como empleadoras y los derechos por el tope son cotas superiores.
- **Limitación abierta:** viudedad sobrestimada y crecimiento de la pensión media de 2026 por debajo de lo observado. No ampliar a sanidad, dependencia ni vivienda sin nuevo encargo.

**Autorizada: corrección 0.8.3 de las cohortes** (encargo posterior). Viudedad por fallecimientos de personas casadas (`motor/widowhood.py`) y resto no explicado medido de diciembre a diciembre; datos en `data/raw/cohortes_v2/` y `data/processed/cohortes_v2/`; escenarios `*_v2` en `escenarios/cohortes/`. Documentación: `docs/CORRECCION_PENSIONES_0_8_3.md`. Sustituye la limitación anterior sobre viudedad en los escenarios `v2`; los `v1` reproducen 0.8.2.

- No usar datos de 2026 para estimar parámetros: solo sirven de contraste. No ajustar para igualar la nómina observada.
- El efecto del retraso de la jubilación sobre la pensión inicial es un **rango**, no una estimación.
- **Limitación abierta:** el gasto contributivo de 2026 crece menos que la nómina observada; estado civil constante (Censo 2021) y proporción de altas de viudedad calibrada en un solo año.

**Autorizada: Fase 0.9, preparación de escenarios políticos** (encargo del 29-11-2026; `motor` 0.8.3 sin cambios). Auditoría, catálogo en `politicas/`, perfiles documentales sin completar y capa de escenarios en `comparacion/`. Documentación: `docs/FASE_0_9_PREPARACION_ESCENARIOS.md`.

- La referencia neutral está en `comparacion/referencia_v1.json`: es el rango de las tres variantes de pensiones.
- Una medida de un partido exige evidencia documental. Los perfiles no se convierten en entradas del motor.
- No están autorizadas la extracción de programas, la comparación PSOE–PP ni la interfaz.

**Autorizada: Fase 1.0, protocolo de comparación política** (encargo posterior; sin cambios de motor ni de código). Reglas en `docs/PROTOCOLO_COMPARACION_POLITICA.md`.

- Cambiar una regla exige nueva versión, motivo y declarar qué resultados se habían visto.
- Escribir el protocolo no autoriza la extracción, la ampliación del esquema de perfiles, la configuración de países ni su ejecución.

**Autorizada: preparación de la extracción de programas** (encargo posterior; protocolo 1.0 aprobado; sin cambios de motor). Fichas `perfil_v2`, archivo de programas, senda de PIB nominal propuesta (`data/processed/pib_nominal_v1/`) y legislación común identificada (`politicas/legislacion_comun_v1.json`). Documentación: `docs/PREPARACION_EXTRACCION_PROGRAMAS.md`.

- La senda es un denominador propuesto: desde 2029 es estimación propia. La enmienda 1.1 no está aprobada.
- La legislación común no está cuantificada ni aplicada; la criba solo es sistemática para reales decretos-ley.
- Los programas se descargan a mano; no se sortean bloqueos. No está autorizada la extracción de medidas.

**Autorizada: Fase 1.1, protocolo 1.1 y extracción de programas** (encargo posterior; motor sin cambios). Sustituye la prohibición anterior de extraer medidas. Documentación: `docs/FASE_1_1_PROTOCOLO_Y_EXTRACCION.md`.

- Protocolo vigente 1.1, con huella en `politicas/protocolo_registro.json`: cambiarlo exige nueva versión.
- Solo los programas oficiales de las generales del 29-11-2026. No consultar resultados electorales. Se autoriza la descarga directa; si falla, se pide el fichero.
- La extracción no empieza hasta archivar **ambos** programas.
- No están autorizadas las simulaciones partidistas, declarar un ganador, la interfaz ni los commits.

**Autorizada: extracción de medidas de ambos programas** (encargo posterior, 29-11-2026; motor sin cambios). Fichas en `politicas/perfiles/`, codificación en `politicas/extraccion_v1/`, comparación en `docs/COMPARACION_DOCUMENTAL_29N.md`. Se regeneran con `scripts/extraccion_construye.py` y `scripts/comparacion_documental.py`; no editar las salidas a mano.

- Ninguna medida está cuantificada: los paquetes central y de sensibilidad están vacíos. No presentar eso como ausencia de efectos.
- Las fichas tienen una segunda revisión (24-12-2026) **no independiente**: `docs/revisiones/fichas_2026-12-24.md`. Los criterios de codificación se fijaron después de leer ambos programas.
- No están autorizadas la búsqueda de costes, las simulaciones PSOE–PP, los cambios de motor, la interfaz ni los commits.

**Archivo local de programas (05-12-2026; descarga pedida por el responsable):** los PDF del PP y del PSOE están en `data/raw/programas/`, con huellas que coinciden con `politicas/programas_v1.json`. Los de Vox y Frente Amplio también están archivados ahí, pero no registrados ni leídos, y quedan fuera del protocolo 1.1. El de Frente Amplio lleva fecha de servidor posterior al corte.

**Aprobado: Plan maestro 2.0** (aprobación expresa del responsable, 05-12-2026). Laboratorio primero, programas como paquetes después, coaliciones en la v2. Sustituye las prohibiciones anteriores de este fichero solo en lo que el plan nombra, y cuando llega su bloque.

- **Ejecución por bloques:** `docs/REGISTRO_EJECUCION.md` contiene la lista aprobada de bloques (del 0 al 21), su estado, las decisiones D1–D9 y cómo se arranca. Cuando el responsable diga «empieza», ejecutar la tanda siguiente según el orden del registro, cerrando cada bloque antes de empezar otro, y detenerse al acabarla. Los bloques con parada esperan su aprobación.
- **Protocolo:** vigente el 1.3, sellado el 24-12-2026; las anteriores se conservan en `docs/historico/`. Cambiarlo exige nueva versión.
- **Fases que autoriza el plan:** 0 a 4, 7 y 8. Las fases 5 y 6 están diferidas (D8) y la 9 exige un encargo propio. La interfaz (fase 2) es local, en `127.0.0.1` (D9).
- **Descargas que autoriza el plan:** solo las que nombra cada bloque: COFOG que falte (12), datos de la AEAT y del IVA (15) y búsqueda de costes E1 y E2 (18). Los originales no se sobrescriben.
- **Codex:** bloques 8, 14 y 20, cada ejecución con confirmación expresa en el momento, tras comprobar que no hay `.env`, claves ni datos personales. Sin *review gate*. Para los bloques 8 a 21 rige la ejecución continua aprobada el 24-12-2026 (ver el registro).
- **Git:** sin commits ni push, salvo los commits locales con etiqueta de los hitos de prerregistro (D1). Se sube cuando el responsable dice «súbelo».

**Autorizada: interfaz «Te toca gobernar», primera versión** (encargo del 25-12-2026, posterior al cierre de la v1). Una legislatura jugable en `interfaz/juego.py` y `interfaz/static/juego.*`, para ordenador y en local. Documentación: `docs/DISENO_JUEGO.md`.

- No toca `motor/`, `comparacion/` ni `politicas/`, que siguen congelados. Sin puntuación, sin ganador y sin simular programas de partidos.
- La deuda se enseña primero en euros: el porcentaje del PIB puede bajar aunque se deba más.
- **Limitación abierta:** pensiones, paro, otras prestaciones y cotizaciones no se pueden mover.

**Autorizada: preparación para publicar el repositorio** (encargo del 26-12-2026; motor, protocolo y fichas sin cambios). README público, `LICENSE` (MIT), `LICENCIAS_Y_FUENTES.md` y aviso en `maquetas/sanidad_12_anos.html`. El detalle técnico está en `docs/ESTADO_TECNICO.md`.

- Subir los cambios y hacer público el repositorio exigen un visto bueno aparte. El historial no se reescribe: los hitos de prerregistro dependen de sus commits.

**No están aprobados:** proyecciones presentadas como válidas, resultados de escenarios PSOE/PP antes del bloque 21, shocks estocásticos y catálogo de eventos, Monte Carlo, vivienda, la descarga masiva de datos, nuevas APIs externas y el despliegue.
