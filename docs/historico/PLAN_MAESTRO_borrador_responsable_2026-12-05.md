# 2ESPAÑAS — PLAN MAESTRO DE EJECUCIÓN
## Desde la extracción de programas hasta el laboratorio de políticas

**Responsable del proyecto:** Guillermo  
**Agente principal:** Claude  
**Versión de referencia del motor:** 0.8.3, con los desarrollos posteriores del proyecto  
**Horizonte económico:** 2027–2046  
**Estado inicial:** 2025 observado; 2026 como año puente  
**Programas:** PSOE y PP, elecciones generales del 29 de noviembre de 2026  
**Protocolo:** Comparación política 1.1

---

# 0. MISIÓN GENERAL

Llevar 2Españas desde su estado actual hasta un producto funcional que permita comparar dos economías españolas bajo paquetes de políticas diferentes:

- España A: paquete de políticas del PSOE.
- España B: paquete de políticas del PP.

Ambas economías deben partir de las mismas condiciones iniciales y compartir las mismas circunstancias externas.

El usuario debe poder:

1. Ejecutar una simulación de 20 años.
2. Consultar la evolución económica de ambos países.
3. Comparar indicadores económicos y fiscales.
4. Identificar qué medidas explican las diferencias.
5. Modificar una medida de cualquiera de las economías.
6. Ejecutar un escenario alternativo.
7. Compararlo con el escenario original sin modificarlo.

El proyecto es un experimento económico contrafactual, no una predicción electoral ni una afirmación de qué partido gobernaría mejor España en la realidad.

## PRINCIPIOS INNEGOCIABLES

1. Neutralidad metodológica entre partidos.
2. Fuentes verificables y trazabilidad documental.
3. Separación de observaciones, proyecciones y supuestos.
4. Coherencia contable y económica.
5. Ausencia de coeficientes inventados presentados como estimaciones.
6. Escenarios reproducibles.
7. Incertidumbre visible.
8. Ninguna puntuación política o ganador global.
9. Ninguna modificación silenciosa de los escenarios originales.
10. Priorizar funcionalidad sobre documentación redundante.

---

# 1. AUTONOMÍA Y FORMA DE TRABAJO

Tienes autorización para ejecutar el proyecto por bloques consecutivos, desde la extracción documental hasta una primera versión funcional del laboratorio.

No necesitas solicitar aprobación para cada decisión técnica menor.

Trabaja sin subagentes ni agentes paralelos. Mantén un único responsable de las modificaciones del repositorio.

Al terminar cada bloque:

- Ejecuta sus pruebas.
- Comprueba que no se han alterado datos originales.
- Guarda sus resultados.
- Actualiza un registro breve de ejecución.
- Continúa automáticamente al siguiente bloque si no existe un bloqueo real.

No interrumpas el trabajo para presentar informes intermedios extensos.

Solo debes detenerte si:
- Falta un documento imprescindible.
- Una fuente no se puede verificar.
- Una decisión requiere inventar un dato o una relación económica.
- Existe riesgo de pérdida o sobrescritura de datos.
- Una incoherencia bloquea realmente la siguiente fase.

Cuando exista una limitación, intenta avanzar en las partes independientes y registra el bloqueo.

No realices commits sin autorización expresa.

No elimines archivos ni reviertas cambios de otras fases.

---

# 2. FASE A — EXTRACCIÓN COMPLETA DE LOS PROGRAMAS

## Documentos disponibles

PSOE:
`politicas/programas/PSOE_29N_2026_original.pdf`

PP:
Utilizar el PDF original ya registrado en `politicas/programas/`.

Verifica los identificadores y las huellas en `politicas/programas_v1.json`.

No descargues versiones alternativas ni utilices programas de elecciones anteriores.

## Trabajo

Lee ambos documentos completos.

Extrae las propuestas en dos pasadas independientes:

Primera pasada:
- Programa del PSOE completo.
- Creación de fichas del PSOE.

Segunda pasada:
- Programa del PP completo.
- Creación de fichas del PP.

Después realiza una revisión cruzada utilizando exactamente el mismo esquema.

No analices el resultado de las elecciones ni permitas que influya en la interpretación de las propuestas.

El documento del PSOE tiene dos páginas sin texto extraíble. Examínalas visualmente para comprobar si contienen contenido relevante.

