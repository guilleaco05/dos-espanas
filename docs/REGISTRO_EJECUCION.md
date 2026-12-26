# Registro de ejecución del Plan maestro 2.0

Este fichero es la fuente de verdad del avance. Una sesión nueva no conoce las conversaciones anteriores: todo lo que necesita está aquí, en `AGENTS.md`, en `PLAN_MAESTRO.md` y en `docs/revisiones/egm_2026-12-05/consolidated_review_report.md`.

## Cómo se arranca una sesión

Cuando el responsable diga «empieza» (o «empieza el bloque N»):

1. Leer `AGENTS.md`, este registro y `PLAN_MAESTRO.md`.
2. Tomar el primer bloque `pendiente` según «Orden de ejecución por tandas», no según su número, o el bloque N si se nombra. Comprobar que los bloques anteriores en ese orden están `hecho`, que no hay una parada sin aprobar y que el modelo y el esfuerzo seleccionados son los de la tanda.
3. Ejecutar los bloques de la tanda **de uno en uno**, cerrando cada uno antes de empezar el siguiente. Si aparece una decisión que el bloque no especifica, detenerse y preguntar: no se inventa.
4. Cerrar el bloque como dice `PLAN_MAESTRO.md` §3:
   - pasan sus pruebas y la suite, con la línea base declarada abajo;
   - se comprueban las huellas;
   - se anota el resultado en la sección «Historial»;
   - el bloque pasa a `hecho`.
5. Si el bloque tiene **Parada**, detenerse hasta que el responsable lo apruebe. Si no, seguir con el siguiente de la tanda. Al acabar la tanda, detenerse y decir qué esfuerzo pide la siguiente.

Reglas que valen para todos los bloques:
- Modelo: Sonnet, con el esfuerzo que indica la tabla, salvo que el responsable diga otra cosa.
- Sin commits ni push, salvo los commits locales con etiqueta que marca el bloque (decisión D1). Se sube todo cuando el responsable dice «súbelo».
- Codex solo con confirmación expresa en el momento, y después de comprobar que no hay secretos ni datos personales en el contexto.
- Suite: `/opt/homebrew/bin/python3.14 -m unittest discover -s tests`. Línea base a 24-12-2026: 500 pruebas, todas correctas y una omitida (`ExtraccionReal` con poppler 26.09.0).

## Decisiones del responsable (05-12-2026)

Están aprobadas todas las recomendaciones del informe consolidado (§5):

| Ref. | Decisión |
|---|---|
| D1 | Commit local sin push y etiqueta anotada en cada hito de prerregistro: sellado del 1.2, método E5, instrumento de cotizaciones, congelación de paquetes y batería. Un test comprueba que el commit de registro precede al de aplicación. |
| D2 | 17 áreas temáticas, las de las fichas `perfil_v2`. El criterio temático se escribe en el 1.2 sin usar recuentos por partido. |
| D3 | El 1.1 se mueve sin editar a `docs/historico/PROTOCOLO_COMPARACION_POLITICA_1.1.md`. Se actualizan el registro (misma huella, `sustituida`), el test y los enlaces. |
| D4 | Se mantiene el cambio 2 del 1.2 (cotizaciones y pensiones por economía). El instrumento se sella antes de asignarle medidas, mediante una capa por economía sobre el exógeno común. |
| D5 | E5 no cubre el gasto en la v1. Se declara la asimetría y la absorbe la etiqueta «no concluyente por cobertura». |
| D6 | Límites en tres zonas: validada, extrapolación marcada e inviable. |
| D7 | `ig` se divide en un canal con efecto de oferta y otro sin efecto modelado. El peso es un parámetro hipotético cuyo rango incluye 0. |
| D8 | Las Fases 5 y 6 se difieren y quedan fuera de la ruta crítica de la v1. Sus medidas, `excluida_motor`. |
| D9 | Interfaz con el `http.server` de la biblioteca estándar en `127.0.0.1`, una página estática y gráficos en SVG propio, sin dependencias. |

Los hallazgos de la revisión EGM (S1–S8, P1–P13 y los importantes) están en `docs/revisiones/egm_2026-12-05/consolidated_review_report.md`. Los informes de detalle están en la misma carpeta.

## Bloques

La lista está aprobada por el responsable. Cambiarla exige su aprobación y anotarlo en el historial. Un bloque largo puede ocupar más de una sesión: se anota dónde se queda y el bloque sigue `en curso`.

### Orden de ejecución por tandas

Aprobado por el responsable el 24-12-2026 para cambiar menos veces de esfuerzo. Manda sobre el orden numérico; el contenido, el esfuerzo y las paradas de cada bloque no cambian.

