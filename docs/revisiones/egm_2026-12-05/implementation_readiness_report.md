# Etapa 9: preparación para implementar

**Revisado:** `PLAN_MAESTRO.md`, desde «# 4. FASES» (línea 148) hasta el final, contrastado con el repositorio.
**Revisores:** `egm-codebase-details` y `egm-implementation-readiness`, en Sonnet y con contexto limpio. Solo leen; no ejecutaron la suite.

## Detalle de código (`egm-codebase-details`)

### Bloqueantes

**B1. Los indicadores «derivados» ya salen del motor** (Fase 1, línea 167; §5, líneas 253–255; §2, línea 83).
- `gdp_per_capita_eur_2025` (`motor/engine.py:572`) es `None` si el entorno no trae `population_ths`; los escenarios con `labour_block` sí la traen.
- `wage_real_eur_2025` (`motor/engine.py:602`) se calcula como `wage_eur / (pd · vat_wedge · energy_wedge)`.
- Los dos están en `UNITS` (`motor/outputs.py:52` y `:65`) y en `results.csv`.
- `labour_table` (`motor/demography.py`, hacia las líneas 429–440) añade PIB por habitante, horas por ocupado, horas totales y PIB por persona de 15 a 64 años, en `laboral.csv` y solo con `labour_block`.
- El gasto en pensiones no está en `UNITS`: solo en `pensiones.csv` (`motor/pensions.py:pension_table`), con `pension_block`.
- Corrección: convertir el punto en «exponer en el laboratorio los valores existentes», fijar por escrito la fórmula de referencia (`docs/DICCIONARIO_INDICADORES.md` solo documenta `gdp_per_capita_nominal`) e indicar de qué tabla sale cada indicador.

**B2. No hay semilla** (§0, principio 6, líneas 168–170).
- `motor/` no usa `random`. `motor/engine.py:691` dice «Determinista: no usa aleatoriedad» y `motor/outputs.py:122` escribe `"seed": None`.
- Corrección: «El motor es determinista; la reproducibilidad la garantiza la huella `definicion_sha256`». Quitar «semilla» de §0 y del principio 6.

**B3. Sellar el 1.2 como dice la Fase 0, paso 1, rompe un test** (línea 152).
- `tests/test_extraccion_programas.py:487-495` (`Protocolo.test_la_version_vigente_coincide_con_su_huella_registrada`) comprueba la huella de cada `fichero` del registro y exige que `protocolo-1.1` esté `vigente` con `programas_leidos_al_registrar == False`.
- Cambios exactos que debe listar el paso:
  - `politicas/protocolo_registro.json`: en el 1.1, `fichero` pasa a `docs/historico/PROTOCOLO_COMPARACION_POLITICA_1.1.md` (mismos bytes, misma huella) y `estado` a `sustituida`; nueva entrada `protocolo-1.2`, `vigente`, con los campos `*_al_registrar` (programas leídos = true).
  - `tests/test_extraccion_programas.py`, clase `Protocolo`: pasar a `protocolo-1.2` y afirmar `programas_leidos_al_registrar == True`, con el motivo documentado.
  - Enlaces que hay que reescribir: `docs/FASE_1_1_PROTOCOLO_Y_EXTRACCION.md:20`, `politicas/extraccion_v1/CRITERIOS.md:3`, `README.md:19` y `docs/README.md:6`.

### Importantes

**M1. La Fase 1 no reutiliza `comparacion/escenarios.py`.**
- Ya existen `Environment` (con `with_shocks`), `World`, `run_world`, `environment_fingerprint`, `override_years`, `differences` (que rechaza entornos distintos), `PERIODS`, `BRIDGE_YEARS`, `NEUTRAL` y `PolicyInputs.with_change` (`motor/inputs.py:387`).
- `tests/test_preparacion_escenarios.py` ya prueba el intercambio de A y B, que derivar una rama no altera la original, el rechazo de entornos distintos y la coincidencia del neutral con la referencia.
- Corrección: «capa nueva sobre `comparacion/escenarios.py`». Lo nuevo es la rama con id, nombre, padre, financiación y secuencia de gobiernos, y las pruebas de herencia, financiación, inviabilidad y conversión iterativa.