## Áreas

Extrae las medidas relativas a:

1. Fiscalidad.
2. Gasto público.
3. Inversión pública.
4. Pensiones.
5. Empleo.
6. Salarios.
7. Vivienda.
8. Energía.
9. Defensa.
10. Sanidad.
11. Educación.
12. Protección social.
13. Demografía y familia.
14. Empresas y autónomos.
15. Productividad.
16. Comercio exterior.
17. Otras propuestas económicas relevantes.

## Fichas

Cada propuesta debe ser una medida individual y verificable.

Incluye:
- Identificador único.
- Partido.
- Documento.
- Página y apartado.
- Texto o descripción fiel.
- Estado de la medida.
- Instrumento económico.
- Magnitud y unidad.
- Coste estimado.
- Fuente del coste.
- Financiación.
- Calendario.
- Duración.
- Retardo de aplicación.
- Representabilidad.
- Mecanismo económico.
- Calidad de evidencia.
- Limitaciones.
- Motivo de exclusión, si corresponde.

Clasifica los costes como:
- Estimación oficial independiente.
- Estimación independiente no oficial.
- Estimación publicada por el partido.
- Cálculo propio reproducible.
- Coste desconocido.

Nunca conviertas una declaración general en una medida cuantificada.

No interpretes la ausencia de una propuesta como oposición a ella.

## Resultado

Crear:
- Fichas individuales de ambos partidos.
- Inventario de propuestas.
- Tabla comparativa.
- Relación de medidas comunes y diferentes.
- Relación de propuestas no cuantificadas.

Valida todas las referencias de página y apartado contra los PDF originales.

---

# 3. FASE B — NORMALIZACIÓN ECONÓMICA Y COSTES

Utiliza el protocolo 1.1.

## PIB común

Utiliza la senda:

`data/processed/pib_nominal_v1/senda_pib_nominal.csv`

Distingue:
- 2025: dato observado provisional.
- 2026–2028: cálculo propio basado en previsiones oficiales.
- 2029–2046: extensión propia mediante supuestos.

Conserva las tres naturalezas documentales. No llames proyección oficial al tramo calculado.

Ejecuta una sensibilidad con las distintas variantes neutrales del motor.

La referencia de conversión debe ser común e independiente de las políticas de ambos países.

## Conversión de importes

Diferencia:

**Importes fijos en euros**

Ambos países reciben el mismo importe monetario. Cuando se introduzca en el motor como proporción del PIB potencial, utiliza el PIB potencial de cada economía.

**Medidas expresadas como porcentaje del PIB**

Mantén su intensidad relativa.

**Cambios de tipos impositivos**

No conviertas directamente una variación del tipo legal a puntos del PIB.

Solo utiliza una estimación de recaudación respaldada por una fuente verificable o un cálculo propio claramente identificado y con sensibilidad.

Cuando una estimación de costes solo esté disponible para un año, aplica la regla establecida en el protocolo 1.1 y conserva la alternativa como sensibilidad.

## Financiación

Todos los paquetes se evaluarán con las tres alternativas comunes:

1. Medidas sin financiación adicional identificada: incremento de deuda.
2. Compensación mediante reducción de gasto.
3. Compensación mediante IRPF.

No inventes partidas concretas de recorte cuando el programa no las identifique.

Si la distribución de los recortes no puede representarse neutralmente, identifica esa limitación y utiliza escenarios de sensibilidad.

No contabilices dos veces el mismo coste o ingreso.

## Resultado

Crear una base normalizada de medidas, costes y fuentes preparada para su integración en el motor.

---

# 4. FASE C — ANÁLISIS DE COBERTURA DEL MOTOR

Compara las propuestas extraídas con las capacidades reales del motor.

El motor ya dispone de cinco instrumentos diferenciables por economía:

- IVA.
- IRPF.
- Impuesto de sociedades.
- Consumo público.
- Inversión pública.

También existen mecanismos parcialmente disponibles relacionados con:
- Cotizaciones.
- Revalorización de pensiones.
- Edad efectiva de jubilación.
- Transferencias extraordinarias.

Identifica qué medidas necesitan nuevas funcionalidades.

## Criterios de prioridad

Para cada funcionalidad pendiente analiza:

- Diferencia entre las propuestas de los partidos.
- Importancia económica y fiscal.
- Disponibilidad de datos.
- Posibilidad de formular un mecanismo causal.
- Retardo de aplicación.
- Riesgo de doble contabilización.
- Incertidumbre de los parámetros.
- Efectos secundarios.

Prioriza las medidas que puedan modificar significativamente la comparación económica.

No desarrolles automáticamente los 17 bloques completos.

No es necesario incorporar una medida si no existe una formulación defendible.

## Especial atención

Comprueba la simetría entre:
- Inversión pública.
- Consumo público.
- Educación.
- Sanidad.
- I+D.
- Productividad y capital humano.

No permitas que el modelo atribuya efectos productivos a unas partidas y los omita en otras sin justificarlo.

Evalúa también si hacen falta mecanismos específicos para:

- Salario mínimo y empleo.
- Vivienda y oferta inmobiliaria.
- Energía y costes productivos.
- Defensa.
- Cotizaciones diferenciadas.
- Pensiones y jubilación.

## Resultado

Crear una matriz:

| Medida | PSOE | PP | Representabilidad | Desarrollo necesario |
|---|---|---|---|---|

Clasificar cada propuesta como:
- Representable.
- Parcialmente representable.
- No representable.

---

# 5. FASE D — AMPLIACIÓN SELECTIVA DEL MOTOR

Implementa las funcionalidades que realmente sean necesarias para representar las diferencias relevantes encontradas.

No hagas una reescritura completa del motor.

## Arquitectura

El motor debe continuar siendo independiente de los partidos.

Debe recibir instrumentos económicos y trayectorias de políticas, no conocer directamente las etiquetas PSOE o PP.

Cada nueva política debe tener:
- Valor inicial.
- Unidad.
- Trayectoria temporal.
- Año de inicio.
- Duración.
- Retardo.
- Coste fiscal.
- Mecanismo económico.
- Parámetros.
- Incertidumbre.
- Efectos secundarios.

Los parámetros de comportamiento deben conservar la clasificación:
- Observados.
- Estimados.
- Calibrados.
- Hipotéticos.

## Reglas de implementación

Antes de añadir una ecuación:

1. Comprueba qué mecanismo ya existe.
2. Comprueba si hay doble contabilización.
3. Define las unidades.
4. Define el sentido económico.
5. Define el retardo.
6. Define qué datos permiten calibrarlo.
7. Explicita qué parte es hipótesis.

Evita introducir un multiplicador independiente para cada propuesta política.

Un mismo mecanismo económico debe utilizar los mismos parámetros para ambas economías.

Si una propuesta no puede representarse de forma defendible, permanece excluida.

## Entregable

Motor ampliado con instrumentos configurables y pruebas específicas.

Mantén las versiones anteriores de las configuraciones y resultados para poder comparar.

---

# 6. FASE E — CONFIGURACIÓN DE ESPAÑA A Y ESPAÑA B

Una vez preparadas las políticas representables, crea los paquetes de cada economía.

## Condiciones iniciales

Ambas economías parten del mismo estado inicial.

- Mismo estado contable.
- Mismas condiciones demográficas iniciales.
- Misma población activa.
- Mismo capital inicial.
- Mismos parámetros generales.
- Mismas condiciones exteriores.
- Mismos shocks.
- Mismo año puente 2026.

Las diferencias deben aparecer como consecuencia de las políticas aplicadas.

## Modalidad 1: experimento de régimen

Horizonte 2027–2046.

Se mantienen los paquetes de políticas de cada programa según su duración y calendario.

Si una propuesta es temporal, no se transforma artificialmente en permanente.

Si carece de calendario, cualquier supuesto de aplicación debe identificarse.

## Modalidad 2: experimento por mandatos

Aplicación de las medidas durante 2027–2030.

No se inventan elecciones futuras ni resultados electorales.

A partir de 2031 no se incorporan nuevas decisiones de gobierno.

Las medidas aprobadas que tengan efectos persistentes mantienen su trayectoria legal. Las promesas no ejecutadas no se convierten automáticamente en políticas permanentes.

## Escenarios financieros

Ejecuta las tres alternativas de financiación aprobadas.

## Arquitectura

Crea configuraciones independientes:

- Escenario A: PSOE.
- Escenario B: PP.
- Escenario neutral: sin diferencias de política.
- Escenarios alternativos derivados.