| Tanda | Esfuerzo | Bloques, en este orden |
|---|---|---|
| 1 | alto | 5 |
| 2 | medio | 6, 7 |
| 3 | alto | 8, 11, 14 |
| 4 | medio | 9, 10, 12, 15 |
| 5 | alto | 13, 16 |
| 6 | medio | 17, 18 |
| 7 | alto | 19, 20, 21 |

El 17 no se adelanta: el protocolo 1.2 («Orden») exige registrar antes el método E5 y sellar los instrumentos por economía (14 a 16).

### Ejecución continua de los bloques 8 a 21

Aprobada por el responsable el 24-12-2026, que no puede estar pendiente. Manda sobre los puntos 3 y 5 del arranque, sobre las paradas de la tabla y sobre la confirmación de Codex en el momento, solo para los bloques 8 a 21:

- Se ejecutan seguidos en el orden de las tandas, sin parar al acabar cada una, con Sonnet y esfuerzo alto.
- **Codex** (bloques 8, 14 y 20): autorizado de antemano por el responsable. Antes de cada envío se comprueba que no hay `.env`, claves ni datos personales.
- **Bloques 11 y 14:** sin parada; se sigue la recomendación y se anota.
- **Bloque 10:** la prueba en el navegador la hace el agente; el responsable lo mira cuando pueda.
- **Bloques 16 y 19:** un agente Opus con esfuerzo alto revisa antes de sellar. Se corrige lo que encuentre y se sella. Solo se para si queda un problema grave que no se pueda resolver sin inclinar el resultado hacia un partido.
- **Bloque 21:** informe breve final con todo lo decidido sin consultar.
- Se mantienen: sin push, y detenerse si se agota la cuota, falta una descarga manual o surge una decisión que el plan no prevé.

### Fase 0: gobernanza y correcciones

| Bloque | Contenido | Esfuerzo | Estado |
|---|---|---|---|
| 0 | **Corregir el borrador 1.2** con S1–S8 y D1–D5:<br>• neutralidad de las plantillas y procedencia de las ramas;<br>• tabla de incidencia previa de E5 y su alcance, con la calculadora separada de la asignación, la banda por retrocálculo, el registro del método y una revisión independiente;<br>• cautela del cambio 2;<br>• 17 áreas con criterio escrito;<br>• estados borrador / aprobado sin sellar / vigente;<br>• línea de versión, tabla Apartado / 1.1 / 1.2 / Efecto, lista cerrada de apartados afectados, alternativas y riesgos de cada cambio.<br>No se sella. | alto | hecho |
| 1 | **Corregir `PLAN_MAESTRO.md`** con P1–P13, D6–D9 y los importantes del consolidado:<br>• sin semilla;<br>• los indicadores ya existen;<br>• Fase 1 sobre `comparacion/escenarios.py` y fuera de `motor/`;<br>• protocolo de cambio de motor;<br>• documento de diseño por fase y tabla de ficheros;<br>• Fase 7 congela y Fase 8 audita antes de ejecutar;<br>• alternativas, riesgos, no objetivos, arquitectura y glosario;<br>• jerarquía de títulos;<br>• Sonnet en el reparto de modelos.<br>§4 remite a esta lista de bloques en lugar de duplicarla. | alto | hecho |
| 2 | **Preparar el sellado y `AGENTS.md`:**<br>• JSON de la entrada 1.2 y cambio del 1.1 (D3), test `Protocolo`, enlaces a `PROTOCOLO_COMPARACION_POLITICA`;<br>• `AGENTS.md`: sin semilla, estados, ejecución por bloques, fases y descargas que autoriza el plan, Codex;<br>• `ExtraccionReal`: archivar con huella el texto extraído como entrada del test, y reextraer solo si la versión de poppler coincide.<br>**Parada:** el responsable revisa el 1.2 y el plan corregidos y aprueba sellar. | medio | hecho |
| 3 | **Sellar el 1.2:** mover el 1.1, integrar el 1.2, registrar la huella con estado `vigente`, pasar la suite y hacer un commit local con la etiqueta `protocolo-1.2` (D1). | bajo | hecho |
| 4 | **Desfase de documentación y estilo:** los desfases de `2026-12-05_DRIFT_REPORT.md` (`P0_2_*`, `FASE_0_9`, `FASE_1_1`, `METODOLOGIA_BASELINE`, `README.md`) y los menores del consolidado. Cierra la Fase 0. | bajo | hecho |

### Fase 1: laboratorio

