# Primer encargo para Codex — revisión sin implementación

Copia este prompt en Codex una vez abierta la carpeta `dos_espana`.

---

Lee primero `AGENTS.md`, `PLAN_MAESTRO.md` y `FUENTES_OFICIALES.md` completos.

**Tarea:** realiza una auditoría de preparación del proyecto, solo lectura. Todavía no implementes la simulación ni crees la interfaz.

1. Inspecciona los archivos y la estructura actual del repositorio.
2. Resume el experimento que se pretende construir y sus supuestos principales.
3. Si dispones de navegación web, comprueba que las fuentes oficiales listadas corresponden al indicador descrito. Señala URLs rotas, páginas duplicadas, diferencias de definición y datos cuyo periodo de referencia pueda inducir a error. Si no tienes navegación, dilo expresamente y no simules haber verificado enlaces. No sustituyas una fuente sin justificarlo.
4. Identifica los datos que faltan para construir un baseline coherente y enumera qué tabla/serie exacta habría que descargar de cada organismo.
5. Propón un esquema de datos para observaciones, parámetros, fichas de política, shocks y resultados anuales. Incluye campos de procedencia y calidad.
6. Propón el conjunto mínimo de ecuaciones del motor (PIB/actividad, empleo, inflación, presupuesto/deuda y vivienda), pero no inventes coeficientes. Para cada ecuación, lista variables, unidades, identidad contable, fuentes requeridas y parámetros que siguen sin calibrar.
7. Distingue qué relaciones son identidades contables, cuáles son supuestos de comportamiento y cuáles requerirían estimación causal.
8. Detecta riesgos de sesgo entre PSOE y PP y propone controles de simetría.
9. Devuelve un informe con: hallazgos, errores, datos faltantes, propuesta de esquema, ecuaciones candidatas, riesgos y próximos pasos priorizados.

**Restricciones:**
- No modifiques ningún archivo.
- No instales dependencias.
- No descargues ni redistribuyas datos sin autorización.
- No generes cifras de impacto de políticas.
- No atribuyas efectos causales sin evidencia.
- No inicies automáticamente la siguiente fase.

Al terminar, indica explícitamente que no has modificado el repositorio y enumera la evidencia que respalda tus conclusiones.