Las ramas deben ser inmutables: crear una variante no puede alterar el escenario de referencia ni sus años anteriores.

Comprueba que dos países con idénticas políticas generan trayectorias idénticas.

---

# 7. FASE F — SIMULACIONES COMPARATIVAS

Ejecuta las simulaciones 2027–2046.

No hagas una única ejecución y des por concluido el trabajo.

## Escenarios de referencia

Conserva las tres variantes de pensiones:
- Moderada.
- Ligada a salarios.
- Contenida.

No elijas retrospectivamente la que favorezca más a un partido.

Las comparaciones deben utilizar la misma variante de pensiones en ambos países.

Utiliza `v1` como referencia de desarrollo del sector exterior y conserva `v3` como sensibilidad experimental.

## Matriz de experimentación

Combina:

- Dos paquetes políticos.
- Dos modalidades de ejecución.
- Tres alternativas de financiación.
- Tres variantes de pensiones.

Esto genera una matriz inicial de escenarios comparables.

Añade después sensibilidades sobre los parámetros que más condicionan los resultados.

No utilices probabilidades para escenarios que solo sean hipótesis.

## Indicadores

Calcula y presenta, cuando estén disponibles:

**Economía**
- PIB real.
- PIB nominal.
- Crecimiento.
- PIB por habitante.
- Consumo.
- Inversión.
- Productividad.

**Trabajo**
- Empleo.
- Desempleo.
- Población activa.
- Horas trabajadas.
- Salarios reales.

**Precios**
- IPC.
- Inflación.
- Deflactor del PIB.

**Sector exterior**
- Exportaciones.
- Importaciones.
- Competitividad.
- Peso del comercio exterior.

**Sector público**
- Ingresos.
- Gastos.
- Saldo primario.
- Déficit.
- Intereses.
- Deuda.
- Gasto en pensiones.

No inventes indicadores sociales que el motor no calcula correctamente.

## Atribución

Cuando sea posible, permite aislar el impacto de una medida concreta ejecutando una variante en la que solo cambie ese instrumento.

Documenta que los efectos individuales pueden no sumar los efectos del paquete completo debido a interacciones.

## Presentación

Nunca generes un índice único de ganador.

Compara cada indicador, sus diferencias, sus hipótesis y sus incertidumbres.

Los resultados deben describirse como condicionales al modelo.

---

# 8. FASE G — AUDITORÍA INDEPENDIENTE CON CODEX

Cuando los escenarios estén preparados y antes de interpretar los resultados políticos, realiza una revisión independiente del repositorio mediante Codex.

No uses subagentes.

Modelo recomendado:
- GPT-6.2 Astra, si está disponible.
- GPT-6.2 Sol como alternativa.

La auditoría será exclusivamente de lectura. Codex no debe modificar archivos.

## Qué debe revisar

1. Ecuaciones y unidades.
2. Consistencia de las identidades contables.
3. Coherencia de las políticas implementadas.
4. Igualdad de condiciones iniciales.
5. Igualdad de shocks comunes.
6. Ausencia de doble contabilización.
7. Tratamiento de la financiación.
8. Separación entre datos y supuestos.
9. Inmutabilidad de ramas y escenarios originales.
10. Reproducibilidad de resultados.
11. Posibles sesgos estructurales entre A y B.
12. Limitaciones que impidan comparar determinados indicadores.

Clasificación:

- P0: impide utilizar el resultado.
- P1: distorsión importante que debe documentarse o corregirse antes de publicar.
- P2: mejora posterior.

Claude resolverá los P0 y los P1 que afecten directamente a la comparación.

No es necesario volver a auditar cada cambio menor.

Una vez terminada esta auditoría, no se necesita consumir más cuota de Gemini.

---

# 9. FASE H — INTERFAZ DEL LABORATORIO 2ESPAÑAS

Construye la interfaz después de estabilizar el esquema de resultados del motor.

El motor económico debe seguir funcionando de forma independiente de la interfaz.

## Pantalla principal

Dos economías comparadas:

España A:
- Indicadores.
- Evolución anual.
- Paquete de políticas.

España B:
- Indicadores.
- Evolución anual.
- Paquete de políticas.

## Visualizaciones

