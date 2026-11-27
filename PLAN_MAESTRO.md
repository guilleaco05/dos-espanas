# DOS ESPAÑAS — Plan maestro v1.0

**Fecha de corte documental:** 27 de noviembre de 2026  
**Horizonte de simulación:** 2027–2047 (20 periodos anuales: 2027–2046; cierre al completar 2047)  
**Estado:** diseño metodológico; todavía no es un modelo calibrado ni una previsión.

## 1. Propósito

Construir un experimento de escenarios que compare dos economías gemelas inspiradas en España. España A comienza con un gobierno liderado por el PSOE y España B con uno liderado por el PP. Las dos parten de la misma población, estructura productiva, distribución de renta, deuda, instituciones, recursos, infraestructura, acceso al mercado europeo, moneda y condiciones internacionales.

La pregunta no es «qué partido es mejor», sino: **bajo hipótesis explícitas, qué trayectorias podrían generar distintas combinaciones de políticas, instituciones y acontecimientos comunes**.

Los resultados no serán predicciones puntuales del futuro. Serán escenarios condicionados por los datos, las ecuaciones, los parámetros y los shocks definidos. No se publicará un ganador global ni una puntuación única de ideología.

## 2. Experimento base y límites

### 2.1 Dos economías gemelas, no una partición geográfica literal

En la versión 1, A y B son dos réplicas estadísticas del mismo país. No asignamos a una Madrid y a otra Extremadura, ni dividimos territorios por PIB. Esto evita que las diferencias territoriales iniciales se confundan con los efectos de las políticas.

Ambas economías comparten, por hipótesis:
- pertenencia a la UE y al mercado único;
- euro, política monetaria del BCE y condiciones financieras externas;
- reglas fiscales europeas y acceso equivalente a financiación europea;
- shocks internacionales y condiciones comerciales;
- sistema institucional descentralizado equivalente.

**Fuera de alcance de la versión 1:** costes jurídicos, territoriales, administrativos, de deuda, fronteras, nacionalidad, defensa o pertenencia a la UE que tendría una secesión/división real de España. Se podrá crear después un escenario distinto de partición territorial.

### 2.2 Inicio y calendario

- Corte documental inicial: 27-11-2026.
- Año cero: estado de referencia más reciente disponible, con cada observación etiquetada por su periodo real.
- Primera ronda: ejercicio 2027.
- Vigésima y última ronda: ejercicio 2046.
- Estado final: cierre de 2046 / entrada en 2047, tras 20 transiciones anuales completas.
- No se fingirá que todos los indicadores están disponibles a 31-12-2026: se usará el último dato publicado por indicador y un proceso de actualización/nowcast documentado cuando sea imprescindible.

### 2.3 Gobierno y política

Los perfiles iniciales se basarán en:
1. programas electorales generales más recientes disponibles en la fecha de corte (PSOE y PP, campaña 29N 2026);
2. estatutos, ponencias o documentos ideológicos oficiales cuando aporten información adicional;
3. actuaciones históricas verificables de ambos partidos en gobiernos nacionales, diferenciando contexto y periodo.

Los programas electorales son fuentes primarias de **lo que el partido declara que propone**, no pruebas de que una medida vaya a ejecutarse o funcione. Los efectos se estimarán con fuentes estadísticas, evaluaciones y literatura técnica independiente.

Cada medida se codificará como una ficha estructurada: área, instrumento, destinatarios, intensidad, coste fiscal, financiación, plazo de ejecución, retrasos, canales de transmisión, efectos secundarios posibles, incertidumbre, fuente y grado de concreción.

No se asignará una política a un partido por estereotipo. Si un programa no concreta una medida, quedará como no especificada; no se completará inventando una preferencia.

## 3. Neutralidad y reglas de integridad

1. **Simetría inicial:** todos los valores iniciales y supuestos externos son idénticos para A y B.
2. **Shocks emparejados:** cada réplica Monte Carlo usa los mismos shocks externos y la misma semilla aleatoria para ambos países.
3. **Misma contabilidad:** se aplican las mismas identidades, restricciones presupuestarias, rezagos y reglas de validación.
4. **No hay parámetros secretos:** todo coeficiente tiene definición, unidad, fuente, versión y rango de incertidumbre.
5. **No se confunde correlación con causalidad:** una variación histórica no se atribuye automáticamente a una política.
6. **Costes y beneficios:** cada política registra impactos positivos, negativos, distribución, coste de oportunidad y horizonte temporal.
7. **Retrasos:** las medidas pueden tardar varios años en producir efectos; no se fuerza un impacto inmediato.
8. **Rectificaciones:** los gobiernos pueden cambiar de política al observar resultados, dentro de sus restricciones institucionales y fiscales.
9. **Corrupción sin sesgo partidista:** el riesgo se modela mediante exposición, controles, transparencia, contratación y capacidad de detección; no se asignan escándalos por ideología.
10. **Sin índice total de “país ganador”:** los resultados se presentan por indicador y por distribución de escenarios. Cualquier índice de bienestar requeriría justificar pesos públicamente y permanecería como vista opcional.
11. **Trazabilidad:** cada ronda guarda estado anterior, decisiones, shocks, parámetros, cálculos, versión del motor y narrativa.
12. **La IA no altera los números:** puede resumir, proponer opciones o redactar la crónica; el motor numérico valida y calcula los resultados.

