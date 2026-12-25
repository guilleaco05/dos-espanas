# Revisión EGM consolidada: plan maestro 2.0 y protocolo 1.2

**Fecha:** 05-12-2026.
**Revisado:** `PLAN_MAESTRO.md`, `docs/PROTOCOLO_COMPARACION_POLITICA_1.2_BORRADOR.md` y, para medir el desfase, `README.md` y `docs/`.
**Informes de origen** (en esta carpeta):
- `zoom_out_report.md` (etapa 5, ZO e IC);
- `comprehension_report.md` (etapa 6, CO);
- `critic_report.md` (etapa 7, DI, ES y ST);
- `implementation_readiness_report.md` (etapa 9, CD e IR);
- `2026-12-05_DRIFT_REPORT.md` (desfases, DR).

La etapa 8 (visión de conjunto intermedia) no se ejecutó por separado: este informe la sustituye.

Abreviaturas de los revisores:

| Sigla | Revisor |
|---|---|
| ZO | zoom-out |
| IC | inventive-catalyst |
| CO | comprensión |
| DI | diseño |
| ES | estructura |
| ST | estilo |
| CD | codebase-details |
| IR | implementation-readiness |
| DR | desfases |

**Veredicto conjunto:** el 1.2 no se puede sellar tal como está y el plan no se puede ejecutar desde la Fase 1.
- Ningún revisor discute el enfoque: laboratorio primero, ramas inmutables, sin índice de ganador y con rangos.
- Los fallos se concentran en cuatro puntos:
  - la neutralidad del laboratorio frente a los paquetes de programa;
  - el sesgo conocido de E5;
  - afirmaciones sobre el código actual que son falsas;
  - la ausencia de diseño concreto (ficheros, esquemas, fórmulas).

## 1. Bloqueantes para sellar el 1.2

| # | Hallazgo | Corrección | Origen |
|---|---|---|---|
| S1 | El laboratorio reproduce la comparación PSOE–PP sin cobertura, «efecto no evaluado», batería ni rango. Con 0 fichas representadas, la diferencia sería casi 0 y se leería como equivalencia. | La plantilla de programa hereda la divulgación del protocolo. Si no puede mostrarla, no se puede seleccionar. Etiqueta «escenario de usuario con plantilla (cobertura X %)». Orden A/B neutral. Una rama derivada de un paquete pasa a escenario de usuario por construcción (campo de procedencia). | DI B1, ZO 7, IC 4, CO 5 |
| S2 | E5 cubre sobre todo medidas fiscales (PP 21, PSOE 9) y el gasto queda en E4 (PSOE 58, PP 22). La mitigación cubre la manipulación del método, no ese efecto de selección. | Tabla de incidencia previa por partido (solo recuentos), declarar la asimetría y si E5 cubre el gasto, y exigir revisión independiente del método antes de sellarlo. Alcance: unas 30 fichas. Separar la calculadora de bases de la asignación de medidas. Banda bajo/alto obtenida del error al retrocalcular reformas pasadas. Fichero de registro del método. | DI B2, IC 1 y 3, ZO 4, IR F1 |
| S3 | El cambio 2 (cotizaciones y pensiones por economía) se decide después de conocer las medidas, y choca con `Environment`: los exógenos son comunes por diseño. | La misma cautela que E5: sellar el instrumento antes de asignarle medidas. Decidir el mecanismo (una capa por economía sobre el exógeno común) o aplazar el cambio 2. | ZO 7, CD M3, IR G1 |
| S4 | La decisión de áreas (12 o 17) está abierta y condiciona el texto sellado. | Decidirla con un criterio escrito antes de mirar recuentos por partido, o declarar que las 299 medidas quedan fuera de áreas. | IR B2, ZO 8, ST 7, IC 9 |
| S5 | El estado del 1.2 se contradice entre el plan, el borrador, la Fase 0.1 y `AGENTS.md`. | Tres estados: borrador, aprobado sin sellar y vigente. La Fase 0.1 pasa a «Sellar». Un solo campo de estado en el registro. | ST B1, ES 2, CO 4, ZO 8 |
| S6 | El borrador no se puede integrar de forma trazable. | Línea `**Versión:** protocolo-1.2`, tabla Apartado / Texto 1.1 / Texto 1.2 / Efecto, lista cerrada de apartados afectados (introducción, §3, §4.1, §4.2.14, §5, §7, §8, §9), y un diff que solo toque esos apartados. Alternativas y riesgos de cada cambio. | ES 3 y 4, IR B1 |
| S7 | Sellar como dice la Fase 0.1 rompe `Protocolo.test_la_version_vigente_coincide_con_su_huella_registrada` y deja enlaces apuntando al texto equivocado. | Lista exacta de cambios: registro (1.1 → `docs/historico/PROTOCOLO_COMPARACION_POLITICA_1.1.md`, mismos bytes, `sustituida`; nueva entrada 1.2), test (pasa a 1.2, motivo documentado) y 4 enlaces. | CD B3, IR B3–B4, DI 8 |
| S8 | El prerregistro (registrar antes de aplicar) solo lo atestigua un JSON local editable. | Commit local sin push y etiqueta anotada en cada hito (método E5, congelación de paquetes, batería), con parada y aprobación del responsable. Un test comprueba el orden de los commits. **Decisión del responsable.** | IC 1, DI 6 |