| Bloque | Contenido | Esfuerzo | Estado |
|---|---|---|---|
| 5 | **`docs/DISENO_FASE_1.md`:**<br>• esquema JSON de rama con un ejemplo completo;<br>• qué es un gobierno antes de los paquetes;<br>• entorno por defecto;<br>• huella sin nombre ni padre;<br>• herencia: agregador por medidas, límites sobre la suma, al vencer se vuelve al acumulado;<br>• financiación F0/F1/F2 con un caso resuelto;<br>• `fuera_de_rango` y `no_convergente`, reutilizando `motor/sensitivity.viability`;<br>• si la conversión iterativa entra en esta fase;<br>• fórmulas de los indicadores;<br>• ficheros y pruebas.<br>**Parada.** | alto (Opus si el responsable lo prefiere) | hecho |
| 6 | Implementar ramas, herencia y `ejecutar_escenario` en `comparacion/`, fuera de `motor/`, con sus tests. | medio | hecho |
| 7 | Financiación, inviabilidad, indicadores expuestos, orden de línea de comandos, caché por huella y tiempo por ejecución. Entregable: «IRPF +1 pp desde 2028 en A, con deuda» frente al neutral. | medio | hecho |
| 8 | Auditoría parcial con Codex de la Fase 1 y corrección de los P0 y P1, cada uno con una prueba de regresión. Cierra la Fase 1. **Parada:** Codex necesita confirmación. | alto | hecho |

### Fase 2: interfaz local

| Bloque | Contenido | Esfuerzo | Estado |
|---|---|---|---|
| 9 | Diseño de pantallas:<br>• una tabla por gráfico con la clave de `results.csv`, la unidad y si la diferencia va en pp o en %;<br>• metadatos de transparencia ligados a `docs/DICCIONARIO_INDICADORES.md`, con «hogares: no evaluable»;<br>• paleta neutra;<br>• formato de guardar y exportar.<br>Servidor (D9) y selector de gobierno. | medio | hecho |
| 10 | Gráficos, tabla de diferencias, laboratorio, guardar, duplicar y exportar, rango de variantes y lista de comprobación de neutralidad visual. **Parada:** el responsable lo prueba en el navegador. | medio | hecho |

### Fase 3: gasto por partidas

| Bloque | Contenido | Esfuerzo | Estado |
|---|---|---|---|
| 11 | **`docs/DISENO_FASE_3.md`:**<br>• partida → COFOG → SEC → instrumento;<br>• I+D;<br>• la protección social no contributiva se marca como no evaluable;<br>• `ig` dividido (D7);<br>• tres zonas (D6) y límites;<br>• doble contabilización con `pensions.py`;<br>• cambio de motor (versión, `referencia_v2`).<br>**Parada.** | alto | hecho |
| 12 | Ampliar COFOG con solo lo que falta, en `data/raw/` y `data/processed/cofog_v1/`, sin tocar `core_v2`. | medio | hecho |
| 13 | Implementar partidas, `ig` dividido y zonas de validez. Cambio de motor con regresión byte a byte (instrumentos nuevos a 0). Cierra la Fase 3. | alto | hecho |

### Fase 4: impuestos y cotizaciones

| Bloque | Contenido | Esfuerzo | Estado |
|---|---|---|---|
| 14 | **Método E5:**<br>• alcance por categoría de instrumento;<br>• tabla de incidencia previa;<br>• calculadora de bases separada de la asignación;<br>• banda por retrocálculo de reformas pasadas;<br>• registro con huella.<br>Revisión independiente con Codex (con confirmación) y commit local con la etiqueta `metodo-e5` (D1). **Parada.** | alto | hecho |
| 15 | Datos de la AEAT y del IVA, implementación de la calculadora y validación por retrocálculo. | medio | hecho |
| 16 | Instrumento de cotizaciones por economía (D4): diseño sellado con commit y etiqueta `instrumento-cotizaciones`, y después la implementación de la capa por economía y el cambio de motor. Cierra la Fase 4. **Parada** tras el sellado. | alto | hecho |

### Fase 7: programas como paquetes

Las Fases 5 y 6 quedan diferidas (D8).

| Bloque | Contenido | Esfuerzo | Estado |
|---|---|---|---|
| 17 | Segunda revisión de las fichas contra los PDF, de todas las fichas, y examen visual de las páginas sin texto. Puede ocupar varias sesiones. | medio | hecho |
| 18 | Búsqueda de costes E1 y E2, ordenada por instrumento y área, registrando también las búsquedas sin resultado. Asignación E5 en dos pasadas independientes. | medio | hecho |
| 19 | Informe de cobertura y matriz de canales. Traducción a instrumentos. Congelar los paquetes y la batería con su huella, con commits locales y las etiquetas `paquetes-congelados` y `bateria-congelada` (D1). No se ejecuta. **Parada.** | alto | hecho |

