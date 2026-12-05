# Revisión de validación — PIB nominal INE vs Eurostat

**Fase:** P0.1.1.1 — auditoría independiente
**Fecha:** 2026-11-28
**Objeto:** comprobar la afirmación del informe P0.1.1 de que los 107 trimestres comunes de PIB nominal del INE y de Eurostat son idénticos.
**Resultado:** **validación superada** en el objeto auditado, con **una corrección documental obligatoria** en el informe P0.1.1 (el máximo de Eurostat estaba mal identificado).

---

## 1. Resumen

La afirmación central es correcta: **los 107 trimestres comunes son idénticos, sin ninguna diferencia**. La aparente incompatibilidad con los máximos del informe se debe a un error en el propio informe: Eurostat **no** tiene su máximo en 441 029 (2026-T3); su máximo real es **451 268 en 2025-T4**, exactamente el mismo que el del INE. La cifra 441 029 es el **último valor** de la serie, no su máximo.

| Afirmación del informe P0.1.1 | Resultado de la auditoría |
|---|---|
| 107 trimestres comunes idénticos | **Confirmada**: 107/107, diferencia 0 |
| INE: máximo 451 268 en 2025-T4 | **Confirmada** |
| Eurostat: máximo 441 029 en 2026-T3 | **Refutada**: máximo real 451 268 en 2025-T4 |
| INE: cobertura 1995-T1 – 2026-T3 | **Confirmada**: 127 trimestres consecutivos |
| Eurostat: cobertura 2000-T1 – 2026-T3 | **Confirmada**: 107 trimestres consecutivos |

No se ha modificado ningún JSON original, sidecar, script previo ni el informe P0.1.1.

---

## 2. Metodología

### 2.1 Ficheros y lectura

Se auditaron exclusivamente:

- `data/raw/pilot/ine/ine_CNTR6548_pib_nominal_trimestral.json` (14 082 bytes).
- `data/raw/pilot/eurostat/eurostat_namq_10_gdp_ES_B1GQ_CP_MEUR_NSA.json` (8 236 bytes).
- Sus sidecars `.meta.json`.
- `scripts/pilot_validacion.ps1` (inspeccionado, no modificado).
- `docs/INFORME_ADQUISICION_PILOTO.md` (inspeccionado, no modificado).

Los bytes se leyeron en crudo. El INE se decodificó como **ISO-8859-1/Windows-1252**, no como UTF-8, porque su cabecera declara UTF-8 pero el cuerpo no lo es. Eurostat se decodificó como UTF-8.

### 2.2 Fechas del INE

Cada `Fecha` es un epoch en milisegundos. Se convirtió con el huso **`Romance Standard Time` (Europe/Madrid)**, nunca con UTC directo. Para cada registro se construyeron dos claves independientes:

- a partir de la fecha convertida a Madrid: `YYYY-Qn`;
- a partir de `Anyo` y `FK_Periodo` (19 = T1, 20 = T2, 21 = T3, 22 = T4).

Las dos claves coinciden en los 127 registros. También se comprobó que la fecha sea el primer día de un trimestre (día 1; mes 1, 4, 7 u 10).

### 2.3 Fechas de Eurostat

La respuesta es JSON-stat 2.0. Se usó `dimension.time.category.index` para mapear cada índice numérico a su etiqueta canónica `YYYY-Qn`. No se recorrió el objeto `value` por posición del array: se convirtió cada índice en su etiqueta y se construyó un mapa `periodo → valor`.

Se verificó que las seis dimensiones tengan una sola categoría salvo `time`:

| Dimensión | Categoría única |
|---|---|
| `freq` | `Q` (trimestral) |
| `unit` | `CP_MEUR` (precios corrientes, millones de euros) |
| `s_adj` | `NSA` (sin ajuste estacional ni de calendario) |
| `na_item` | `B1GQ` (PIB a precios de mercado) |
| `geo` | `ES` (España) |
| `time` | 107 categorías, 2000-Q1 – 2026-Q3 |

### 2.4 Unión por periodo