## 2. Bloqueantes del plan antes de la Fase 1

| # | Hallazgo | Corrección | Origen |
|---|---|---|---|
| P1 | «Semilla» no existe: el motor es determinista y escribe `"seed": None`. | «La reproducibilidad la garantiza la huella `definicion_sha256`». Quitar la semilla de §0 y del principio 6 (y de la regla 6 de `AGENTS.md`). | CD B2, IR C8, DI 5, ZO |
| P2 | PIB por habitante, salario real y horas ya salen del motor (`engine.py:572` y `602`, `labour_table`). | Exponerlos y fijar por escrito la fórmula de referencia: salario por hora o por ocupado. | CD B1, IR C5, ZO 2, DI 7, CO 15 |
| P3 | La Fase 1 vuelve a construir `comparacion/escenarios.py` y sus pruebas. | Capa nueva sobre ese módulo, fuera de `motor/` (si no, cambian todas las huellas). | CD M1–M2, ZO 1, IR C2 |
| P4 | No hay procedimiento para cambiar el motor: cualquier cambio rompe la referencia, el catálogo y los tests que fijan huellas. | Protocolo de cambio en §3: versión, archivo del código, `referencia_v2`, catálogo, registro, y regresión byte a byte con los instrumentos nuevos a 0. | IR A1, CD M2 |
| P5 | El modelo de datos no está definido: rama, gobierno, entorno por defecto, huella (sin nombre ni padre), herencia, persistencia. | Esquema JSON con ejemplo. Herencia: un agregador por medidas, límites sobre la suma, al vencer se vuelve al acumulado, prueba de simetría al intercambiar el orden de los gobiernos. | IR C1 y C6, DI 3, CD M6, CO 5 |
| P6 | La financiación F0/F1/F2 está definida solo para paquetes, no para el laboratorio. | Regla exacta (qué compensa a qué, por año, signo, conversión de denominadores, caso circular) con un caso resuelto. | CD M4, IR C3 |
| P7 | «Inviable» no está definido para dos economías. | `fuera_de_rango` y `no_convergente`, reutilizando `motor/sensitivity.viability`. Si una economía es inviable, también lo es la comparación (motivo, instrumento, año). Prueba de convergencia en casos extremos. | DI 4–5, CD M4 |
| P8 | Ninguna fase tiene documento de diseño ni lista de ficheros. | `docs/DISENO_FASE_N.md` por fase (firmas, esquemas, ecuaciones, límites, pruebas, ficheros) y una puerta: Sonnet no empieza sin él. | IR A2–A3, CD M7 |
| P9 | La pila de la Fase 2 se deja «para el principio de la fase». | Fijarla ahora. | IR D1, CO 7 |
| P10 | La Fase 7 ejecuta la batería y aplica etiquetas antes de la auditoría de la Fase 8. | Congelar en la 7; ejecutar y etiquetar después de la 8. | IR J1, CO 11 |
| P11 | Faltan alternativas, riesgos, no objetivos y arquitectura. | Secciones `##` propias. | ES B1–B2, DI 1 |
| P12 | La suite nunca está en verde (`ExtraccionReal`, poppler). | Fase 0: archivar el texto extraído con huella como entrada del test, y reextraer solo si la versión de poppler coincide. Línea base declarada y comando exacto con Python 3.14. | ZO 6, IC 7, IR A4 e I1, CD N7 |
| P13 | La Fase 7 usa términos que el plan no define. | Glosario: huella, sellar, E0–E5, F0–F2, batería, etiquetas, cobertura, cuña de IVA, COFOG, SEC, P0/P1, EGM, Codex y el corte. | CO B1–3, ST 1 |

## 3. Importantes

**Datos y fases**
- **Fase 3:**
  - Ampliar la COFOG que ya existe en `core_v2` (`gov_10a_exp`) hacia `data/processed/cofog_v1/`, sin tocar `core_v2`.
  - Hace falta un mapeo de cada partida a códigos COFOG y SEC. I+D está repartida entre funciones.
  - La protección social no contributiva no tiene canal: quitarla o marcarla como no evaluable.
  - Declarar cómo se evita la doble contabilización con `pensions.py`.
  - (ZO 3, CD M8, IR E1–E4, CO 9)
- **Límites:** límites duros o tres zonas (validada, extrapolación marcada, inviable). Hay que dar la cifra de defensa o marcarla como hipótesis. (IC 5, DI menor, ST 2, CO 13)
- **`ig` único:** el armamento tendría efecto de oferta. Opción: dividirlo en un canal con efecto de oferta y otro sin él, con un peso hipotético cuyo rango incluya 0. (IC 6)
- **Fases 5 y 6:**
  - Se pueden aplazar, porque §7 no las exige; sus medidas quedarían como `excluida_motor`.
  - El orden de las Fases 3 a 6 debería salir de `cobertura.md`.
  - La edad de jubilación y la jornada son series comunes.
  - El salario mínimo no tiene ecuación ni elasticidades con fuente.
  - (ZO 5, IR G1 y H1–H4)