## 4. Modos de simulación

### Modo controlado (primero)

PSOE gobierna A y PP gobierna B durante todo el horizonte, con posibilidad de corregir políticas. Aísla mejor la comparación de trayectorias bajo dos perfiles políticos.

### Modo democrático (fase posterior)

Introduce elecciones periódicas, desgaste, participación, nuevos partidos, coaliciones, cambios de gobierno y posibles corrientes radicales. No se inferirán resultados electorales a partir de una regla simplista: el módulo político deberá documentar sus variables, incertidumbre y límites.

El modo democrático no sustituye al controlado: responde a una pregunta distinta, porque parte del efecto de la política se mezcla con cambios de gobierno.

## 5. Acontecimientos y shocks

Los dos países recibirán el mismo shock externo en cada réplica. Ejemplos de familias de eventos:
- pandemia o crisis sanitaria;
- crisis inmobiliaria/financiera;
- shock energético o de materias primas;
- recesión global y caída de exportaciones;
- desastre natural o climático;
- disrupción tecnológica;
- crisis migratoria;
- escándalos institucionales o corrupción, mediante un módulo de riesgo y supervisión.

No se fijará de antemano una cronología de crisis como si fuese una predicción. Se ofrecerán escenarios narrativos definidos por el usuario y una distribución de eventos estocásticos calibrada con episodios históricos. La intensidad y frecuencia se documentarán.

## 6. Indicadores y módulos

### MVP cuantitativo

- PIB real y PIB real per cápita.
- Productividad y horas/empleo.
- Empleo, paro y participación.
- Inflación y salarios reales.
- Ingresos y gastos públicos, déficit primario, intereses y deuda/PIB.
- Inversión y formación bruta de capital.
- Vivienda: stock, construcción, hogares, precios, alquiler y esfuerzo de acceso.
- Renta disponible, pobreza y desigualdad.

### Módulos posteriores

- Sanidad: gasto, capacidad, listas de espera y resultados disponibles.
- Educación: gasto, recursos, abandono, aprendizaje y formación.
- Energía: dependencia, mezcla de generación, coste y emisiones.
- Instituciones: confianza, estabilidad, transparencia, controles y contratación pública.
- Demografía: población, estructura por edades, migración y hogares.

No se transformarán indicadores heterogéneos en un único «bienestar» sin un marco de ponderaciones explícito.

## 7. Motor de simulación: enfoque propuesto

### 7.1 Núcleo cuantitativo

Modelo dinámico anual de stocks y flujos, con identidades contables obligatorias y ecuaciones de comportamiento documentadas. Separará:
- estado heredado (stocks: deuda, capital, viviendas, población);
- flujos del año (ingresos, gasto, inversión, empleo, construcción);
- decisiones públicas;
- factores externos;
- retardos y efectos persistentes.

Las relaciones se calibrarán con series históricas españolas y evaluaciones de políticas. Cuando no exista evidencia suficientemente sólida, se usará un intervalo amplio o se dejará el parámetro pendiente; no se rellenará con una cifra inventada.

### 7.2 Política pública

Cada gobierno genera un paquete anual de medidas a partir de su perfil documentado, la situación del país, las restricciones presupuestarias y las medidas ya vigentes. La primera versión utilizará reglas transparentes y fichas de política; la IA podrá proponer medidas, pero deberán convertirse en parámetros explícitos y pasar validaciones antes de entrar en el motor.

### 7.3 Incertidumbre y simulaciones repetidas

- Una partida determinista con semilla fija servirá para depuración.
- Después se ejecutarán múltiples réplicas emparejadas (por ejemplo, 100–1.000, sujeto al coste computacional).
- Se presentarán mediana, percentiles, intervalos y frecuencia de resultados, nunca solo una cifra central.
- Se harán análisis de sensibilidad para identificar qué supuestos dominan las diferencias.
- Los shocks compartidos usarán números aleatorios comunes para reducir ruido en la comparación A/B.

