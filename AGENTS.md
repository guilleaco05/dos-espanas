# AGENTS.md — Dos Españas

## Propósito

Este repositorio desarrolla un experimento reproducible de escenarios comparados entre dos economías gemelas inspiradas en España: una gobernada inicialmente por el PSOE y otra por el PP. Lee `PLAN_MAESTRO.md` y `FUENTES_OFICIALES.md` antes de trabajar.

## Reglas no negociables

1. Neutralidad: no favorecer ni penalizar a PSOE, PP, izquierda o derecha por diseño. Aplicar idénticas condiciones iniciales, restricciones y shocks externos emparejados.
2. Evidencia: no inventar datos, fuentes, parámetros, citas ni efectos causales. Si un dato no está disponible, marcarlo como `null`/pendiente y explicar qué hace falta.
3. Trazabilidad: cada observación debe almacenar URL, organismo, fecha de publicación, periodo observado, unidad, metodología/base y estado (provisional/definitivo/estimación).
4. Separación: distinguir dato observado, previsión oficial, supuesto del modelo, parámetro calibrado y salida simulada.
5. Causalidad: no inferir que una política causó un resultado por mera coincidencia histórica. Documentar mecanismo y evidencia.
6. Simetría: usar la misma ecuación, versión, parámetros generales y seed para ambos países, salvo diferencias justificadas por decisiones o estados endógenos.
7. Contabilidad: validar identidades de cuentas nacionales y presupuestarias; impedir déficits/deuda incoherentes por errores de cálculo.
8. IA: los modelos generativos no calculan ni alteran indicadores cuantitativos. Solo pueden proponer acciones en un formato estructurado sujeto a validación y redactar explicaciones vinculadas a resultados registrados.
9. No construir un índice único de ganador. Presentar indicadores desglosados y distribuciones de incertidumbre.
10. No ejecutar despliegues, compras, llamadas de pago, crear credenciales, publicar datos ni modificar recursos externos sin autorización explícita.

## Flujo de trabajo

- Antes de modificar archivos, inspecciona el repositorio y explica el alcance propuesto.
- Trabaja por fases; no empieces la fase siguiente automáticamente.
- Mantén separados los datos originales, los datos normalizados, los parámetros del modelo y los resultados simulados.
- Añade tests a cada ecuación o transformación nueva.
- Usa seeds explícitas y registra versiones para que una simulación se pueda reproducir.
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

Solo están aprobados los documentos de planificación y el inventario inicial de fuentes. No está aprobada todavía la implementación del motor, la descarga masiva de datos, el uso de APIs externas, la interfaz web ni el despliegue.
