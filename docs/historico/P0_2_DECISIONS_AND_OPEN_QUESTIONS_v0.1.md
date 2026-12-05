# P0.2 — Decisiones y cuestiones abiertas

**Fecha:** 28-11-2026 · Referencias: [especificación](P0_2_MVP_MODEL_SPEC.md) · [inventario](P0_2_CORE_DATA_INVENTORY.md)

## 1. Decisiones que requieren tu aprobación

| ID | Decisión | Recomendación | Alternativa y coste |
|---|---|---|---|
| **D-1** | Forma del motor | Brecha de producción con contabilidad; multiplicadores explícitos; consumo e inversión descomponen el PIB; importaciones residuales | PIB determinado por ecuaciones de demanda: más intuitivo, pero con parámetros no identificables y multiplicadores ocultos |
| **D-2** | Calendario | Estado 2025, puente 2026, rondas 2027–2046, cierre «entrada en 2047» (plan maestro) | Incluir el ejercicio 2047: son 21 años. Tu encargo dice «20 años (2027–2047)»; hay que fijar una lectura |
| **D-3** | Demografía y hogares | Adoptar una proyección oficial (INE o Eurostat) como exógena, tras adquirirla | Cohortes propias: más trabajo y mezcla mortalidad con migración |
| **D-4** | Unidad de los impuestos | pp de PIB de recaudación ex ante | Tipos legales: requiere una fuente oficial de rendimiento por figura. Sin ella sería inventar |
| **D-5** | Regla fiscal | Sin reacción automática en la base; avisos. Una regla simétrica opcional después | Regla activa: evita sendas explosivas, pero puede dominar los resultados y es una política en sí misma |
| **D-6** | Instrumentos | IVA, IRPF, Sociedades, consumo público, inversión pública, pensiones; vivienda pública bloqueada | Añadir salario mínimo, jornada o defensa exige datos y canales nuevos |
| **D-7** | Aceptación del backtest | Igualar o mejorar la referencia ingenua en crecimiento y paro; deuda ±6 pp | Fijarlo **antes** de ver resultados, sea cual sea |
| **D-8** | Parámetros hipotéticos | Aceptar la tabla §4 solo como **versión de desarrollo**; revisión de literatura antes de publicar comparaciones | Publicar con hipótesis sin revisar: no recomendado |
| **D-9** | Panel de referencia | `core_v2` | Corregir la v1: implicaría sobrescribir trabajo previo |
| **D-10** | Alcance frente al plan maestro | Dejar pobreza y desigualdad fuera del primer MVP | Incluirlas: requiere series nuevas y un módulo distributivo |

**Para empezar a programar los incrementos 1–5 bastan D-1, D-2 y D-9.** D-3 es necesaria antes de simular 2027+, D-7 antes del backtest y D-8 antes de publicar.

`AGENTS.md` dice que la implementación del motor **no está aprobada**. La fase siguiente necesita tu aprobación explícita y conviene actualizar su sección «Estado actual».

## 2. Dudas metodológicas

1. **PIB potencial histórico y brecha 2025:** no se observan. Se propone `x` = 0 con sensibilidad de −1 a +2 %. Afecta al nivel de partida de precios y deuda.
2. **Calibración y prueba:** varios valores centrales se orientaron con datos hasta 2025. La ventana 2022–2025 solo es una prueba reservada si se reajustan hasta 2019.
3. **EPA y Contabilidad Nacional:** ocupados, horas y productividad usan conceptos distintos.
4. **IAPC y deflactor:** igualarlos es una simplificación fuerte, visible en 2023.
5. **IPC frente a IAPC y paro EPA frente a LFS:** el baseline usa IPC y EPA del INE; el panel, medidas europeas. La interfaz deberá etiquetarlas.
6. **Vintage:** PIB 2024–25 provisional y diferencias fiscales entre IGAE (baseline) y Eurostat. ¿Se congela el vintage del 28-11-2026? Recomendado: sí.
7. **Fechas:** el encargo, los metadatos y el corte documental sitúan el trabajo en noviembre de 2026. Para cada serie debe revisarse la fecha real de publicación antes de usarla como estado inicial.
8. **Programas:** no hay fichas PSOE/PP. Hasta tenerlas solo se pueden ejecutar escenarios etiquetados como definidos por el usuario, **no como «el programa de X»**.