### Fase 8: auditoría y cierre de la v1

| Bloque | Contenido | Esfuerzo | Estado |
|---|---|---|---|
| 20 | Auditoría completa con Codex y corrección de los P0 y P1. **Parada:** Codex necesita confirmación. | alto | hecho |
| 21 | Ejecutar la batería y aplicar las etiquetas, incluida «Condicional (estimación propia)». Plantillas PSOE y PP en el laboratorio, con su divulgación (S1). Guía breve de uso. Comprobar los criterios de `PLAN_MAESTRO.md` §7. Cierra la v1. **Parada final.** | alto | hecho |

### Fuera de la v1 (cada uno con su propio encargo)

- Fase 5: pensiones y jubilación por economía.
- Fase 6: mercado laboral.
- Fase 9: v2.

## Historial

**05-12-2026 (antes de los bloques):**
- Plan maestro 2.0 y protocolo 1.2 aprobados en principio. El 1.1 sigue vigente.
- Revisión EGM completa en `docs/revisiones/egm_2026-12-05/`.
- Decisiones D1–D9 aprobadas.
- Comprobaciones: las huellas de los PDF del PP y del PSOE son correctas; el sello y la reconstrucción de `core_v2` son correctos; el baseline es igual a `HEAD`. Suite: 498 de 499 (falla `ExtraccionReal`). Se corrigió el estado desfasado de `README.md`.

**05-12-2026, bloque 0 (hecho):**
- Borrador 1.2 reescrito en estado `borrador`: 21 ediciones de sustitución literal sobre el 1.1, lista cerrada de apartados, tabla, alternativas y riesgos, y pasos del sellado. No se ha sellado ni se ha tocado el 1.1.
- Comprobado con un script temporal: cada fragmento sustituido es único en el 1.1 y solo cambian los apartados de la lista (del 4.2, solo el punto 14). El bloque 3 debe repetirlo.
- Suite: 498 de 499 (falla `ExtraccionReal`). `verificar_integridad.py`: correcto. Huellas de los PDF del PP y del PSOE y de los protocolos 1.0 y 1.1: correctas. Baseline igual a `HEAD`.

**Para revisar en la parada del bloque 2:**
- **D2:** las 17 áreas de `perfil_v2` desglosan los 12 temas del 1.1. No recogen los 197 + 102 puntos fuera de áreas, al contrario de lo que decía el informe EGM al recomendarlas. El borrador aplica D2 tal como consta y lo declara.
- **Incidencia de E5, recalculada de las fichas:** gasto con palanca, 65 (PSOE) y 32 (PP) contando `g` e `ig`; el informe daba 58 y 22, que son solo `g`.
- **Reglas concretadas al redactar, que S1–S8 no fijaban:** cobertura como recuento de fichas; composición del rango que hereda una plantilla; E5 limitada a `iva`, `irpf` e `is` (sin cotizaciones); sin E5 si las dos pasadas no se pueden resolver con el texto o si no hay reformas para medir el error; «Condicional (estimación propia)» definida con una ejecución sin E5 y nombrando todas las E5 del paquete central; orden de ejecución con la segunda revisión antes de los costes.

**05-12-2026, bloque 1 (hecho):**
- `PLAN_MAESTRO.md` reescrito con P1–P13, D6–D9 y los importantes del consolidado. Conserva la numeración §0–§7 y añade §8 a §12 (no objetivos, arquitectura, alternativas, riesgos y glosario). De paso quedan resueltos los menores de la revisión que eran del plan.
- Suite: 498 de 499 (falla `ExtraccionReal`). `verificar_integridad.py`: correcto, incluidas las huellas de los dos programas (el informe EGM decía que no las cubría). Enlaces del plan comprobados; las únicas rutas citadas que no existen son ficheros por crear.