**M2. Cualquier fichero nuevo o cambio en `motor/` rompe la huella y el neutral.**
- `definicion_sha256` (`motor/outputs.py:97-105`) incluye el sha256 de todos los `motor/*.py` y `nucleo_contable/*.py`.
- `comparacion/referencia_v1.json` fija esa huella por escenario y `Referencia.test_los_resultados_de_referencia_se_reproducen` exige `version_motor == "0.8.3"`.
- Tocar el motor en las Fases 3 a 6 obliga a subir la versión y regenerar `resultados/motor_0.8.3/*`, `resultados/codigo_motor_X.zip`, `comparacion/referencia_v1.json`, `politicas/catalogo_v1.json` y `docs/CATALOGO_POLITICAS.md` (`scripts/catalogo_documenta.py`).
- Corrección:
  - el código de la Fase 1, fuera de `motor/` y `nucleo_contable/` (por ejemplo, `comparacion/laboratorio.py`);
  - definir si la huella de rama incluye el código o solo el contenido, y qué versión de motor referencia;
  - un paso de «regeneración de referencias» al cerrar cada fase que toque el motor.

**M3. Las palancas por economía chocan con `Environment`** (Fases 4, 5 y 6).
- Revalorización, edad de jubilación, cotizaciones y horas por ocupado viven en `ExogenousInputs` (`pensions`, `contributions`, `labour`, `series`). Esos campos son comunes por diseño: `Environment.exogenous`, protocolo §7, `environment_fingerprint` y `differences()`.
- `PolicyInputs` solo admite los 5 instrumentos de `INSTRUMENTS` (`motor/inputs.py:347`).
- La Fase 5 cita `motor/cohorts.py`, pero la revalorización y la edad están en `motor/pensions.py` (`revaluation_*`, `RetirementShift`) y `motor/demography.py` (`apply_blocks`). `retirement_age_moves_activity` mueve `labour_force_ths`, que es una serie común.
- Las horas de la Fase 6 también son una serie común, y `shock.hours_fraction` se aplica en `engine._predetermined`.
- Corrección: decidir el mecanismo (por ejemplo, una capa por economía sobre el exógeno común) y listar los ficheros que se modifican en cada fase.

**M4. La financiación F0/F1/F2 no está definida para el laboratorio** (línea 165).
- El protocolo 1.1 §5 la define solo para el saldo de un paquete de programa. El borrador 1.2 deja las decisiones de usuario fuera del protocolo y no las define.
- Compensar con `g` una decisión que ya usa `g` es circular. No se dice si la compensación es anual, ni cómo se convierte un importe en euros.
- Ya existe `motor/sensitivity.py:57-89` (`viability()`, `NoSolutionError`). Reutilizarlo para «inviable».
- Corrección: escribir la regla exacta (qué compensa a qué, cuándo y con qué signo).

**M5. Conversión iterativa sin ubicación** (línea 166).
- `comparacion/pib_nominal.py` (`pct_of_gdp`, `load_path`) ya da la senda común.
- El PIB nominal propio (`pd · gdp`, `engine.py:329`) no está en `Trajectory.values`; hay que leer `record.state`. El PIB potencial nominal se deriva.
- Faltan módulo, función, firma y tolerancia (la del protocolo: 1e-6 y como máximo 50 iteraciones). Solo la necesita la Fase 7 para los importes fijos; aclarar si va en la Fase 1.

**M6. No se nombra el entorno del neutral.**
- El motor usa por defecto `escenarios/tecnico_constante_v1.json` (`motor/__main__.py:35`). La referencia (`comparacion/referencia_v1.json`) es el rango de las tres variantes de pensiones, con `demanda_coherente` como sensibilidad. Los tests usan `cohortes_moderada_v2`.
- Corrección: nombrar el entorno por defecto del laboratorio.