## 3. Datos pendientes, por prioridad

| Prioridad | Dato | Para qué |
|---|---|---|
| P1 (antes de simular 2027+) | Proyección oficial de población por edad y hogares; activos o tasas de actividad | Trayectoria exógena |
| P1 | Observaciones 2026 como originales: PIB real trimestral, paro, IAPC, precios de vivienda | Año puente. Hoy solo hay valores en el baseline, sin fichero original |
| P1 | Programas de ambos partidos y su coste con fuente | Escenarios A y B |
| P1 | Normativa de revalorización de pensiones (BOE); objetivo de inflación (BCE) | Verificar dos reglas supuestas |
| P2 (mejora calibración) | Paro anterior a 2009 en definición compatible; demanda exterior; energía; Euríbor o tipo BCE; vida media de la deuda | Okun, backtest de 2022, tipos |
| P2 | Parque de viviendas, viviendas terminadas, demoliciones y coste de vivienda pública (ministerio competente) | Vivienda y política bloqueada |
| P2 | Literatura sobre multiplicadores, elasticidades y capital público | Sustituir hipótesis H |
| P3 | Gasto en pensiones de la Seguridad Social; renta y desigualdad | Precisión y módulo posterior |

No se han verificado códigos ni URL de estos pendientes. Se han omitido a propósito.

## 4. Riesgos del modelo

| Riesgo | Gravedad | Mitigación |
|---|---|---|
| **El resultado A frente a B lo deciden hipótesis**: multiplicadores y canales de oferta | Muy alta | Variantes de robustez obligatorias (§7.3); etiqueta «depende de supuestos» |
| Instrumentos omitidos que favorecen la representación de un programa | Muy alta | Revisar la cobertura de ambos programas antes de codificarlos y publicar las medidas no representables |
| Deriva de la base durante 20 años, sensible a `g_A`, `u_n`, SFA y pensiones | Alta | Publicar deriva y tornado |
| Deuda explosiva o implausible sin regla fiscal | Alta | Avisos; D-5 |
| Importaciones residuales que ocultan incoherencias | Alta | Bandas y avisos |
| Sobreajuste con muestra corta y periodos excepcionales | Alta | Pocos parámetros, ventana reservada y referencias ingenuas |
| Falsa precisión en la interfaz | Alta | Rangos, redondeo y rótulo «simulado» |
| Vivienda sin stock | Alta en ese bloque | Experimental y sin retroalimentación |
| Rangos interpretados como probabilidades | Media | Advertencia en cada salida |
| Instrumentos en pp de PIB poco comprensibles | Media | Texto explicativo; conversión solo con fuente |

## 5. Estado del repositorio y deuda técnica

- La v1 de P0.2 estaba **incompleta**: el normalizador fallaba, el panel estaba desactualizado y una variable estaba mal etiquetada. Se conserva intacta. `core_v2` es la propuesta de reemplazo. Archivar o eliminar la v1 queda a tu decisión.
- La serie trimestral sigue dependiendo de la salida v1 y no se ha vuelto a auditar.
- `scripts/p0_2_core_descarga.ps1` reescribe originales al ejecutarse. Antes de volver a usarlo debe negarse a sobrescribir, como hace el descargador nuevo.
- Los sidecars IPVA declaran una codificación errónea.
- `data/source_registry.json`, `docs/REGISTRO_FUENTES.md` y `data/raw/README.md` no recogen P0.2.
- Todo el trabajo de P0.1.1 y P0.2 sigue **sin commit**. Conviene revisarlo y hacer uno cuando lo autorices.
- No se ha comprobado si `.opencode/` debe versionarse; no forma parte de esta tarea.

## 6. Propuesta para la fase siguiente (no iniciada)

**P1a — Motor determinista mínimo:** incrementos 1–5 de la especificación §10. Python con biblioteca estándar, dataclasses y `unittest`, sin interfaz ni dependencias.

Salida: reproduce el cierre contable de 2025, pasa identidades, simetría, intercambio y reproducibilidad, y ejecuta 2026–2046 con demografía **marcada como ficticia de prueba** si D-3 sigue pendiente.

**P1b:** seis políticas, retardos y ramas de escenario. **P1c:** backtest y sensibilidad, con D-7 fijada antes. Shocks estocásticos, vivienda e interfaz van después.