**Para revisar en la parada del bloque 2** (se suma a lo del bloque 0):
- **El borrador 1.2 no recoge D7 ni el cambio de motor:** fija el motor 0.8.3 y trata `ig` como un solo instrumento. Decidir si entra en la 1.2 antes de sellar o en una versión posterior, vigente antes de congelar los paquetes.
- **Bloque 17:** habla de segunda revisión «en una muestra auditada por partido», pero el protocolo (§3 y §9) exige cotejar cada cita, página y cifra de todas las medidas. El plan sigue el protocolo. Confirmar y, si procede, corregir la redacción del bloque.
- **Batería:** la revisión pide un tope; el plan lo admite sin recortar los cruces que exige el protocolo.
- **Herencia:** cambia respecto del plan anterior. Antes, un gobierno sustituía las medidas heredadas al tocar el mismo instrumento; ahora las medidas se suman y solo desaparecen al vencer o al revocarse expresamente.
- **Reglas concretadas al redactar:** la extrapolación marcada queda fuera de paquetes y conclusiones; una corrección posterior a ver resultados sigue la regla de cambio del protocolo; las fases 1 a 4 exigen `DISENO_FASE_N.md` y la 7 se rige por el protocolo.

**24-12-2026, bloque 2 (en curso):**
- Hecho: `AGENTS.md` actualizado; JSON de la entrada 1.2 y prueba añadidos al apartado «Sellado» del borrador. Los enlaces ya estaban listados allí y se aplican en el bloque 3.
- Pendiente: `ExtraccionReal`. Con poppler 26.09.0 la segmentación no reconstruye las fichas (no localiza el punto 51 del PSOE) y 6 de 470 citas no se localizan: psoe-111, psoe-136, pp-033, pp-150, pp-160, pp-209. La versión usada al extraer no quedó anotada. Falta decisión del responsable.
- Intentado adaptar la extracción (PSOE con `-raw`, PP con `-layout`): las 470 citas aparecen en su página, pero las fichas no se reconstruyen idénticas (cambian apartados, páginas impresas y tramos de página). Código revertido.
- Suite: 498 de 499 (falla `ExtraccionReal`). `verificar_integridad.py`: sin cambios respecto de la línea base.

**24-12-2026, bloque 2 (hecho, con parada pendiente):**
- Aprobado por el responsable: `ExtraccionReal` se omite con poppler 26.09.0 y la prueba nueva `CitasReales` comprueba las 470 citas en su página. No se archiva el texto extraído.
- Suite: 500, correcta con 1 omitida. `verificar_integridad.py`: correcto.

**24-12-2026, bloque 3 (hecho):**
- Parada del bloque 2 aprobada por el responsable, con dos decisiones: la segunda revisión del bloque 17 coteja todas las fichas, y D7 y el cambio de motor van en una versión posterior del protocolo, vigente antes de congelar los paquetes.
- Protocolo 1.2 sellado: 21 ediciones, solo en los apartados de la lista cerrada (del 4.2, el punto 14). La 1.1 se movió sin editar. Commit local y etiqueta `protocolo-1.2`.

**24-12-2026, bloque 4 (hecho). Cierra la Fase 0:**
- Aviso de documento histórico o incompleto en 11 documentos, sin reescribirlos; corregidas la cifra de identidades, `README.md` y las referencias al 1.2 del plan.
- No tocados: campos sin documentar (`retirement`, `delay_pension_pct_per_year`) y los menores de estilo que no afectan al contenido.
- Suite: 500, correcta con 1 omitida. `verificar_integridad.py`: correcto.

**24-12-2026, orden por tandas (sin ejecutar ningún bloque):**
- Aprobado por el responsable: los bloques se agrupan por esfuerzo en siete tandas. Dependencias comprobadas con `PLAN_MAESTRO.md` §3 y §4 y con el orden del protocolo 1.2.
- Por resolver en el bloque 14: el protocolo pide que el registro de E5 lleve las huellas del código y de los datos y la banda por retrocálculo antes de asignar medidas, pero la calculadora y los datos llegan en el bloque 15. Hay que decidir cuándo se pone la etiqueta `metodo-e5`.

**24-12-2026, bloque 5 (hecho, con parada pendiente):**
- `docs/DISENO_FASE_1.md`. Comprobado con un prototipo fuera del repositorio: caso resuelto, valores de control del entregable y 504 ejecuciones en seis entornos, sin fallos de convergencia y con 5 simulaciones como máximo.
- La conversión iterativa entra solo para la financiación; los importes fijos en euros quedan para la Fase 7.
- Se añade el estado `fuera_de_dominio` a los dos que pedía el plan.
- Suite: 500, correcta con 1 omitida. `verificar_integridad.py`: correcto.

**Para revisar en la parada del bloque 5:** las cinco decisiones de `docs/DISENO_FASE_1.md` §12.

**24-12-2026, bloque 6 (hecho):**
- Parada del bloque 5 aprobada por el responsable, con las cinco decisiones de `docs/DISENO_FASE_1.md` §12.
- `comparacion/ramas.py`, `comparacion/laboratorio.py` (solo F0), `policy_from_path` en `comparacion/escenarios.py`, `ramas/ejemplo-irpf-2028.json` y sus pruebas. `motor/` sin cambios.
- Suite: 515, correcta con 1 omitida. `verificar_integridad.py`: correcto.

