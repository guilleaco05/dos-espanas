# 2ESPAÑAS — PLAN MAESTRO 2.0

**Laboratorio económico de España 2027–2046**

- **Responsable del proyecto:** Guillermo
- **Agente:** Claude
- **Fecha:** 05-12-2026
- **Estado:** plan aprobado el 05-12-2026 y corregido ese día tras la [revisión EGM](docs/revisiones/egm_2026-12-05/consolidated_review_report.md). El texto corregido está pendiente de revisión del responsable (parada del bloque 2).
- **Sustituye a:** el [borrador del responsable](docs/historico/PLAN_MAESTRO_borrador_responsable_2026-12-05.md) del 05-12-2026.
- **Motor de partida:** 0.8.3
- **Protocolo de comparación:** [1.2 vigente](docs/PROTOCOLO_COMPARACION_POLITICA.md), sellado el 24-12-2026. La [1.1](docs/historico/PROTOCOLO_COMPARACION_POLITICA_1.1.md) se conserva.
- **Avance:** [registro de ejecución](docs/REGISTRO_EJECUCION.md), con los bloques, su estado y las decisiones D1–D9.

Los términos propios del proyecto están en el [glosario](#12-glosario).

---

## 0. Qué se construye

**Problema.** El motor actual compara dos economías con cinco instrumentos agregados. No permite decidir por partidas ni cambiar de gobierno, y hoy ninguna medida de los programas está representada en él.

**Objetivo.** Un laboratorio que parte de la España real (2025 observado, 2026 año puente) y simula su economía año a año hasta 2046 bajo distintas decisiones de gobierno. Tiene dos usos sobre el mismo motor:

1. **Laboratorio de decisiones.** Sobre cualquier escenario, el usuario toma decisiones de gobierno, como «defensa al 5 % del PIB desde 2028, financiada con deuda», y compara el resultado con el escenario de partida.
2. **Simulación de gobiernos.** Se elige quién gobierna en cada economía y se aplica su programa electoral. En la v1, los del PSOE y del PP.

Hay siempre dos economías, A y B, con el mismo estado inicial, el mismo entorno exterior, los mismos shocks y los mismos parámetros. Las diferencias solo pueden venir de las decisiones.

Es un experimento contrafactual condicionado al modelo. No predice lo que pasará ni dice qué partido gobernaría mejor.

### Tipos de escenario

Nunca se mezclan ni se presentan unos como otros.

| Tipo | Qué contiene | Reglas |
|---|---|---|
| **Neutral** | Statu quo legal de 2025 y su evolución | Referencia común; inmutable |
| **Paquete de programa** | Medidas extraídas de un programa oficial, congeladas con huella | Protocolo de comparación vigente: evidencia, costes, batería y etiquetas de conclusión |
| **Escenario de usuario** | Cualquier otro, incluida cualquier secuencia de gobiernos o una plantilla de programa | No se presenta como resultado de un programa. Con plantilla, hereda la divulgación del protocolo (apartado 0 de la 1.2) |

### Principios

Rigen las reglas no negociables de [AGENTS.md](AGENTS.md). El plan añade:

1. Ramas inmutables: una variante nunca altera su escenario de origen.
2. El motor es determinista: no hay semilla. La reproducibilidad la garantizan la versión y la huella `definicion_sha256`.
3. Un mecanismo sin evidencia se marca como hipotético, se muestra con rango y se aplica igual a ambas economías.
4. Rangos, no un único número.
5. Ningún índice de ganador, puntuación ni color que lo sugiera.
6. Toda salida lleva el estado `experimental_no_validado`.

---

## 1. Decisiones del responsable (05-12-2026)

| Tema | Decisión |
|---|---|
| Prioridad | Primero el laboratorio con palancas; los programas se incorporan como paquetes a medida que se puedan cuantificar |
| Partidos en la v1 | Gobiernos de un solo partido, PSOE y PP. Los programas de Vox y Frente Amplio están archivados en local para la v2 |
| Coaliciones | v2 |
| Costes | Se admite el cálculo propio reproducible y marcado (E5), solo para IVA, IRPF y Sociedades. No cubre el gasto (D5) |
| Cotizaciones y pensiones por economía | Se mantienen en el protocolo 1.2, con el instrumento sellado antes de asignarle medidas (D4) |
| Áreas de extracción | Las 17 de las fichas `perfil_v2` (D2) |
| Mandatos | El laboratorio permite elegir gobierno por legislatura |
| Horizonte | 2027–2046 |
| Palancas v1 | Gasto por partidas, impuestos y cotizaciones |
| Fases 5 y 6 | Pensiones y jubilación por economía y mercado laboral quedan diferidas; sus medidas, `excluida_motor` (D8) |
| Límites | Tres zonas: validada, extrapolación marcada e inviable (D6) |
| Inversión pública | `ig` se divide en un canal con efecto de oferta y otro sin efecto modelado; el peso es un parámetro hipotético cuyo rango incluye 0 (D7) |
| Interfaz | `http.server` de la biblioteca estándar en `127.0.0.1`, página estática y gráficos en SVG propio, sin dependencias (D9) |
| Usuarios | Local primero; diseño publicable después. No se despliega nada sin autorización expresa |
| Prerregistro | Commit local sin push y etiqueta anotada en cada hito (D1) |
| Protocolo 1.1 | Al sellar la 1.2 se mueve sin editar a `docs/historico/` (D3) |
| v2 | Vivienda, autónomos, incentivos a la contratación de colectivos y economía de los hogares |

---

## 2. Punto de partida: qué hace hoy el motor y qué no

**Palancas por economía** (`motor/inputs.py`), en desviación frente al statu quo de 2025:

| Instrumento | Unidad | Límites |
|---|---|---|
| `iva` | Recaudación ex ante, pp del PIB sin cuña de IVA | −2 a +2 |
| `irpf` | Recaudación ex ante, pp del PIB sin cuña de IVA | −3 a +3 |
| `is` | Recaudación ex ante, pp del PIB sin cuña de IVA | −1,5 a +1,5 |
| `g` | Consumo público, pp del PIB potencial | −2 a +2 |
| `ig` | Inversión pública, pp del PIB potencial | −1,5 a +2 |

**Comunes a ambas economías, sin palanca por economía:** cotizaciones, revalorización de pensiones, edad de jubilación, transferencias extraordinarias y series laborales. Hoy solo cambian con el escenario, igual para las dos.

**Lo que el motor no calcula:** gasto por funciones (defensa, sanidad, educación, I+D), salario mínimo, vivienda, distribución de la renta, pobreza, colectivos concretos y autónomos.

**Defensa al 5 % del PIB no cabe hoy.** El último dato del repositorio es un 0,89 % del PIB (2024, provisional, función GF02 de la COFOG, que no es la definición de la OTAN). Faltan unos 4,1 puntos, más que la suma de los máximos de `g` e `ig` (4), que además se miden sobre el PIB potencial. Fuera de los límites las ecuaciones no están justificadas.

**Cobertura de los programas** (extracción v1, 29-11-2026): 302 fichas del PSOE y 168 del PP. Ninguna medida está representada en el motor. No hay costes E1 ni E2; solo 7 fichas con coste E4 (8 cifras), todas del PSOE. Por eso los programas no pueden ser lo primero.

---

## 3. Forma de trabajo

### 3.1. Ciclo de un bloque

El trabajo se divide en los bloques del [registro](docs/REGISTRO_EJECUCION.md). Cada orden del responsable («empieza») ejecuta la tanda siguiente del registro, bloque a bloque. Al cerrar cada uno:

1. Pasan sus pruebas y la suite: `/opt/homebrew/bin/python3.14 -m unittest discover -s tests`. El `python3` 3.9 del sistema no sirve. La línea base se declara en el registro.
2. Pasa `/opt/homebrew/bin/python3.14 scripts/verificar_integridad.py` (originales, derivados, programas, `core_v2` y baseline). Las huellas de los protocolos las comprueba la suite.
3. Se anota el resultado en el historial del registro y el bloque pasa a `hecho`.
4. Un bloque con parada espera la aprobación del responsable. Sin parada, se sigue con el siguiente de la tanda; al acabarla, se detiene el trabajo.

### 3.2. Cuándo detenerse antes de cerrar

- Aparece una decisión que el bloque no especifica: se pregunta, no se inventa.
- Falta un documento o un dato imprescindible, o una fuente no se puede verificar.
- Avanzar exige inventar un dato o una relación económica.
- Hay riesgo de perder o sobrescribir datos.
- Una incoherencia impide cumplir el criterio del bloque.

Mientras llega la respuesta, se puede avanzar en lo independiente dentro del mismo bloque, y se anota el bloqueo.

### 3.3. Documento de diseño por fase

Las fases 1 a 4 empiezan con `docs/DISENO_FASE_N.md`: firmas, esquemas, ecuaciones y unidades, límites, pruebas y lista exacta de ficheros. **No se implementa nada de una fase sin ese documento.** La Fase 7 se rige por el protocolo.

### 3.4. Cambio de motor

Cualquier fichero nuevo o modificado en `motor/` o `nucleo_contable/` cambia la huella `definicion_sha256` de todos los escenarios. Un cambio de motor sigue estos pasos:

1. Antes de editar, comprobar que el código vigente está archivado en `resultados/codigo_motor_X.zip` con su huella.
2. Subir la versión del motor.
3. Probar la regresión: con los instrumentos nuevos a 0, los `results.csv` anteriores salen idénticos byte a byte.
4. Generar los resultados de la versión nueva y una referencia nueva (`comparacion/referencia_v2.json` y siguientes). La anterior y sus resultados no se tocan.
5. Actualizar `politicas/catalogo_v1.json`, `docs/CATALOGO_POLITICAS.md` (con `scripts/catalogo_documenta.py`), `comparacion/perfiles.py` si cambian los límites, y los tests que fijan versión, huellas o límites, documentando el motivo.
6. Anotarlo en el registro.

### 3.5. Modelos y subagentes

- Sonnet, con el esfuerzo que fija el registro para cada bloque (bajo, medio o alto, que en `/effort` son `low`, `medium` y `high`). Opus solo si el responsable lo pide; el registro lo ofrece para el diseño de la Fase 1.
- Sin subagentes salvo petición expresa. Si se piden, usan Sonnet, reciben un encargo cerrado y no toman decisiones metodológicas.

### 3.6. Auditorías con Codex

- Tres momentos: Fase 1 terminada (bloque 8), método E5 antes de aplicarlo (bloque 14) y auditoría completa antes de ejecutar los paquetes (bloque 20).
- **Cada ejecución necesita confirmación expresa en el momento.** Codex envía diff, código e historial de la sesión a OpenAI: antes se comprueba que no hay `.env`, claves, tokens ni datos personales. No se activa el *review gate*.
- Es de solo lectura (`/codex:adversarial-review`, con el modelo por defecto del plugin).
- El informe se guarda en `docs/revisiones/codex_AAAA-MM-DD/`. Los hallazgos se clasifican en P0, P1 y P2, y su resolución se anota en el registro.
- Cada P0 o P1 resuelto deja una prueba de regresión.

### 3.7. Reglas fijas

- Sin commits ni push, salvo los commits locales con etiqueta de los hitos de prerregistro (D1). Se sube cuando el responsable dice «súbelo».
- No se borran archivos históricos ni se revierten cambios de otras fases.
- Las expectativas de un test no se cambian para que pase. Primero se comprueba si el criterio sigue siendo válido y se documenta el cambio.
- Solo se descargan los datos que cada fase nombra. Los originales no se sobrescriben y el sello de `core_v2` solo cambia con aprobación expresa.

---

## 4. Fases

El contenido y el estado de cada bloque están en el [registro](docs/REGISTRO_EJECUCION.md). Aquí están el objetivo y las reglas que valen para la fase.

| Fase | Bloques | En la v1 |
|---|---|---|
| 0. Gobernanza | 0–4 | Sí. Bloquea el resto |
| 1. Laboratorio | 5–8 | Sí |
| 2. Interfaz local | 9–10 | Sí |
| 3. Gasto por partidas | 11–13 | Sí |
| 4. Impuestos y cotizaciones | 14–16 | Sí |
| 5. Pensiones y jubilación | — | Diferida (D8) |
| 6. Mercado laboral | — | Diferida (D8) |
| 7. Programas como paquetes | 17–19 | Sí |
| 8. Auditoría, ejecución y cierre | 20–21 | Sí |
| 9. v2 | — | No |

### Ficheros por fase

En ninguna fase se tocan los originales ya archivados en `data/raw/`, `core_v2`, `comparacion/referencia_v1.json`, `resultados/motor_0.8.3/` ni las versiones sustituidas del protocolo. Los nombres exactos de los ficheros nuevos los fija el diseño de cada fase.

| Fase | Crear | Modificar | No tocar |
|---|---|---|---|
| 0 | Copia de la 1.1 en `docs/historico/`; texto extraído con huella para `ExtraccionReal` | Plan, `AGENTS.md`, protocolo y su registro, `tests/test_extraccion_programas.py`, enlaces y documentación desfasada | `motor/`, `parametros/` |
| 1 | `docs/DISENO_FASE_1.md`, módulos en `comparacion/`, `tests/test_laboratorio_*.py` | Lo que liste el diseño dentro de `comparacion/` | `motor/`, `nucleo_contable/` |
| 2 | `docs/DISENO_FASE_2.md`, interfaz en carpeta propia, metadatos de transparencia, tests | `docs/DICCIONARIO_INDICADORES.md` | `motor/`, `nucleo_contable/` |
| 3 | `docs/DISENO_FASE_3.md`, scripts de COFOG, originales nuevos, `data/processed/cofog_v1/` | `motor/` (§3.4), `comparacion/` | `core_v2` |
| 4 | `docs/DISENO_FASE_4.md`, `politicas/metodo_e5_registro.json`, calculadora fuera de `motor/`, datos de la AEAT y del IVA | `comparacion/perfiles.py` (E5), `motor/` (§3.4) | La calculadora no lee `politicas/perfiles/` |
| 7 | Informe de cobertura y registros de congelación | `politicas/extraccion_v1/` (las fichas se regeneran con `scripts/extraccion_construye.py`, no a mano) y la traducción a instrumentos en `comparacion/` | `motor/` |
| 8 | `docs/revisiones/codex_AAAA-MM-DD/`, resultados de la batería, guía de uso | Lo que exijan los P0 y P1 (§3.4 si toca el motor) | Paquetes y batería congelados, salvo corrección documentada según el protocolo |

### Fase 0 — Gobernanza

Reglas, plan y documentación coherentes antes de escribir código. El protocolo 1.2 se sella como dice su apartado «Sellado», con parada previa al final del bloque 2. En ese bloque se corrige también `ExtraccionReal`, el único test que falla, para que la suite pueda quedar en verde.

### Fase 1 — Capa de laboratorio sobre el motor actual

Sin tocar ecuaciones ni `motor/`. Se trabaja con los cinco instrumentos existentes.

**Base que se reutiliza** (`comparacion/escenarios.py`): `Environment`, `World`, `run_world`, `environment_fingerprint`, `override_years`, `differences` y `PolicyInputs.with_change`. `tests/test_preparacion_escenarios.py` ya prueba la identidad, el intercambio de A y B, que derivar una rama no altera la original, el rechazo de entornos distintos y la coincidencia del neutral con la referencia.

**Rama inmutable.** Identificador, nombre, rama padre, huella, entorno, políticas por economía, financiación, secuencia de gobiernos y procedencia. La huella no incluye el nombre, la etiqueta ni el padre. El esquema JSON, con un ejemplo completo, va en el diseño.

**Gobiernos.** Por legislatura: 2027–2030, 2031–2034, 2035–2038, 2039–2042 y 2043–2046. Son periodos de cuatro ejercicios completos, un supuesto, y no una previsión electoral.

**Herencia entre legislaturas** (supuesto del laboratorio):
- El nivel de cada instrumento es la suma de las medidas vigentes, y los límites se comprueban sobre la suma.
- Una medida sigue vigente hasta que vence o un gobierno la revoca expresamente. No mencionarla no la revoca.
- Al vencer una medida temporal se vuelve al acumulado de las demás, no a 0. Hoy un `PolicyChange` con duración vuelve a 0.
- Prueba de simetría: sin revocaciones, el nivel agregado con dos medidas vigentes no depende de qué gobierno aprobó cada una primero.

**Financiación** de cada decisión: deuda (F0), consumo público (F1) o IRPF (F2). El protocolo la define para paquetes; el diseño fija para el laboratorio qué compensa a qué, por año, con qué signo, cómo se convierten los denominadores y qué ocurre si la decisión usa el mismo instrumento que la compensa, con un caso resuelto. No hay recortes.

**Inviabilidad.** Se distinguen `fuera_de_rango` y `no_convergente`, y se reutiliza `motor/sensitivity.py` (`viability`, `classify_error`) para los errores del motor. Si una economía es inviable, lo es la comparación, con motivo, instrumento y año. Se prueba la convergencia en casos extremos.

**Importes fijos.** La iteración del denominador propio (protocolo §4.2.4) está especificada y sin implementar. El diseño decide si entra en esta fase o en la 7, que es donde se necesita.

**Entorno por defecto.** Lo fija el diseño. La referencia neutral es el rango de `cohortes_moderada_v2`, `cohortes_salarios_v2` y `cohortes_contenida_v2`; `cohortes_moderada_demanda_coherente_v2` es sensibilidad.

**Entrada única.** Una función `ejecutar_escenario` y una orden de línea de comandos. La interfaz llama a esa función; el motor no conoce la interfaz. Resultados en caché por huella y tiempo por ejecución medido.

**Pruebas nuevas:** herencia, financiación (con el caso resuelto), inviabilidad y convergencia, huella (el nombre no la cambia), guardado y relectura de una rama, e intercambio de A y B con `results.csv` idénticos.

**Entregable:** desde la línea de comandos, «IRPF +1 pp de recaudación ex ante desde 2028 en A, con deuda» comparado con el neutral.

### Fase 2 — Interfaz local

Pila fijada en D9. Pruebas del servidor incluidas.

- **Comparación:** A frente a B, selector de gobierno por legislatura, gráficos temporales (PIB, PIB por habitante, empleo y paro, salarios, inflación, déficit, deuda, pensiones), selector de año y tabla de diferencias. El diseño fija, por gráfico, la clave de origen, la unidad, si la diferencia va en pp o en % y qué se muestra si el divisor es cero.
- **Gobiernos disponibles:** antes de la Fase 7 no hay paquetes; el diseño de la Fase 1 define qué se puede elegir. Las plantillas de programa no aparecen hasta el bloque 21.
- **Laboratorio:** elegir economía, palanca, valor, año de inicio, duración y financiación; crear la rama, ejecutar y comparar con su origen. Guardar, duplicar, nombrar y exportar.
- **Transparencia por indicador:** unidad, fuente, datos observados, parámetros, supuestos, limitaciones, procedencia y estado. «Hogares: no evaluable» es visible desde esta fase.
- **Rango opcional:** el mismo escenario con las tres variantes de pensiones y con los parámetros `v1` (referencia de desarrollo) y `v3` (experimental). `v2` solo se conserva para comparar: no tiene senda de crecimiento equilibrado.
- **Neutralidad visual:** paleta neutra y con contraste suficiente, y lista de comprobación en el diseño.

### Fase 3 — Gasto por partidas

- **Datos:** `core_v2` ya tiene COFOG de Eurostat (`gov_10a_exp`: total, defensa, sanidad, educación, protección social y vejez) desde 1995. Solo se descarga lo que falte, en una carpeta nueva, `data/processed/cofog_v1/`.
- **Partidas:** defensa, sanidad, educación, I+D, protección social no contributiva y otras. El diseño fija partida → COFOG → SEC 2010 → instrumento. El consumo público va a `g` y la formación bruta de capital a `ig`; las transferencias no van a ninguno. I+D está repartida entre funciones y no se cuenta dos veces. La protección social no contributiva son transferencias sin canal: se muestra como no evaluable.
- **`ig` dividido** (D7), con el mismo peso hipotético en ambas economías y un rango que incluya 0.
- **Tres zonas** (D6): validada; extrapolación marcada, que nombra la ecuación fuera de su dominio y queda fuera de paquetes y conclusiones; e inviable. Cada ecuación afectada declara su dominio. Nunca se recorta en silencio.
- **Doble contabilización:** el diseño declara cómo se evita con `motor/pensions.py`.
- **Efectos productivos propios de una partida:** solo con evidencia publicada, como sensibilidad y con el mismo parámetro para ambas economías. Sin evidencia, la partida se trata como el resto y la limitación se publica.
- **Contenido importado por partida:** solo si hay datos. Si no, la intensidad media, declarada.

### Fase 4 — Impuestos y cotizaciones

- **Calculadora estática de recaudación (E5),** según el apartado «Cálculo propio» del protocolo 1.2: solo `iva`, `irpf` e `is`; calculadora separada de la asignación de medidas; banda obtenida al retrocalcular reformas pasadas; método registrado, revisado de forma independiente, aprobado y etiquetado `metodo-e5` antes de aplicarlo. Su alcance en los programas es de 9 fichas del PSOE y 21 del PP como máximo. Sirve también para el laboratorio.
- **El diseño fija además:** tablas de la AEAT y del IVA, dato de Sociedades, proyección de las bases hasta 2046 y esquema de entrada.
- **Cotizaciones por economía** (D4): unidad, límites, retardos, ecuación e incidencia, como capa de cada economía sobre el exógeno común, sin contar dos veces lo que hacen `motor/contributions.py` y `motor/cohorts.py`. Se sella con la etiqueta `instrumento-cotizaciones` antes de asignarle ninguna medida.

### Fase 5 — Pensiones y jubilación por economía (diferida)

La revalorización (`motor/pensions.py`) y la edad efectiva de jubilación, que mueve la población activa (`motor/demography.py`), son comunes por diseño y necesitarían una capa por economía. Las tres variantes `v2` se mantienen como rango. Mientras tanto, esas medidas son `excluida_motor`.

### Fase 6 — Mercado laboral (diferida)

- **Salario mínimo:** no tiene ecuación, unidad, canal ni elasticidades con fuente. El rango debe incluir el efecto nulo.
- **Jornada:** las horas por ocupado son una serie común.
- **Empleo público:** a través de `g`, sin contarlo dos veces con las partidas.

Mientras tanto, estas medidas son `excluida_motor`.

### Fase 7 — Programas como paquetes

Se rige por el protocolo vigente y por su orden de ejecución.

- La extracción v1 no se rehace: se coteja con los PDF según el protocolo (§3 y §9), se examinan las páginas sin texto y se mantiene `perfil_v2`, ampliado a E5.
- Los costes se buscan con el mismo procedimiento para ambos partidos, **ordenados por instrumento y área,** no por el peso que se les supone, y se registran las búsquedas sin resultado. E5 se asigna en dos pasadas independientes.
- El informe de cobertura y la matriz de canales se hacen antes de ver resultados.
- Antes de congelar la batería se fija su tamaño y un tope de tiempo, con la medición de la Fase 1. El tope no puede recortar los cruces que exige el protocolo.
- La fase **congela y no ejecuta:** paquetes y batería quedan con huella, commit y las etiquetas `paquetes-congelados` y `bateria-congelada`.

### Fase 8 — Auditoría, ejecución y cierre de la v1

1. **Auditoría completa** (§3.6) antes de ejecutar ningún paquete. Revisa ecuaciones y unidades, identidades contables, igualdad de condiciones iniciales y shocks, doble contabilización, financiación, separación entre datos y supuestos, inmutabilidad de ramas, reproducibilidad y sesgos estructurales entre A y B.
2. Se resuelven los P0 y los P1 que afecten a la comparación.
3. **Después** se ejecuta la batería, se aplican las etiquetas de conclusión (protocolo §8) y las plantillas «Programa PP» y «Programa PSOE» aparecen en el laboratorio con su divulgación.

Una corrección hecha después de ver resultados sigue la regla del protocolo: versión nueva, motivo, qué se había visto y resultados con la regla anterior y la nueva.

**Clasificación de hallazgos:** P0 impide usar el resultado; P1 es una distorsión importante; P2 es una mejora posterior.

### Fase 9 — v2, cada bloque con su propio encargo

- **Economía de los hogares:** microsimulación sobre la Encuesta de Condiciones de Vida del INE: renta disponible, riesgo de pobreza y dificultad para llegar a fin de mes.
- **Vivienda:** oferta, precios, alquiler e intervención del mercado.
- **Autónomos:** régimen de IVA y cotizaciones. Antes de la v2, solo la parte de IVA o IRPF con E5.
- **Incentivos a la contratación de colectivos** (personas inmigrantes, personas con discapacidad): requieren el mercado laboral por grupos.
- **Coaliciones:** previstas PSOE + Frente Amplio y PP + Vox. Antes de usarlas, el protocolo exige una versión nueva con el criterio de selección y emparejamiento por escrito, una regla de combinación idéntica y la comprobación del corte.
- **Web pública:** requiere autorización expresa.

---

## 5. Indicadores

| Bloque | Indicadores | Dónde salen hoy |
|---|---|---|
| Economía | PIB real y nominal, crecimiento, consumo, inversión, productividad | `results.csv` |
| Economía | PIB por habitante | `results.csv` (vacío si el entorno no trae población) y `laboral.csv` |
| Trabajo | Empleo, paro, población activa, salario nominal | `results.csv` |
| Trabajo | Salario real por asalariado | `results.csv` |
| Trabajo | Horas por ocupado y totales | `laboral.csv`, solo con bloque laboral |
| Precios | IPC, inflación, deflactor del PIB | `results.csv` |
| Exterior | Exportaciones, importaciones, competitividad | `results.csv` |
| Sector público | Ingresos, gastos, saldo primario, déficit, intereses, deuda | `results.csv`. Déficit y deuda son lecturas contables: no hay reacción fiscal ni envejecimiento en sanidad y cuidados |
| Sector público | Gasto en pensiones | `pensiones.csv`, solo con bloque de pensiones |
| Hogares | Renta disponible por hogar, pobreza, llegar a fin de mes | No evaluable hasta la v2 |

La Fase 1 expone los que ya existen; no los vuelve a calcular. La fórmula de referencia de cada uno, incluido si el salario real se lee por asalariado o por hora, se fija en su diseño. Lo que falta se muestra como no disponible, nunca como 0. No se inventan indicadores.

---

## 6. Avisos abiertos

- **Frente Amplio:** el servidor fecha el PDF el 01-12-2026, después de las elecciones y del corte del 28-11-2026, y el texto no menciona el 29N. Antes de usarlo hay que localizar la versión anterior al corte.
- **Vox:** el PDF procede del dominio oficial, pero no se ha podido comprobar la página que lo enlaza. Tiene poco texto extraíble.
- **PSOE:** hay dos páginas sin texto extraíble.
- **`ExtraccionReal`:** los artefactos de maquetación fijados en `comparacion/segmentos.py` no coinciden con la salida del `pdftotext` instalado. Se corrige en el bloque 2.
- **Desigualdades conocidas del motor:** `ig` tiene efecto de oferta y `g` no; el IRPF afecta a la oferta de trabajo; Sociedades y el IVA absorbido por márgenes afectan a la inversión. Se publican junto a cualquier resultado.
- **Protocolo y motor futuro:** la 1.2 fija el motor 0.8.3 y trata `ig` como un solo instrumento, pero las fases 3 y 4 cambian ambas cosas. Se recoge en una versión posterior del protocolo, vigente antes de congelar los paquetes.

---

## 7. Criterios de finalización de la v1

- Desde la interfaz local se eligen el gobierno de cada economía por legislatura y las decisiones del laboratorio, y se ve su efecto 2027–2046 frente al escenario de origen.
- Cada decisión tiene visibles unidad, financiación, supuestos y limitaciones.
- Las ramas son inmutables y la misma huella da el mismo resultado.
- Los paquetes del PP y del PSOE están integrados, con sus exclusiones explícitas y sus etiquetas. Puede salir «no concluyente».
- Pasan la suite y la comprobación de integridad, y la auditoría no deja P0 pendientes ni P1 que afecten a la comparación.
- Hay una guía breve para ejecutar y modificar simulaciones.

Las fases 5 y 6 no son condición de la v1.

**El objetivo es un laboratorio económico funcional, transparente y experimental, no demostrar que un partido o un bloque es mejor que otro.**

---

## 8. No objetivos de la v1

- Predecir la economía española o presentar salidas como proyecciones válidas.
- Declarar un ganador o construir un índice único.
- Vivienda, distribución, pobreza, colectivos y autónomos.
- Pensiones, jubilación y mercado laboral distintos por economía.
- Calcular costes de gasto con método propio.
- Otros partidos o coaliciones.
- Shocks estocásticos, catálogo de eventos o Monte Carlo.
- Reacción fiscal o recalibración del bloque exterior.
- Despliegue o web pública.

---

## 9. Arquitectura

| Componente | Qué hace | Estado |
|---|---|---|
| `data/raw/` y `data/processed/` | Originales y derivados con huella; `core_v2` sellado | Existe; crece en las fases 3 y 4 |
| `motor/` y `nucleo_contable/` | Ecuaciones e identidades. Solo recibe instrumentos y exógenos | Existe; cambia solo por §3.4 |
| `politicas/` | Registro del protocolo, programas, fichas y catálogo | Existe |
| `comparacion/escenarios.py` | Entorno compartido y economías gemelas | Existe |
| Capa de laboratorio (`comparacion/`) | Ramas, herencia, financiación, inviabilidad, `ejecutar_escenario`, caché | Fase 1 |
| Calculadora E5 | Cambio de parámetros fiscales → recaudación ex ante. No lee fichas ni partidos | Fase 4 |
| Interfaz local | Pide ejecuciones y pinta resultados; no calcula | Fase 2 |

```text
decisión del usuario o paquete congelado
        → rama (comparacion/)
        → instrumentos por economía + entorno común
        → motor
        → resultados por economía y diferencias
        → línea de comandos o interfaz local
```

El motor recibe las etiquetas `A` y `B`; la correspondencia con los partidos queda fuera.

---

## 10. Alternativas descartadas

| Decisión | Alternativa | Por qué no |
|---|---|---|
| Laboratorio antes que programas | Empezar por la comparación PP–PSOE | Hoy ninguna medida está representada y no hay costes centrales |
| E5 para impuestos | No calcular costes, o calcular también el gasto | Sin E5 los paquetes centrales quedan vacíos. El gasto exigiría otro método (D5) |
| PP y PSOE en la v1 | Más partidos o coaliciones | Elegirlos y combinarlos exige una regla escrita que no existe |
| Gobierno por legislatura | Un solo gobierno para todo el horizonte | Impediría simular cambios de gobierno |
| Local primero | Web pública desde el principio | Exige autorización e infraestructura |
| `http.server` y SVG propio | Un *framework* web y una biblioteca de gráficos | Añaden dependencias a un repositorio que solo usa la biblioteca estándar (D9) |
| Límites en tres zonas | Límites duros, o ninguno | Con límites duros no se puede explorar la extrapolación; sin ellos, las ecuaciones pierden sentido |
| Capa fuera de `motor/` | Ampliar el motor para las ramas | Cambiaría todas las huellas sin cambiar ninguna ecuación |
| Fases 5 y 6 diferidas | Completarlas antes de los paquetes | Los criterios de la v1 no las exigen (D8) |

Las alternativas de las reglas de comparación están en el borrador 1.2.

---

## 11. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| E5 cuantifica más fichas de un partido que de otro | Incidencia publicada antes de definir el método; etiqueta «no concluyente por cobertura» |
| El método o los instrumentos se ajustan conociendo las medidas | Sellado previo, calculadora separada, revisión independiente, commits y etiquetas |
| Una diferencia casi nula se lee como equivalencia | La plantilla hereda la divulgación; «efecto no evaluado» |
| La herencia da más años de efecto a lo que se decide antes | Supuesto declarado; la secuencia y la asignación a A y B se pueden invertir |
| La iteración o el escenario no convergen | `no_convergente`, tope de iteraciones y pruebas en los extremos |
| Extrapolación fuera de los límites | Tres zonas; la extrapolación no entra en paquetes ni conclusiones |
| Doble contabilización en gasto, pensiones o cotizaciones | Mapeo escrito en cada diseño y pruebas |
| Un cambio de motor altera resultados anteriores | Protocolo de §3.4 con regresión byte a byte |
| La extracción depende de la versión de `pdftotext` | Texto extraído archivado con huella (bloque 2) |
| Un resultado experimental se usa como argumento electoral | Estado `experimental_no_validado`, rangos, sin ganador y sin despliegue |
| La auditoría con Codex expone información | Confirmación en cada ejecución y revisión previa del contexto |

---

## 12. Glosario

| Término | Significado |
|---|---|
| **Huella** | SHA-256 que identifica un contenido: un fichero con finales de línea LF o, en `definicion_sha256`, todo lo que define una ejecución |
| **Sellar** | Registrar la huella de un texto, método o dato; desde ahí, cambiarlo exige versión nueva |
| **Original** | Fichero descargado de su fuente, en `data/raw/` |
| **`core_v2`** | Panel de datos de referencia, sellado en `nucleo_contable/core_v2_reference.json` |
| **Baseline** | `data/baseline_2026-11-27.json`, que no se modifica |
| **Entorno** | Estado inicial, parámetros, exógenos y shocks, comunes a A y B |
| **Rama** | Escenario guardado e inmutable, derivado o no de otro |
| **Ficha / `perfil_v2`** | Registro de una medida de un programa, y su esquema |
| **Cobertura** | Qué parte de las medidas está representada. No es un porcentaje de dinero |
| **Matriz de canales** | Por medida excluida e indicador, si podría afectarle |
| **`excluida_motor`** | Medida para la que no hay palanca por economía |
| **E0–E5** | Origen del coste: E1 organismo independiente; E2 memoria o presupuesto oficial; E3 organismo oficial sobre una medida comparable; E4 cifra del propio partido; E5 cálculo propio (propuesto en la 1.2); E0 sin coste |
| **Paquete central / de sensibilidad** | Con las cifras admitidas como principales / añadiendo las demás |
| **F0, F1, F2** | El saldo sin financiar va a deuda, se compensa con consumo público o con IRPF |
| **Modalidades A, B1, B0** | Régimen mantenido hasta 2046; cumplimiento programado en 2027–2030; sin ejecución |
| **Batería** | Conjunto de ejecuciones que exige el protocolo antes de concluir |
| **Etiquetas de conclusión** | No evaluable; no concluyente por cobertura o por sensibilidad; exploratorio; condicional; y «condicional (estimación propia)», propuesta en la 1.2 |
| **Ex ante** | Efecto directo, antes de la respuesta de la economía |
| **Cuña de IVA** | Efecto en precios de un cambio de IVA. El «PIB sin cuña» es el PIB nominal sin ese efecto |
| **pp** | Puntos porcentuales |
| **COFOG** | Clasificación del gasto público por funciones |
| **SEC 2010** | Sistema europeo de cuentas: distingue consumo, inversión y transferencias |
| **AEAT / IGAE** | Agencia Tributaria / Intervención General de la Administración del Estado |
| **P0, P1, P2** | Gravedad de un hallazgo de auditoría |
| **EGM** | Plugin de revisores usado para revisar este plan y el protocolo |
| **Codex** | Revisor externo de OpenAI, usado como plugin |
| **El corte / 29N** | Fecha límite documental, 28-11-2026 / elecciones generales del 29-11-2026 |
