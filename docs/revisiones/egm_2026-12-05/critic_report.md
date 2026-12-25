# Etapa 7: crítica (diseño, estructura, estilo)

**Revisado:** `PLAN_MAESTRO.md` (líneas 1–147) y `docs/PROTOCOLO_COMPARACION_POLITICA_1.2_BORRADOR.md`.
**Estándar:** `feature-spec-standard.md`, que aplican los revisores de diseño y estructura.
**Revisores:** `egm-design`, `egm-structural` y `egm-style`, en Sonnet y con contexto limpio.

## Diseño (`egm-design`)

**Veredicto:** no está listo para sellar el 1.2 tal como está.

La arquitectura de la capa de laboratorio es razonable. Los fallos están en cómo se gobierna la neutralidad y en huecos de especificación que cambian resultados.

### Bloqueantes

**B1. El laboratorio puede reproducir la comparación PSOE–PP sin las protecciones del protocolo.**

Basta con poner A = plantilla PSOE y B = plantilla PP en 2027–2030. Así se obtiene una diferencia A − B que no pasa por nada de esto:
- cobertura;
- «efecto no evaluado»;
- batería;
- desigualdades conocidas del motor;
- rango.

Con 0 fichas representadas, la diferencia saldría cerca de 0 y se leería como «programas equivalentes». También permite simular gobiernos posteriores a 2030.

Corrección propuesta:
- Toda ejecución que use una plantilla de programa hereda la divulgación del protocolo. Si no puede mostrarla, la plantilla no se puede seleccionar.
- Etiqueta: «escenario de usuario con plantilla de programa (cobertura X %)».
- El orden de A y B es neutral y se puede intercambiar.

**B2. La mitigación de E5 cubre la manipulación del método, no el efecto de selección ya conocido.**

La cobertura muestra una asimetría entre partidos:

| Fichas | PP | PSOE |
|---|---|---|
| Palanca fiscal | 21 | 9 |
| Gasto (`g`) | 22 | 58 |
| Coste E4 | 0 | 7 |

E5 se apoya en la AEAT y el IVA, así que haría centrales sobre todo las medidas fiscales. Las de gasto se quedan como E4, que solo cuenta como sensibilidad. El cambio 2 tiene el mismo problema: cotizaciones 3 y 6, pensiones 9 y 4.

Corrección propuesta:
- Añadir al 1.2 una tabla de incidencia previa, hecha solo con recuentos: cuántas fichas pasan a ser cuantificables con E5 y cuántas siguen sin canal, por partido.
- Declarar que la asimetría es conocida y que la neutraliza la etiqueta «no concluyente por cobertura».
- Definir qué hace E5 con el gasto, o declarar que no lo cubre.
- Exigir una revisión independiente del método antes de sellarlo.

### Importantes

1. **Faltan alternativas, riesgos y no objetivos.** Ver también el informe de estructura.
2. **El estado de aprobación es contradictorio.**
   - Redactarlo como «aprobado en principio; el sellado depende de la revisión EGM; cualquier cambio de fondo exige una nueva aprobación».
   - Resolver las áreas con un criterio escrito antes de mirar recuentos por partido.
3. **Herencia entre legislaturas ambigua.**
   - Problemas:
     - Las partidas se agregan en `g` e `ig`. Cambiar una partida sustituye todo `g` y borra la herencia sin avisar.
     - `PolicyChange.value` es un nivel, no un incremento.
     - Los límites se comprueban por cambio, no sobre la suma.
     - Una medida temporal vuelve a 0, no al nivel heredado.
   - Corrección:
     - un único agregador por medidas, con límites sobre la suma;
     - al vencer, volver al acumulado;
     - una prueba de simetría al intercambiar el orden de los gobiernos.
4. **«Inviable» no está definido para dos economías.**
   - Separar `fuera_de_rango` de `no_convergente`.
   - Si una economía es inviable, lo es toda la comparación, indicando el motivo, el instrumento y el año.
5. **Reproducibilidad y coste sin respaldo.**
   - No hay semilla.
   - Nada garantiza que la iteración converja.
   - La batería puede llegar a miles de ejecuciones.
   - Corrección: quitar «semilla», añadir una prueba de convergencia en casos extremos y medir el tiempo por ejecución, guardar resultados en caché por huella y poner un tope a la batería.
6. **El prerregistro no tiene puerta humana, sello ni revisión independiente.**
   - Commit local sin push en tres puntos de sellado: método E5, congelación de paquetes y congelación de la batería. Cada uno con una parada y aprobación expresa del responsable.
   - Revisión independiente antes de congelar.
   - La segunda revisión de fichas por muestra auditada por partido.
   - Toda corrección hecha después de ver resultados se publica con y sin ella.
   - Reescribir la justificación de la fila «Protocolo 1.2».
7. **«Salario real» y «PIB por habitante» no están definidos** (por hora o por ocupado; qué deflactor). Fijar la fórmula y sellarla en la Fase 1. Publicar las dos versiones del salario.
8. **Mover el 1.1 rompe sus enlaces o su huella.** Moverlo sin editarlo, actualizar solo `fichero` en el registro y anotar que los enlaces quedan rotos a propósito. Alternativa: dejarlo donde está.

### Menores