**24-12-2026, bloque 7 (hecho). Cierra la tanda 2:**
- Financiación F1/F2, cuatro estados de viabilidad, indicadores, caché por huella, exportación y línea de comandos `python -m comparacion.laboratorio`.
- Tiempo: unas 0,5 s el entregable y menos de 2 s una rama financiada.
- Corregido en el diseño el recuento de simulaciones (contaba una de más); las cifras no cambian.
- Suite: 525, correcta con 1 omitida. `verificar_integridad.py`: correcto.

**24-12-2026, ejecución continua:** aprobada del bloque 8 al 21 (ver «Ejecución continua de los bloques 8 a 21»). Empieza el bloque 8.

**24-12-2026, bloque 8 (hecho). Cierra la Fase 1:**
- Auditoría con Codex en `docs/revisiones/codex_2026-12-24/fase1.md`: dos P1 (caché modificable; `derivar` descartaba un gobierno repetido), corregidos con una prueba cada uno. Sin P0.
- Antes del envío: sin `.env` ni claves (los dos avisos de gitleaks son nombres de campos de la API del INE).
- Suite: 527, correcta con 1 omitida. `verificar_integridad.py`: correcto.

**24-12-2026, bloque 11 (hecho):**
- `docs/DISENO_FASE_3.md`. Sin parada (ejecución continua): las seis decisiones tomadas sin consultar están en su §9.
- Pendiente antes del bloque 19: versión del protocolo posterior a la 1.2 (motor, `ig` dividido, zonas y cotizaciones por economía).
- **24-12-2026, bloque 14 (método E5):** `docs/METODO_E5.md` y `docs/DISENO_FASE_4.md`. Codex encontró dos P0 (banda ambigua en las bajadas y tipos sin unidad) y cuatro P1; corregidos, sin segunda pasada. Se retiran las deducciones de Sociedades. Reglas fijadas en `politicas/metodo_e5_registro.json`, commit local y etiqueta `metodo-e5-reglas`. Decidido sin consultar: dos hitos (reglas en este bloque; `metodo-e5` con código, datos y bandas en el 15) y aprobación delegada, pendiente de revisión.
- **24-12-2026, bloque 9 (diseño de la interfaz):** `docs/DISENO_FASE_2.md`. Paleta sin colores (negro, grises y tipos de línea) para no coincidir con ningún partido; rango de 6 ejecuciones (3 variantes por `v1` y `v3`).
- **24-12-2026, bloque 10 (interfaz):** `interfaz/` y `tests/test_interfaz.py`; arranque con `/opt/homebrew/bin/python3.14 -m interfaz` (puerto 8765). Probada en un navegador automatizado (ejecutar, rango, fuera de rango, combinación prohibida, guardar, duplicar, exportar, ficha y ancho de móvil). Suite: 539 pruebas, integridad correcta. Sustituye la parada: el responsable la mirará cuando pueda.
- **24-12-2026, bloque 12 (datos COFOG):** `data/raw/cofog_v1/`, `data/processed/cofog_v1/` y `docs/DATOS_COFOG.md`. El total cuadra con `core_v2`. Los códigos de Eurostat son `D1` y `D632`; las dos primeras descargas, vacías, se borraron. Orden de las tandas: sigue el 15.
- **24-12-2026, bloque 15 (calculadora y retrocálculo):** `calculadora/` y `docs/DATOS_FISCALES.md`. Retiradas `irpf_escala_general`, `irpf_escala_ahorro` e `iva_tipo` por falta de tabla. Inventario de 177 modificaciones: ninguna reforma cumple las cuatro condiciones, así que de momento **no hay E5**. **Pendiente del responsable antes del bloque 18** (descarga manual, opcional): informe de la AIReF sobre el Plan Presupuestario 2023 y memoria del RDL 4/2024, en `data/raw/fiscal_v1/manual/`. El registro `metodo-e5` y su etiqueta pasan al bloque 18. No se amplía `perfiles.py` con E5.
- **24-12-2026, bloque 13 (motor 0.9.0, Fase 3 cerrada):** gasto por partidas (`comparacion/partidas.py`), `theta_ig`, tres zonas de validez, y los tres en laboratorio, línea de comandos e interfaz (comprobada en el navegador). Regresión: las 20 tablas de las cuatro referencias salen idénticas byte a byte a las de 0.8.3; `referencia_v2.json` y `resultados/codigo_motor_0.9.0.zip` nuevos, lo anterior sin tocar. Decidido sin consultar: el suelo de la guarda de `ig` es −2,99 (no −3, que daba inversión negativa); no se puede recortar de una partida más de lo que hoy se gasta en ella; en una partida financiada con consumo público solo se anula la parte de consumo. Ahora valores como IRPF +3,5 se ejecutan marcados como extrapolación en vez de rechazarse. Sigue pendiente antes del bloque 19 una versión nueva del protocolo que recoja este motor.
- **24-12-2026, bloque 16 (cotizaciones por economía, motor 0.10.0, Fase 4 cerrada):** diseño sellado (`docs/DISENO_COTIZACIONES.md`, commit `8f1ce36`, etiqueta `instrumento-cotizaciones`) tras la revisión de un agente Opus, que encontró 1 P0 y 8 P1, todos corregidos o declarados antes de sellar; sin segunda pasada del revisor. La prueba del sellado tenía un error y se corrigió en un commit posterior (`8e057f0`); el documento sellado no cambió. Implementados `cot_trab`, `cot_emp` y `rho_emp`; con ellas a cero los resultados son idénticos byte a byte a 0.9.0. Aprobación del sellado: delegada, pendiente de la revisión del responsable.
- **24-12-2026, bloque 17 (segunda revisión):** `docs/revisiones/fichas_2026-12-24.md`. Cotejo de los 749 puntos; sin errores de área ni de palanca; faltaban 6 fichas (PSOE 307, PP 169), ninguna cambia los paquetes. **No es independiente.** Decidido sin consultar: modo `--conservar-citas` del generador, porque el `pdftotext` actual no reconstruye la extracción completa. Las fichas `cot` se reclasifican en el bloque 19.
- **24-12-2026, bloque 18 (costes):** `docs/BUSQUEDA_DE_COSTES.md` y `politicas/costes_v1/`. **Ninguna cifra E1, E2 ni E5**; dos E3 de sensibilidad (firmes, IVA de alimentos) y una ya incluida en la base (deflactación del IRPF). Decidido sin consultar: se buscaron solo las 138 fichas con palanca o de cotizaciones; el plan de firmes del Ministerio no cuenta como E2; sin pasadas de asignación E5 porque no hay banda.
- **24-12-2026, bloque 19 (paquetes y batería):** `docs/PAQUETES_V1.md`, `politicas/paquetes_v1/`, `politicas/bateria_v1.json` y protocolo 1.3. Sin parada (ejecución continua). Revisión previa de un agente Opus: ningún P0 y 7 P1, corregidos antes de sellar, sin segunda pasada: lectura `base_sin_deflactar` (la omisión de deflactar el IRPF no decía su tamaño), criterio escrito de «medida comparable», dos calendarios más para los firmes, mecanismos que faltaban en la batería, orden de las etiquetas, reglas que solo estaban en la tabla de cambios, y redacción de las dos cifras y de la duración de `pp-180` (pasa a no determinada). El revisor simuló paquetes inventados con los mismos instrumentos; los reales no se han ejecutado. Commits locales y etiquetas `protocolo-1.3`, `paquetes-congelados` y `bateria-congelada`. Decidido sin consultar: las reglas de traducción y las correcciones de la revisión; pendiente de la revisión del responsable.
- **24-12-2026, bloques 20 y 21 (a medias):** la auditoría con Codex **no terminó**: cuota agotada hasta el 11-01-2027, sin hallazgos entregados. De sus dos pistas se corrigió (revisión propia, **no independiente**): la huella no cubría motor ni datos (ahora se exige la etiqueta `bateria-congelada` sin cambios), deuda y déficit podían salir «Condicional», las salidas no decían que son experimentales, faltaba el balance anual y se podía guardar una rama con un origen falso. Del bloque 21 están las plantillas «Programa PP» y «Programa PSOE» (ocultas hasta ejecutar la batería, probadas con paquetes inventados) y `docs/GUIA.md`. **La batería no se ha ejecutado.** Falta: decidir quién audita, volver a congelar (commit y etiqueta) y ejecutar. Lo que cambió tras las etiquetas está sin commit.
- **25-12-2026, bloque 20 (en curso):** Codex revisó la batería y las plantillas (`docs/revisiones/codex_2026-12-25/auditoria.md`): 2 P0 y 2 P1, corregidos con una prueba cada uno. **El motor no está auditado:** la segunda pasada agotó la cuota (hasta el 24-01-2027). No se ha vuelto a congelar ni se ha ejecutado la batería. **Pendiente del responsable:** quién audita `motor/` y `nucleo_contable/`.
- **25-12-2026, bloque 20 (cerrado):** con autorización del responsable, un agente Claude (Opus, esfuerzo alto) auditó `motor/` y `nucleo_contable/`: ningún P0 ni P1, seis P2 (`docs/revisiones/codex_2026-12-25/auditoria_motor.md`; **no es independiente**). Corregidos el desfase de financiación que la batería no informaba y la prueba de magnitud por instrumento. Vuelta a congelar: etiqueta `bateria-congelada`; la anterior queda como `bateria-congelada-v1`.
- **25-12-2026, bloque 21 (hecho). Cierra la v1:** batería ejecutada sobre `db506e7` (331 992 diferencias, 0 inviables). 168 conclusiones «No concluyente por cobertura» y 6 «No evaluable». `docs/RESULTADOS_COMPARACION_V1.md` y `docs/INFORME_FINAL_V1.md`. Plantillas visibles y probadas en navegador. Sin push. **Parada final.**
- **25-12-2026, después de la v1 (interfaz «Te toca gobernar»):** encargo del responsable: que sea un laboratorio o juego serio, legible para cualquiera y para ordenador. Un agente Opus revisó la maqueta (`maquetas/`, sustituida) y encontró frases engañosas, corregidas en la versión nueva. `interfaz/juego.py`, `interfaz/static/juego.*`, `tests/test_juego.py` y `docs/DISENO_JUEGO.md`. La pantalla anterior pasa a `/laboratorio`. Decidido con el responsable: se puede gastar a crédito viendo la deuda, sin pensiones por ahora y sin simular partidos. Decidido sin consultar: tope del 20 % por línea, cotizaciones fijas, años 2030, 2038 y 2046. Motor y batería sin cambios.