La comparación se hizo por **clave canónica**, nunca por posición:

- 107 claves comunes.
- 20 claves solo en el INE (1995-Q1 – 1999-Q4).
- 0 claves solo en Eurostat.

### 2.5 Aritmética

Los valores se convirtieron a `decimal` antes de comparar. No se redondeó antes de calcular. Las diferencias absolutas y relativas se calcularon con precisión decimal:

- diferencia absoluta = `|INE − Eurostat|`;
- diferencia relativa = `|INE − Eurostat| / |Eurostat| × 100`.

### 2.6 Comprobaciones estructurales

- INE: 127 registros; 127 trimestres consecutivos 1995-Q1 – 2026-Q3; 0 duplicados; 0 ausentes; 0 nulos; 0 negativos; 0 marcados como secreto.
- Eurostat: 107 valores; 107 trimestres consecutivos 2000-Q1 – 2026-Q3; 0 duplicados; 0 ausentes; 0 índices sin valor.
- Flags: 11 observaciones del INE con `FK_TipoDato=2` y 11 de Eurostat con `p`; los dos conjuntos son exactamente iguales (2024-Q1 – 2026-Q3).

---

## 3. Periodos comparados

**107 trimestres**, de **2000-Q1** a **2026-Q3**, ambos inclusive.

El INE cubre 20 trimestres adicionales anteriores (1995-Q1 – 1999-Q4) que Eurostat no devuelve con el filtro `sinceTimePeriod=2000-Q1`. Esos 20 trimestres no entran en la comparación.

---

## 4. Resultados

### 4.1 Conteo y diferencias

| Métrica | Resultado |
|---|---|
| Periodos comunes | 107 |
| Coincidencias exactas | **107 de 107** |
| Discrepancias | **0** |
| Diferencia máxima absoluta | **0 M€** |
| Diferencia media absoluta | **0 M€** |
| Diferencia máxima relativa | **0 %** |
| Suma de diferencias absolutas | **0** |

No hay ninguna diferencia que explicar entre las dos series en el periodo común.

### 4.2 Valores seleccionados

| Periodo | INE (M€) | Eurostat (M€) | Dif. abs. | Dif. rel. | `FK_TipoDato` INE | Flag Eurostat |
|---|---:|---:|---:|---:|---|---|
| 2000-Q1 | 153 640 | 153 640 | 0 | 0 | 1 | — |
| 2007-Q4 | 286 203 | 286 203 | 0 | 0 | 1 | — |
| 2012-Q2 | 263 824 | 263 824 | 0 | 0 | 1 | — |
| 2020-Q2 | 252 148 | 252 148 | 0 | 0 | 1 | — |
| 2023-Q4 | 395 551 | 395 551 | 0 | 0 | 1 | — |
| 2025-Q4 | 451 268 | 451 268 | 0 | 0 | 2 | `p` |
| 2026-Q3 | 441 029 | 441 029 | 0 | 0 | 2 | `p` |

La comparación completa de los 107 trimestres está en `data/validation/pib_nominal_ine_vs_eurostat_107_trimestres.csv` (producto derivado, no dato original).

### 4.3 Mínimos y máximos

| Ámbito | Mínimo (M€) | Periodo | Máximo (M€) | Periodo |
|---|---:|---|---:|---|
| INE, serie completa (127) | 109 022 | 1995-Q1 | 451 268 | 2025-Q4 |
| Eurostat, serie completa (107) | 153 640 | 2000-Q1 | **451 268** | **2025-Q4** |
| INE, periodo común (107) | 153 640 | 2000-Q1 | 451 268 | 2025-Q4 |
| Eurostat, periodo común (107) | 153 640 | 2000-Q1 | 451 268 | 2025-Q4 |

**El máximo de Eurostat es 451 268, no 441 029.** El máximo coincide en ambas series, como exige la igualdad 107/107. El mínimo común también coincide (153 640 en 2000-Q1).

### 4.4 Comprobación expresa de 2025-T4 y 2026-T3