**M7. No hay lista de ficheros por fase.**
- Falta dónde van `ejecutar_escenario`, la orden de línea de comandos, el almacenamiento de ramas, el formato de los escenarios de usuario y los tests nuevos.
- La pila de la Fase 2 queda «para el principio de la fase», y el repositorio es solo biblioteca estándar (`README.md:36`).
- Corrección: una tabla por fase con ruta, acción, qué cambia y test asociado.

**M8. La Fase 3 ignora los datos COFOG que ya hay.**
- `data/processed/core_v2/core_catalog.json` (líneas 784–898) trae `gov_10a_exp` de Eurostat desde 1995 para GF02, GF07, GF09, GF10 y GF1002, con `cofog_defence_gdp_pct`. Lo descargó `scripts/p0_2_ext_descarga.py` con el patrón de `scripts/descarga_comun.py`.
- La descarga nueva se limita a lo que falta (I+D, desglose de «otras») y va a una carpeta nueva, por ejemplo `data/processed/cofog_v1/`, porque `core_v2` está sellado.
- Los límites de `g` e `ig` (`motor/inputs.py:351-352`) los comprueban `tests/test_preparacion_escenarios.py:77-78,181-184`, `politicas/catalogo_v1.json` y `comparacion/perfiles.py:375`. La Fase 3 debe listarlos.

### Menores

- **N1.** El patrón `cohortes_*_v2.json` casa con cuatro ficheros; incluye `cohortes_moderada_demanda_coherente_v2.json`, que es sensibilidad. Nombrar las tres rutas.
- **N2.** «Las tres variantes de pensiones» es ambiguo (12 ficheros en `escenarios/pensiones/`, 11 en `cohortes/`). Explicar por qué se omiten los parámetros `v2`.
- **N3.** `perfil_v2` ya existe (`comparacion/perfiles.py:31`, `politicas/perfiles/`): «mantener», no «crear».
- **N4.** `politicas/programas_v1.json` solo registra PP y PSOE. Nombrar el comando que verifica las huellas: `scripts/verificar_integridad.py` no las cubre.
- **N5.** De `.opencode/skills/` se borraron 13 ficheros, no se movieron. Aclarar que son herramientas, no históricos.
- **N6.** `docs/REGISTRO_EJECUCION.md` no existe y ninguna fase lo crea.
- **N7.** `ExtraccionReal` se salta si faltan los PDF o `pdftotext`. No hay `requirements`; decidir dónde se registra la versión de poppler.
- **N8.** No se pudo verificar que `/codex:adversarial-review` exista en este entorno.

## Preparación (`egm-implementation-readiness`)

**Veredicto:** no pasa el estándar. Ninguna fase de la 1 a la 7 se puede ejecutar sin tomar decisiones de diseño que no están escritas. La Fase 0 es casi ejecutable; la Fase 9 está bien fuera de la v1. Ninguna fase lista ficheros y solo la Fase 1 tiene pruebas.

### Transversales

- **A1 (bloqueante). No hay procedimiento para cambiar el motor.** Coincide con M2. Propone un protocolo de cambio en §3:
  1. subir la versión;
  2. archivar el código anterior (precedente: `resultados/codigo_motor_0.5.0.zip`);
  3. crear `referencia_v2` sin tocar la v1;
  4. actualizar el catálogo y los tests que fijan la versión;
  5. anotarlo en `docs/REGISTRO_EJECUCION.md`;
  6. prueba de regresión: con los instrumentos nuevos a 0, los `results.csv` existentes salen idénticos byte a byte.

  También fija huellas `tests/test_comercio_corto_largo.py:108-115`.