- **Batería:** medir el tiempo por ejecución, poner un tope y guardar en caché por huella. (DI 5, IC 8)

**Gobierno del trabajo**
- **Auditorías parciales con Codex** después de la Fase 1 y después de fijar E5, con prueba de regresión para cada P0 y P1. Autorizar Codex de forma explícita y definir el procedimiento (contexto, secretos, informes). (IC 2, ZO, IR J2)
- **`AGENTS.md`** dice «No están aprobados: … la interfaz» y «cada fase nueva requiere autorización». Eso contradice la regla de continuidad del plan. (IR B5)
- **Orden de búsqueda de costes:** «primero las de mayor peso fiscal» es circular y sesgado. Ordenar por instrumento y área. (IR I3)
- **Emparejamientos de la v2:** justificar los criterios de emparejamiento y de selección de partidos. (DI menor)
- **`docs/REGISTRO_EJECUCION.md`:** crearlo en la Fase 0 y sacar del plan lo que es registro. (ZO, ES, IR A5, CD N6)

**Desfase de documentación** (DR): conviene limpiarlo en la Fase 0.
- `P0_2_MVP_MODEL_SPEC` describe otra arquitectura (brecha de producción, modo `prospectivo`).
- `P0_2_DECISIONS…`, `P0_2_1_GEMINI…` y `P0_2_CORE_DATA_INVENTORY` tienen el estado obsoleto.
- `FASE_0_9` y `README.md` hablan de 12 áreas sin medidas.
- `FASE_1_1` dice 499/499.
- `METODOLOGIA_BASELINE` describe capas que no existen.

## 4. Menores

- Estilo:
  - «por país» en vez de «por economía»;
  - la regla de subagentes está duplicada;
  - jerarquía de títulos (§0–§7 en `##`, fases en `###`);
  - el vocabulario de esfuerzo mezcla idiomas;
  - «7 fichas E4 (8 cifras)»;
  - «innegociables»;
  - cuantificadores vagos;
  - el motivo de 2030.
- Las rutas `cohortes_*_v2.json` casan con 4 ficheros. Nombrar las 3 variantes.
- `perfil_v2` ya existe: «mantener», no «crear».
- Nombrar el comando que comprueba las huellas de los programas. Vox y Frente Amplio quedan fuera hasta la v2.
- Los 13 ficheros borrados de `.opencode/skills/` son herramientas, no históricos.
- Los principios están duplicados en `AGENTS.md`.
- Hay que explicar el corte del 28-11-2026 y la fecha del PDF de Frente Amplio.

## 5. Decisiones del responsable

| # | Decisión | Recomendación |
|---|---|---|
| D1 | Commits locales con etiqueta en los hitos de prerregistro (S8) | Sí, sin push: es una excepción acotada a la regla de «súbelo». |
| D2 | Áreas (S4) | 17, porque recoge los 299 puntos fuera de áreas. Fijarlo por escrito con un criterio temático, sin mirar recuentos. |
| D3 | Protocolo 1.1 (S7) | Moverlo sin editar a `docs/historico/…_1.1.md` y actualizar el registro, el test y los enlaces. |
| D4 | Cambio 2 del 1.2 (S3) | Mantenerlo, pero con el instrumento sellado antes de asignarle medidas y el mecanismo de capa por economía. Alternativa: aplazarlo a un 1.3. |
| D5 | E5 y el gasto (S2) | Declarar que E5 no cubre el gasto en la v1; la asimetría la absorbe «no concluyente por cobertura». |
| D6 | Límites | Tres zonas (validada / extrapolación marcada / inviable). |
| D7 | Dividir `ig` | Sí, con un peso hipotético cuyo rango incluya 0. |
| D8 | Fases 5 y 6 | Diferibles, fuera de la ruta crítica de la v1. |
| D9 | Pila de la Fase 2 | `http.server` de la biblioteca estándar en `127.0.0.1`, con página estática y gráficos en SVG propio, sin dependencias. |

## 6. Matriz de trazabilidad

| Documento | Afectado por |
|---|---|
| `docs/PROTOCOLO_COMPARACION_POLITICA_1.2_BORRADOR.md` | S1–S8, D1–D5 |
| `PLAN_MAESTRO.md` §0–§3 | S5, P1, P4, P8, P11, P13, D1, D9 |
| `PLAN_MAESTRO.md` Fase 0 | S7, P12, registro, desfase de documentación |
| `PLAN_MAESTRO.md` Fase 1 | P2, P3, P5–P7 |
| `PLAN_MAESTRO.md` Fases 2–6 | P9, Fase 3, límites, `ig`, D6–D9 |
| `PLAN_MAESTRO.md` Fases 7–8 | P10, Codex, orden de costes |
| `AGENTS.md` | S5, P1, `AGENTS.md` (§3) |
| `politicas/protocolo_registro.json`, `tests/test_extraccion_programas.py` | S7, S8 |