| Periodo | INE | Eurostat | Diferencia | Estado INE | Estado Eurostat |
|---|---:|---:|---:|---|---|
| 2025-Q4 | 451 268 | 451 268 | **0** | `FK_TipoDato=2` | `p` |
| 2026-Q3 | 441 029 | 441 029 | **0** | `FK_TipoDato=2` | `p` |

2025-Q4 es, además, el máximo de las dos series. 2026-Q3 es el último valor de las dos series, pero **no** es el máximo de Eurostat.

### 4.5 Flags de provisionalidad

- INE: 11 observaciones con `FK_TipoDato=2`, de 2024-Q1 a 2026-Q3.
- Eurostat: 11 observaciones con `p`, de 2024-Q1 a 2026-Q3.
- Los dos conjuntos son idénticos.

---

## 5. Tabla de discrepancias

### 5.1 Entre las dos series

**Ninguna.** Las 107 diferencias absolutas son cero. No hay discrepancia de valor, unidad, periodo ni flag en el tramo común.

### 5.2 Entre el informe P0.1.1 y los datos originales

| # | Afirmación del informe | Comprobación | Resultado |
|---|---|---|---|
| 1 | «107/107 trimestres idénticos» | Unión por clave canónica; 107 diferencias nulas | **Confirmada** |
| 2 | «INE: máximo 451 268 en 2025-T4» | 451 268 en 2025-Q4 | **Confirmada** |
| 3 | «Eurostat: máximo 441 029 en 2026-T3» | Máximo real 451 268 en 2025-Q4; 441 029 es el último valor (2026-Q3) | **Refutada** |
| 4 | «INE: 1995-T1 – 2026-T3» | 127 trimestres consecutivos | **Confirmada** |
| 5 | «Eurostat: 2000-T1 – 2026-T3» | 107 trimestres consecutivos | **Confirmada** |
| 6 | «Eurostat: mínimo 153 640 en 2000-T1» | 153 640 en 2000-Q1 | **Confirmada** |
| 7 | «96 sin flag + 11 `p`» | 96 sin flag + 11 `p` | **Confirmada** |

### 5.3 Causa del error

El informe P0.1.1 tomó como máximo de Eurostat **el último valor de la serie** (2026-T3 = 441 029) en lugar de calcular el máximo. El script `pilot_validacion.ps1` no calcula el máximo de Eurostat: solo imprime el mínimo y el máximo del INE. Por tanto, el error se introdujo al redactar la tabla del informe, **no en la descarga ni en el script de validación**, y no afecta a los datos.

No se ha corregido el informe P0.1.1 porque la restricción de esta fase prohíbe modificarlo. La corrección consiste en sustituir, en la tabla de la sección 7.1, el valor `441 029 (2026-T3)` por `451 268 (2025-T4)` en la columna de Eurostat.

---

## 6. Hallazgo adicional: hora anómala en el INE (1995-Q4)

Además de la discrepancia anterior, la auditoría detectó una particularidad en el INE que no afecta al periodo común pero sí a cualquier consumidor futuro:

- El registro de **1995-Q4** tiene `Fecha = 812502000000`, que en Europe/Madrid corresponde a **1995-10-01 01:00:00**, no a medianoche.
- Los otros 126 registros sí corresponden a las 00:00:00 locales.
- El trimestre sigue siendo Q4 por tres vías independientes: la fecha (día 1, mes 10), `Anyo = 1995` y `FK_Periodo = 22`. El valor es 122 356 M€.

**Por qué importa:** si se convierte el epoch a UTC de forma ingenua, los **127** registros se desplazan un trimestre, porque la medianoche de Madrid es las 22:00 o 23:00 UTC del día anterior. En 1995-Q4, además, la hora local es 01:00 en lugar de 00:00, aunque el día UTC sigue siendo el anterior. La validación anterior usó Europe/Madrid y no se vio afectada; pero un consumidor que use UTC obtendría una serie desplazada.