### 7.4 Narrativa

Una capa narrativa explicará qué ocurrió, qué decidió cada gobierno y qué mecanismos cuantitativos explican el resultado. Cada afirmación numérica de la crónica deberá enlazar con un resultado registrado del motor. La narrativa no podrá crear o modificar estadísticas.

## 8. Arquitectura técnica recomendada

Construir primero el motor como paquete independiente y testeable, sin depender de la interfaz.

- **Motor:** Python, por su ecosistema de análisis cuantitativo y simulación.
- **Validación:** pytest y pruebas de propiedades/identidades contables.
- **Datos:** CSV/JSON con metadatos de fuente, periodo, unidad, fecha de publicación, estado provisional/definitivo y versión.
- **Persistencia inicial:** SQLite o ficheros JSON/Parquet locales; no hace falta Supabase para probar el modelo.
- **Interfaz inicial:** una vista local ligera una vez validadas las primeras ecuaciones. La elección final entre Streamlit y Next.js se tomará cuando el motor pueda ejecutar una ronda de forma reproducible.
- **Despliegue remoto y base de datos cloud:** posponer hasta tener un modelo útil y datos licenciados/redistribuibles.

No introducir una API de IA ni credenciales en la primera fase. No introducir microservicios, Docker o infraestructura cloud por anticipado.

## 9. Fases de trabajo y puertas de aprobación

### Fase 0 — Especificación y auditoría de datos

Entregables:
- este plan;
- registro de fuentes oficiales;
- baseline con observaciones y metadatos;
- inventario de indicadores faltantes;
- fichas preliminares de programas PSOE/PP;
- protocolo de neutralidad y metodología.

Criterio de salida: todas las variables iniciales tienen fuente, periodo, unidad y calidad identificados; las variables ausentes se declaran como tales.

### Fase 1 — Motor mínimo verificable

Construir modelos de estado, PIB/actividad, empleo, precios y cuentas públicas con una sola trayectoria histórica de referencia. Aún sin IA narrativa ni interfaz sofisticada.

Criterio de salida: tests contables superados, ejecución repetible, parámetros trazables y capacidad de reproducir magnitudes históricas dentro de tolerancias documentadas.

### Fase 2 — Políticas y comparación A/B

Codificar un conjunto reducido de instrumentos en vivienda, fiscalidad/gasto, empleo, empresa e inversión. Ejecutar una ronda común para A y B con idénticos shocks.

Criterio de salida: cada política modifica variables por canales explícitos, con coste y retardos; ninguna cifra sale de un texto libre de IA.

### Fase 3 — Incertidumbre, crisis y Monte Carlo

Añadir shocks comunes, distribuciones de parámetros, sensibilidad y réplicas emparejadas.

Criterio de salida: resultados expresados como distribuciones y trazables a seeds y parámetros.

### Fase 4 — Interfaz y diario de simulación

Dashboard de comparación, gráficos temporales, ficha de decisiones, crónica anual y explorador de escenarios.

Criterio de salida: se puede avanzar un año, guardar/cargar una partida, inspeccionar una decisión y reproducir los resultados.

### Fase 5 — Elecciones y sistema de partidos

Añadir preferencias, apoyo electoral, reglas de coalición, aparición de nuevos partidos y alternancia, con supuestos y límites documentados.

### Fase 6 — Validación y publicación

Revisión externa del método, sensibilidad, documentación y publicación del código/datos que puedan redistribuirse legalmente.

## 10. Qué no hacer todavía

- No simular veinte años con parámetros improvisados.
- No encargar a un LLM que invente PIB, paro, deuda o inflación.
- No mezclar datos observados con pronósticos sin etiquetarlos.
- No asumir que todo gasto público tiene multiplicador positivo ni que toda rebaja fiscal se autofinancia.
- No asumir que una propuesta electoral se implementa automáticamente.
- No construir una aplicación completa antes de verificar las ecuaciones.
- No copiar el prototipo narrativo de 2027 como evidencia: sus cifras de impacto eran ilustrativas y deben descartarse.

## 11. Decisión inmediata

El primer encargo a Codex será **solo de lectura y planificación**: inspeccionar la carpeta, leer `AGENTS.md`, este plan y el registro de fuentes; proponer un diseño de datos y una lista de variables que falten. No debe implementar todavía el motor ni modificar los datos. Tras revisar ese informe, se aprobará la Fase 0/1 de forma explícita.