- **A2 (importante).** Tabla de ficheros por fase (crear / modificar / no tocar). Para la Fase 1 propone un paquete nuevo fuera de `motor/` con tests `tests/test_laboratorio_*.py`.
- **A3 (importante). Las tareas de diseño de Opus no tienen entregable.** Propone un `docs/DISENO_FASE_N.md` por fase (firmas, esquemas, ecuaciones y unidades, límites, pruebas, ficheros) y una puerta: Sonnet no empieza sin ese documento.
- **A4 (importante).** Declarar la línea base (498/499; único fallo esperado, `ExtraccionReal`), el comando exacto (`python3.14 -m unittest discover -s tests`) y qué test comprueba huellas, `core_v2` y baseline.
- **A5 (menor).** Plantilla de `docs/REGISTRO_EJECUCION.md` en la Fase 0.

### Fase 0

- **B1 (bloqueante).** El 1.2 es un borrador de diferencias. Falta quién redacta el texto integrado, la lista cerrada de secciones que cambian, un diff 1.1 → 1.2 que solo toque esas secciones y la lista de hallazgos EGM aceptados y rechazados.
- **B2 (bloqueante).** La decisión de áreas (12 o 17) condiciona el texto que se sella. Si se quedan 12, decir que las 299 medidas fuera de áreas no tienen ficha.
- **B3 (importante).** JSON exacto de la entrada 1.2 y del cambio del 1.1 (ruta con sufijo `_1.1`, `sustituida`, misma huella LF). Los booleanos del 1.2 no se copian del 1.1.
- **B4 (importante).** Buscar todas las referencias a `PROTOCOLO_COMPARACION_POLITICA` sin tocar ficheros sellados.
- **B5 (importante).** `AGENTS.md` dice «No están aprobados: … la interfaz» y «cada fase nueva requiere autorización expresa», lo que contradice la regla de continuidad. Indicar el texto nuevo y qué fases y descargas autoriza el plan.
- **B6 (importante).** Nombrar el comando que comprueba las huellas de los programas y decir qué pasa con Vox y Frente Amplio.
- **B7 (menor).** Lista de comprobación para cerrar la Fase 0.

### Fase 1

- **C1 (bloqueante). El modelo de datos no está definido:** el esquema de rama, qué es un «gobierno» antes de que existan los paquetes, el entorno por defecto, el identificador, qué entra en la huella y cómo se canoniza, qué prevalece si coinciden una decisión de usuario y un gobierno, y la persistencia. Pide un esquema JSON con un ejemplo completo.
- **C2 (bloqueante).** Falta el módulo, la firma y el retorno de `ejecutar_escenario`, el tipo de «inviable» (no es `AccountingError`), la orden y su salida, y decir si se extiende `python -m motor`. El código va fuera de `motor/`.
- **C3 (bloqueante). Financiación F0/F1/F2:** conversión entre denominadores (`irpf` sin cuña de IVA, `g` sobre el potencial), compensación con el mismo instrumento, si es por decisión o por año, rango de viabilidad y un caso resuelto con números.
- **C4 (importante). Conversión iterativa.** Falta la entrada en euros y cómo se reconstruye el «PIB sin cuña» (`gdp_ex_wedge`, variable local en `engine.py:329`) sin tocar el motor. Falta también la unidad a la que se aplica la tolerancia y el error si no converge.
- **C5 (importante).** Indicadores: coincide con B1 de arriba. Además, qué se muestra si falta la población.
- **C6 (importante). Herencia:** distinguir «no menciona» de «fija a 0», qué pasa al vencer una medida temporal y dónde se documenta. Citar `override_years`.
- **C7 (importante).** Lista de tests con nombre y aserción. El intercambio A/B se comprueba con igualdad exacta de `results_csv`.
- **C8 y C9 (menores).** Semilla `null` y la orden exacta del entregable, con sus indicadores y años.

### Fase 2