**Recomendación:** derivar el periodo de `Anyo` + `FK_Periodo` y usar la fecha de Madrid solo como comprobación, o registrar explícitamente el periodo canónico en la capa de ingesta.

Este hallazgo **no invalida** la comparación de los 107 trimestres: 1995-Q4 queda fuera del periodo común y, para los 107, la conversión a Madrid es uniforme.

---

## 7. Comprobación de hashes SHA-256

| Fichero | Bytes | SHA-256 esperado (sidecar) | SHA-256 calculado | Resultado |
|---|---:|---|---|---|
| `ine_CNTR6548_pib_nominal_trimestral.json` | 14 082 | `d289a98fd48a0c2199031a88657403a6ad26d42f63d3d1c800bd630375d1ae8b` | `d289a98fd48a0c2199031a88657403a6ad26d42f63d3d1c800bd630375d1ae8b` | **Correcto** |
| `eurostat_namq_10_gdp_ES_B1GQ_CP_MEUR_NSA.json` | 8 236 | `f25be11a635590ab792699e78c4687e34dec43fe92ca585975af397c451b526c` | `f25be11a635590ab792699e78c4687e34dec43fe92ca585975af397c451b526c` | **Correcto** |

Los tamaños también coinciden con los sidecars. Los ficheros originales no se han modificado.

---

## 8. Producto derivado

Se creó un único CSV de validación:

```
data/validation/pib_nominal_ine_vs_eurostat_107_trimestres.csv
```

- 107 filas, 2000-Q1 – 2026-Q3.
- Columnas: periodo, valor INE, valor Eurostat, diferencia absoluta, diferencia relativa, `FK_TipoDato` del INE, flag de Eurostat.
- **Es un producto de validación, no un dato original del INE ni de Eurostat.**
- Generado por `scripts/audit_pib_cruzada.ps1`, que solo lee los originales.
- SHA-256 del CSV: `4b9a3c066af6b3eac0c43cfffabde914c0155f78e2f7cafa3c7621ece93e6ae8`.
- La suma de los valores del periodo común es 29 886 035 M€ en ambas series (suma de control, sin significado económico).

---

## 9. Conclusión

**Validación superada** en el objeto auditado: la afirmación de que los 107 trimestres comunes son idénticos es correcta, con diferencia máxima, media y relativa iguales a cero.

La inconsistencia detectada era real, pero no estaba en los datos ni en la comparación: estaba en **una afirmación descriptiva del informe P0.1.1**. El máximo de Eurostat es 451 268 (2025-T4), no 441 029 (2026-T3). Corregida esa cifra, las tres proposiciones del informe son compatibles:

1. INE cubre 1995-T1 – 2026-T3 y su máximo es 451 268 en 2025-T4. ✔
2. Eurostat cubre 2000-T1 – 2026-T3 y su máximo es 451 268 en 2025-T4. ✔ (corregido)
3. Los 107 trimestres comunes son idénticos. ✔

**Salvedad obligatoria:** el informe P0.1.1 contiene todavía el valor erróneo en su tabla de mínimos y máximos. Debe corregirse en una fase autorizada. Esta auditoría no lo ha modificado. **El informe, tal como está, no debe aceptarse sin esa corrección**, aunque la igualdad de las series quede validada.

---

## 10. Limitaciones

- Solo se auditó el PIB nominal trimestral. No se revisaron la deuda, el empleo ni el resto de series.
- Se auditó una única vintage (2026-11-27). No se analizan revisiones posteriores.
- La coincidencia exacta indica consistencia de difusión: Eurostat armoniza y redistribuye datos de cuentas nacionales. No es una medición independiente del PIB ni valida la metodología subyacente.
- La anomalía horaria de 1995-Q4 no está explicada por los metadatos del INE; se documenta como observación, no se corrige.
- No se ha verificado la exactitud económica del PIB: solo la consistencia entre las dos fuentes y la integridad de los ficheros.

---

*Fin de la revisión. No se ha modificado ningún fichero original, sidecar, script previo ni el informe P0.1.1. No se ha avanzado a la siguiente fase.*