- Hay 7 fichas E4 con 8 cifras, no «7 cifras».
- Defensa: hacer la cuenta o marcarla como hipótesis.
- «Escenario» tiene tres sentidos.
  - Aclarar que `ejecutar_escenario` se apoya en `World`, `run_world`, `override_years` y `environment_fingerprint`.
  - La huella de una rama no debe incluir nombre, etiqueta ni padre.
- Emparejar PSOE + FA frente a PP + Vox ya es un juicio implícito. Justificar el criterio de emparejamiento y el de selección de partidos.

## Estructura (`egm-structural`)

### Bloqueantes

1. **No hay evaluación de alternativas.** Afecta a:
   - laboratorio antes que programas;
   - E5;
   - solo PSOE y PP;
   - local primero;
   - gobierno por legislatura;
   - límites;
   - reparto de modelos.
2. **No hay sección de riesgos y mitigaciones.** Faltan, entre otros:
   - sesgo de E5;
   - no convergencia;
   - inviabilidad;
   - simetría;
   - límites;
   - doble contabilización;
   - herencia;
   - poppler;
   - lectura política.

### Importantes

1. **Faltan secciones identificables:** problema, objetivos y no objetivos, y arquitectura propuesta (componentes y flujo).
2. **El estado del 1.2 se contradice entre documentos.**
   - Usar tres estados: borrador, aprobado sin sellar y vigente.
   - La Fase 0.1 pasa a «Sellar el 1.2».
   - Añadir a §1 la decisión sobre las áreas.
3. **El borrador 1.2 no se puede integrar de forma trazable.**
   - Faltan:
     - la línea `**Versión:** protocolo-1.2`;
     - una tabla Apartado | Texto 1.1 | Texto 1.2 | Efecto;
     - los cambios ordenados por apartado.
   - Apartados del 1.1 afectados por E5 que no se enumeran:
     - la introducción;
     - §3 (ficha);
     - §4.1;
     - §5;
     - §7 (batería);
     - §8 (orden de etiquetas y desigualdades);
     - §9 (lista de control).
4. **El borrador no tiene alternativas, y solo el cambio 1 tiene riesgos.**
5. **La jerarquía de títulos es incorrecta.** Hay varios `#` al mismo nivel que el título. Corrección: §0–§7 en `##` y las fases en `###`.
6. **«Reglas fijas» cuelga de «Reparto de modelos», y hay pseudotítulos.** Corrección: crear secciones `##` para ciclo de bloque, condiciones de parada, reparto de modelos y reglas fijas.

### Menores

- `docs/REGISTRO_EJECUCION.md` no existe; `docs/revisiones/` no está en el índice.
- Las referencias van como código en línea en vez de enlaces relativos.
- El bloque de metadatos no tiene saltos de línea.
- El vocabulario de esfuerzo mezcla idiomas, y la fila de Codex tiene «—».
- A la tabla de modelos le faltan la Fase 9, la fase de las filas sueltas y la tarea de poppler.
- Las tablas no usan la negrita igual.
- Los principios están duplicados en AGENTS.md.
- La sección de cambios del 1.2 tiene un nivel de título distinto al del 1.1.

**Comprobado y correcto:** existen las referencias cruzadas, las secciones del protocolo citadas existen en el 1.1 y las cifras 302, 168, 0 y 7 coinciden.

## Estilo (`egm-style`)

### Bloqueante

1. **El estado del 1.2 se contradice** (plan, líneas 7, 10 y 58; borrador, líneas 3 y 75–77). Propone reescribirlo como «aprobado salvo la decisión de áreas; vigente cuando se registre la huella».

### Importantes

1. **Términos sin definir.** Añadir un glosario de 10 a 12 líneas con:
   - EGM;
   - huella;
   - `core_v2`;
   - baseline;
   - SEC;
   - COFOG;
   - E1–E5;
   - P0/P1;
   - cuña de IVA;
   - ex ante;
   - `excluida_motor`;
   - ramas;
   - denominador;
   - Codex;
   - el corte.
2. **«Seguramente» supera los límites, sin la cifra.**
3. **Se usa «por país» donde debería decir «por economía»** (plan, líneas 79 y 123; borrador, líneas 14 y 52).
4. **La regla de subagentes está duplicada** (líneas 136 y 140).
5. **La escala de esfuerzo mezcla idiomas.** Además, Codex no está definido.
6. **La fecha del PDF de Frente Amplio no tiene consecuencia escrita.** Tampoco se explica qué es el corte.
7. **La decisión pendiente sobre las áreas no da opciones ni costes.** Las dos opciones son 12 áreas (dejando fuera 197 y 102 puntos) o 17 áreas.

### Menores

- «Innegociables» es retórico, y el principio 10 es vago.
- Hay cuantificadores vagos: «menor», «unas pocas líneas», «bloqueo real».
- «Jornada» y «se sube» no dicen qué ni a dónde.
- La columna «Por qué» usa justificaciones subjetivas.
- La unidad «ex ante sin cuña» se repite tres veces.
- La cláusula «que calcula el motor» tiene un referente ambiguo.
- No se definen «central» ni «sensibilidad».
- Hay redundancia en «todas las medidas de todos los partidos».
- «El agente no los ha consultado» no se puede verificar: «declara que…».
- El 2030 no tiene motivo explicado.
- La extracción y los resultados llevan la misma fecha, el 29-11-2026.