- **D1 (bloqueante).** «La pila se decide al empezar» delega la mayor decisión de diseño. Hay que fijarla: `http.server` en `127.0.0.1` y gráficos en SVG propio o con una biblioteca concreta y su versión.
- **D2–D8 (importantes):**
  - qué gobiernos ofrece el selector antes de la Fase 7;
  - una tabla por gráfico con la clave de `results.csv`, la unidad y si la diferencia va en pp o en %, y qué hacer si el divisor es cero;
  - un fichero de metadatos para la transparencia, ligado a `docs/DICCIONARIO_INDICADORES.md`, y «hogares: no evaluable» visible ya en esta fase;
  - el cruce de variantes (¿5 o 6?) y cómo se presenta;
  - el formato de guardar y exportar;
  - la paleta neutra con contraste;
  - las pruebas del servidor.
- **D9 (menor).** Lista de comprobación de neutralidad visual.

### Fases 3 a 6

- **E1–E4 (bloqueantes, Fase 3):**
  - fuente y tabla exactas (ver M8);
  - qué códigos COFOG componen cada partida (I+D está repartida entre funciones; la protección social no contributiva no se puede separar en COFOG);
  - a qué instrumento va cada categoría SEC (P.3, P.51g; D.3, D.4, D.6 y D.9 quedan fuera) y cómo se reparte el euro marginal;
  - los límites nuevos y un criterio medible de «la ecuación aguanta».
- **E5 y E6 (importantes).** Los efectos productivos no entran en esta fase. Dónde se convierten las partidas y cómo se prueba.
- **F1 (bloqueante, Fase 4). Método de E5:**
  - tablas de la AEAT y del IVA, y dato para Sociedades;
  - cómo se proyectan las bases hasta 2046;
  - el método del rango;
  - el esquema de entrada;
  - el fichero de registro del método, que debe existir antes de aplicarlo.
- **F2 (bloqueante). Cotizaciones por economía:** unidad, límites, retardos, ecuación, incidencia y simetría, y cómo se evita la doble contabilización con `contributions.py`.
- **F3 y F4 (importantes).** Cómo se conecta la calculadora con el laboratorio. Pruebas con cifras conocidas.
- **G1 (bloqueante, Fase 5).** La edad por economía mueve los activos (`apply_blocks`), que son una serie común, y `Environment` comparte un único `ExogenousInputs`. Coincide con M3.
- **G2 y G3 (importantes).** Nombrar las tres variantes. Unidades, límites y pruebas del instrumento.
- **H1 (bloqueante, Fase 6). Salario mínimo:** no hay ecuación, unidad, canal ni rango de elasticidades con fuentes. El efecto nulo debe ser uno de los extremos.
- **H2–H4 (importantes):**
  - la jornada es una serie común;
  - para el empleo público falta cuánto cuesta cada empleado y cómo se evita contarlo dos veces con la Fase 3;
  - hay que decidir si las horas son un indicador.

### Fases 7 a 9

- **I1–I6 (importantes):**
  - elegir la opción de poppler;
  - criterio y formato de la segunda revisión;
  - procedimiento de búsqueda de costes. «Primero las de mayor peso fiscal» es circular y arriesga la neutralidad: ordenar por instrumento y área;
  - ficheros de congelación y tamaño de la batería;
  - qué modalidad usa cada plantilla;
  - implementar la etiqueta «Condicional (estimación propia)».
- **J1 (importante). La Fase 8 llega tarde.** La Fase 7 ya ejecuta la batería y aplica etiquetas, y eso ya es interpretar. Congelar en la 7 y ejecutar y etiquetar solo después de la 8.
- **J2 (importante).** Procedimiento de Codex: quién lo lanza, con qué contexto, dónde se guarda, cómo se comprueba que no hay secretos y dónde se registran los P0, P1 y P2.
- **K1 (menor).** «No evaluable» es un requisito de la Fase 2. Los autónomos dependen de la Fase 4.

**Orden de corrección que propone:** A1–A3; Fase 0 (B1–B3); diseño de la Fase 1 (C1–C4); pila de la Fase 2; las Fases 3 a 6 no empiezan sin su documento de diseño.