Gráficos temporales comparativos de:
- PIB.
- PIB por habitante.
- Empleo y paro.
- Salarios.
- Inflación.
- Déficit.
- Deuda.
- Pensiones.

Selector de año para consultar los valores de cada economía.

Tabla comparativa con diferencias absolutas y porcentuales.

## Laboratorio de políticas

El usuario puede:

1. Elegir una economía.
2. Elegir un año.
3. Seleccionar una política.
4. Modificar su valor.
5. Elegir duración.
6. Elegir cómo financiarla.
7. Crear una rama alternativa.
8. Ejecutar la nueva simulación.
9. Compararla con el escenario original.

La simulación original debe permanecer intacta.

Permite guardar, duplicar, nombrar y exportar escenarios.

## Transparencia

Cada indicador debe permitir consultar:
- Unidad.
- Fuente.
- Datos observados.
- Parámetros.
- Supuestos.
- Limitaciones.
- Escenario de procedencia.

No utilices colores, puntuaciones o indicadores que impliquen un ganador global.

---

# 10. CONTROL DE CALIDAD Y REPRODUCIBILIDAD

Mantén todas las pruebas existentes.

En cada etapa importante:
- Ejecuta los tests correspondientes.
- Ejecuta la suite completa al cerrar las fases principales.
- Comprueba hashes de originales.
- Comprueba integridad de `core_v2`.
- Comprueba baseline.
- Comprueba reproducibilidad de resultados.

Nunca actualices automáticamente expectativas de tests para hacerlas pasar si falla un comportamiento económico. Primero comprueba si el criterio sigue siendo válido y documenta cualquier modificación.

Conserva:
- Código de cada versión.
- Configuraciones.
- Datos originales.
- Transformaciones.
- Resultados.
- Fuentes.
- Informes breves de decisiones.

No hagas commits sin autorización expresa.

No elimines archivos históricos.

---

# 11. ENTREGABLES FINALES

Al terminar deben existir:

1. Los dos programas originales archivados.
2. Fichas completas de las medidas de ambos partidos.
3. Catálogo comparativo de políticas.
4. Matriz de representabilidad.
5. Instrumentos económicos implementados.
6. Configuraciones de España A y España B.
7. Escenario neutral.
8. Escenarios de régimen.
9. Escenarios por mandato.
10. Tres alternativas de financiación.
11. Resultados anuales 2027–2046.
12. Análisis de sensibilidad.
13. Informe de auditoría Codex y resolución de problemas.
14. Interfaz funcional.
15. Laboratorio de políticas operativo.
16. Guía breve para ejecutar y modificar simulaciones.

---

# 12. CRITERIOS DE FINALIZACIÓN

El proyecto estará listo para su primera entrega funcional cuando:

- Ambos programas hayan sido leídos completamente.
- Las medidas relevantes estén registradas con referencias verificables.
- Los instrumentos representables estén conectados al motor.
- Las exclusiones sean explícitas.
- Las dos economías partan de las mismas condiciones.
- Los escenarios sean reproducibles.
- El laboratorio pueda crear ramas sin alterar el original.
- Los tests estén superados.
- La auditoría independiente no tenga hallazgos P0 pendientes.
- El usuario pueda modificar una política y observar su efecto sobre la trayectoria económica.

La comparación política solo podrá ofrecer conclusiones condicionales cuando la cobertura del motor sea suficiente para el indicador estudiado.

Si existen lagunas importantes, mostrar «no concluyente».

## INSTRUCCIÓN FINAL

Ejecuta este plan por fases consecutivas.

No vuelvas a solicitar aprobación para tareas ordinarias.

No dediques tiempo a crear documentos redundantes.

No amplíes la búsqueda de datos sin una necesidad económica concreta.

No construyas la interfaz antes de que las salidas del motor estén estabilizadas.

No hagas commits.

Prioriza código funcional, resultados reproducibles y progreso real.

Al finalizar cada fase, registra brevemente su estado y continúa con la siguiente si no existe un bloqueo sustancial.

Si una medida no puede modelarse con suficiente fundamento, exclúyela del cálculo central y continúa con las demás.

No sacrifiques la neutralidad para conseguir una comparación aparentemente completa.

**El objetivo es entregar un laboratorio económico funcional, transparente y experimental, no demostrar que un partido es mejor que el otro.**