**26-12-2026, pausa. Dónde estamos:**
- **Qué pasó:** el responsable probó el juego: le gusta, pero no le ve utilidad. Lo que busca es elegir quién gobierna tres legislaturas (PP, PSOE, Vox o Frente Amplio en solitario y, después, coaliciones) y ver qué cambiaría en el país. Descartó un simple buscador de promesas.
- **Dos agentes lo revisaron (solo lectura):** seguir con esa idea, sin venderla como predicción. De 476 fichas, 137 tienen palanca (contando cotizaciones) y 3 traen importe en euros o % del PIB; un mismo tamaño por medida favorece al programa más troceado; entre dos programas inventados, el signo de PIB y empleo a 12 años depende de los supuestos.
- **Hecho:** prueba de lectura `maquetas/sanidad_12_anos.html` («12 años de sanidad», PP y PSOE, misma estructura y la misma cantidad supuesta), con sus cálculos en `maquetas/sanidad_12_anos_calculo.py` (unos 15 s). Se abre directamente en el navegador. No es el resultado de ningún programa. Motor, juego, fichas y protocolo sin cambios.
- **Siguiente paso:** el responsable lee la prueba y contesta: qué ha aprendido, dónde se ha aburrido y si quiere ver otro tema o partido. Si engancha, proponer el plan de la versión por partidos y temas; si no, parar ahí.
- **Decisión pendiente:** esa respuesta. Construir la versión por partidos exige encargo y una versión nueva del protocolo, declarando que ya se vieron resultados. Vox y Frente Amplio siguen sin leer; el PDF de Frente Amplio es posterior al corte.
- **También pendiente del responsable:** ratificar lo aprobado por delegación (protocolo 1.3, paquetes, batería, reglas E5 y sellado de cotizaciones) y decir si eran intencionados los cambios de `.opencode/` a `.claude/` y el borrado de `PROMPT_CODEX_PRIMERA_REVISION.md`, que siguen preparados en git y sin commit.
- **Para abrir el juego:** `/opt/homebrew/bin/python3.14 -m interfaz` y `http://127.0.0.1:8765/`. No queda nada en segundo plano.

**26-12-2026, preparación para publicar:**
- Encargo del responsable: hacer público el repositorio. README nuevo, licencias MIT y CC BY 4.0, `LICENCIAS_Y_FUENTES.md`, aviso en la prueba de sanidad y README anterior en `docs/ESTADO_TECNICO.md`.
- El cambio de `.opencode/` a `.claude/` entra en esta limpieza, aprobada por el responsable; `PROMPT_CODEX_PRIMERA_REVISION.md` sigue en `docs/historico/`.
- Aprobado por el responsable el 26-12-2026: subirlo, borrar la rama remota `proyecto-completo` (ya contenida en `main`) y hacer público el repositorio.
