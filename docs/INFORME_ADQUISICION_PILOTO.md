# Informe de adquisición — Piloto P0.1.1

**Fecha:** 2026-11-27
**Estado:** completado; pendiente de revisión y de autorización para actualizar documentación de estado
**Alcance:** acceso directo a las APIs oficiales del INE, Banco de España y Eurostat; descarga de series de PIB nominal y deuda PDE; verificación de integridad, unidades, fechas y comparabilidad. Sin limpieza, sin agregación, sin motor de simulación y sin interfaz.

---

## 1. Resumen ejecutivo

Se realizaron **8 descargas** directas, todas con **HTTP 200** y **sin redirecciones**:

- **5 recursos de datos**: PIB nominal trimestral del INE, deuda PDE anual y trimestral del Banco de España, y las dos series equivalentes de Eurostat (PIB y deuda).
- **3 recursos de soporte del INE**: metadatos de la tabla 67823 y catálogos oficiales de unidades y escalas, necesarios para interpretar la serie sin inferir unidades.

Resultados principales:

| Comprobación | Resultado |
|---|---|
| PIB nominal INE vs Eurostat | **107/107 trimestres idénticos** (2000-T1 a 2026-T3), diferencia máxima 0 M€ |
| Deuda PDE BdE vs Eurostat | **26/26 años comparables** (2000–2025), diferencia máxima 0,5 M€ por redondeo |
| Coherencia interna BdE (trimestral vs anual) | **31/31 cierres anuales**, desviación relativa máxima 0,000000 % |
| Duplicados, nulos y valores negativos | 0 en todas las series |
| Integridad SHA-256 | 8/8 ficheros verificados contra su sidecar |

No se ha modificado ningún documento de baseline, diccionario ni registro de fuentes. No se ha instalado ninguna dependencia. No se ha construido ninguna infraestructura.

**Conclusión:** las tres APIs son accesibles y utilizables para adquisición reproducible. La comparabilidad PIB–PIB y deuda–deuda es alta, pero **la coincidencia no demuestra identidad metodológica ni valida el dato subyacente**: en el caso del PIB, Eurostat redistribuye el dato del INE; en el de la deuda, ambos organismos aplican el mismo concepto PDE del SEC 2010. La coincidencia de los 107 trimestres de PIB se auditó de forma independiente en [`REVISION_VALIDACION_PIB.md`](REVISION_VALIDACION_PIB.md); el resultado confirma la igualdad, pero no convierte las dos fuentes en mediciones independientes.

---

## 2. Alcance y reglas aplicadas

Se respetaron las restricciones del encargo:

- Solo endpoints oficiales de INE, Banco de España y Eurostat.
- Ningún código, identificador ni parámetro inventado: todos los códigos se localizaron en catálogos o metadatos oficiales.
- Ningún valor ausente sustituido por cero, interpolación o estimación.
- Ningún fichero original transformado, reempaquetado ni convertido.
- Ninguna fuente no oficial, ninguna descarga masiva, ninguna compilación de software.
- Los errores se registraron tal cual; no se sustituyeron por vías alternativas no oficiales.

Los indicadores se eligieron del diccionario existente:

- `gdp_nominal` — PIB a precios de mercado, precios corrientes, millones EUR, frecuencia trimestral.
- `general_government_debt_pde_nominal` — deuda bruta consolidada PDE a valor nominal, millones EUR, stock.

No se abordaron en este piloto el empleo ni la población. El PIB se eligió porque permite comparar INE y Eurostat con la **misma frecuencia y unidad**, evitando una comparación anual/trimestral engañosa.

---

## 3. Conectividad

### 3.1 Resolución DNS y HTTPS

Comprobación directa desde el entorno de trabajo:

| Host | Dirección A | HTTPS | HTTP | `Content-Type` | Redirección |
|---|---|---|---|---|---|
| `www.ine.es` | 195.254.149.30 | Correcto | 200 | `text/html` | No |
| `servicios.ine.es` | 195.254.149.35 | Correcto | 200 | `application/json;charset=UTF-8` | No |
| `www.bde.es` | 77.73.203.21 | Correcto | 200 | `text/html; charset=UTF-8` | No |
| `app.bde.es` | 77.73.203.24 | Correcto | 200 | `application/json;charset=UTF-8` | No |
| `ec.europa.eu` (raíz) | 147.67.34.30, 147.67.210.30 | Correcto | 200 | `text/html;charset=UTF-8` | No |
| `ec.europa.eu/eurostat/api/...` | 147.67.34.30, 147.67.210.30 | Correcto | 200 | `application/json` | No |

La resolución DNS y el handshake TLS funcionan en los tres organismos. Las páginas de documentación consultadas durante la localización también respondieron 200 sin redirección.

### 3.2 Distinción entre documentación y API

No se confundió una página accesible con una API operativa. La prueba de que la API funciona es que devolvió **contenido estadístico real**, no HTML de cortesía:

- INE devolvió un objeto con `COD`, `Nombre`, `FK_Unidad`, `FK_Escala` y 127 elementos en `Data`, cada uno con `Fecha` y `Valor`.
- BdE devolvió un array con `fechas`, `valores`, `simbolo` y un bloque `informacion` con nombre, unidades y número de observaciones.
- Eurostat devolvió JSON-stat 2.0 con `dimension`, `value`, `status` y `updated`.

También se verificó el código HTTP de las peticiones exactas de descarga: **200 en las ocho**.

---

## 4. Series adquiridas

| Indicador | Organismo | Código oficial | Frecuencia | Unidad | Cobertura obtenida | Obs. | Estado |
|---|---|---|---|---|---|---|---|
| `gdp_nominal` | INE | `CNTR6548` (tabla 67823, operación 237) | Trimestral | Millones EUR, precios corrientes, NSA | 1995-T1 – 2026-T3 | 127 | 116 definitivas + 11 con `FK_TipoDato=2` |
| `gdp_nominal` (contraste) | Eurostat | `namq_10_gdp` (`B1GQ`, `CP_MEUR`, `NSA`, `ES`) | Trimestral | Millones EUR, precios corrientes | 2000-T1 – 2026-T3 | 107 | 96 sin flag + 11 `p` (provisional) |
| `general_government_debt_pde_nominal` | Banco de España | `DANPDE2010_P00000_PS_APU` | Anual | Millones EUR | 1995–2025 | 31 | Sin flag por observación; catálogo: FINAL |
| `general_government_debt_pde_nominal` (stock trimestral) | Banco de España | `DTNPDE2010_P00000_PS_APU` | Trimestral | Millones EUR | 1994-T4 – 2026-T2 | 127 | Sin flag por observación; catálogo: FINAL |
| `general_government_debt_pde_nominal` (contraste) | Eurostat | `gov_10dd_edpt1` (`GD`, `S13`, `MIO_EUR`, `ES`) | Anual | Millones EUR | 2000–2025 | 26 | Sin flags en la respuesta |

### 4.1 Por qué estas series

- **PIB**: `CNTR6548` es la serie de PIB a precios de mercado, dato base, precios corrientes y datos no ajustados de estacionalidad y calendario. Eurostat `namq_10_gdp` con `na_item=B1GQ`, `unit=CP_MEUR` y `s_adj=NSA` es el equivalente conceptual directo. Misma frecuencia, misma unidad, mismo periodo.
- **Deuda**: `DANPDE2010_P00000_PS_APU` es la deuda PDE total de las AAPP según SEC 2010, en millones. `DTNPDE2010_P00000_PS_APU` añade el stock trimestral del mismo concepto. Eurostat `gov_10dd_edpt1` con `na_item=GD` y `sector=S13` es la deuda bruta consolidada de las AAPP en millones.
- **Códigos no inferidos**: `CNTR6548` procede de la tabla 67823 devuelta por la propia API; los códigos del BdE se localizaron en el catálogo oficial `catalogo_be.csv` publicado por el banco (consultado en línea, **no archivado** en este piloto); los códigos de Eurostat son los identificadores públicos del dataset.

---

## 5. Peticiones exactas y ficheros

### 5.1 INE

```
https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/CNTR6548?nult=200
https://servicios.ine.es/wstempus/js/ES/SERIES_TABLA/67823
https://servicios.ine.es/wstempus/js/ES/UNIDADES
https://servicios.ine.es/wstempus/js/ES/ESCALAS
```

Ficheros: `ine_CNTR6548_pib_nominal_trimestral.json`, `ine_tabla_67823_metadatos_series.json`, `ine_catalogo_unidades.json`, `ine_catalogo_escalas.json`.

`nult=200` es necesario para obtener la serie completa. La API no ofrece un filtro por año utilizable en este endpoint.

### 5.2 Banco de España

```
https://app.bde.es/bierest/resources/srdatosapp/listaSeries?idioma=es&series=DANPDE2010_P00000_PS_APU&rango=MAX
https://app.bde.es/bierest/resources/srdatosapp/listaSeries?idioma=es&series=DTNPDE2010_P00000_PS_APU&rango=MAX
```

Ficheros: `bde_DANPDE2010_P00000_PS_APU_deuda_pde_anual.json`, `bde_DTNPDE2010_P00000_PS_APU_deuda_pde_trimestral.json`.

`rango=MAX` devuelve la historia disponible. La respuesta incluye el bloque `informacion` con la definición y las unidades declaradas por el propio banco.

### 5.3 Eurostat

```
https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/namq_10_gdp?format=JSON&lang=EN&geo=ES&na_item=B1GQ&unit=CP_MEUR&s_adj=NSA&sinceTimePeriod=2000-Q1
https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10dd_edpt1?format=JSON&lang=EN&geo=ES&na_item=GD&unit=MIO_EUR&sector=S13&sinceTimePeriod=2000
```

Ficheros: `eurostat_namq_10_gdp_ES_B1GQ_CP_MEUR_NSA.json`, `eurostat_gov_10dd_edpt1_ES_S13_GD_MIO_EUR.json`.

`sinceTimePeriod=2000-Q1` y `sinceTimePeriod=2000` aplican el inicio de comparación solicitado. No se recortó la respuesta a mano.

---

## 6. Metadatos, integridad y hashes

Cada fichero tiene un sidecar `<fichero>.meta.json` con organismo, indicador, código, URL exacta, URL final, redirecciones, fecha y hora UTC, latencia, código HTTP, `Content-Type`, `Content-Encoding`, `Last-Modified`, `ETag`, tamaño, SHA-256, frecuencia, unidad, estado, primera y última observación, número de observaciones y codificación real. Los sidecars del BdE conservan además el bloque `informacion` con la definición y las unidades; los de Eurostat, la fecha `updated` y los flags de estado.

| Fichero | Bytes | `Content-Type` | Codificación real | SHA-256 |
|---|---:|---|---|---|
| `ine/ine_CNTR6548_pib_nominal_trimestral.json` | 14 082 | `application/json;charset=UTF-8` | ISO-8859-1 / Windows-1252 | `d289a98fd48a0c2199031a88657403a6ad26d42f63d3d1c800bd630375d1ae8b` |
| `ine/ine_tabla_67823_metadatos_series.json` | 77 135 | `application/json;charset=UTF-8` | ISO-8859-1 / Windows-1252 | `aa77d6e5d7f8f9f1a823adb3a40f95ee1ba357319b41dbbf0aa1b5dfee1a7e0c` |
| `ine/ine_catalogo_unidades.json` | 19 819 | `application/json;charset=UTF-8` | UTF-8 | `ae6988892bad98952e75c5c959d95ffba74030687ebd1acbd501881235cb06a4` |
| `ine/ine_catalogo_escalas.json` | 2 757 | `application/json;charset=UTF-8` | UTF-8 | `e7e560879f7c220c210f6055f12832d4ae3e7dab8e37c126377c168074beb830` |
| `bde/bde_DANPDE2010_P00000_PS_APU_deuda_pde_anual.json` | 2 782 | `application/json;charset=UTF-8` | UTF-8 | `1616bc2eda2ff6e1b8dcd6c64d810b0bbfe26417a11b9cefef89aec3c65c6bcc` |
| `bde/bde_DTNPDE2010_P00000_PS_APU_deuda_pde_trimestral.json` | 7 010 | `application/json;charset=UTF-8` | UTF-8 | `16d6b221c8021d63aedebc33b17a9507c5b8aef3e6ba53c31c4e57db203a353a` |
| `eurostat/eurostat_namq_10_gdp_ES_B1GQ_CP_MEUR_NSA.json` | 8 236 | `application/json` | UTF-8 | `f25be11a635590ab792699e78c4687e34dec43fe92ca585975af397c451b526c` |
| `eurostat/eurostat_gov_10dd_edpt1_ES_S13_GD_MIO_EUR.json` | 3 684 | `application/json` | UTF-8 | `33c429faf146ca392cd31d311c9a757c82265f8e37b675e91935475f32e015bf` |

Verificación: `scripts/pilot_validacion.ps1` recalcula el SHA-256 y el tamaño de los 8 ficheros contra los sidecars. Resultado: **8/8 correctos**.

La descarga completa se ejecutó dos veces para comprobar estabilidad. Los hashes fueron idénticos entre ejecuciones. Esto no garantiza estabilidad futura: los organismos revisan series y cambian el contenido sin cambiar la URL.

### 6.1 Fechas de descarga y actualización en origen

- Descarga: `2026-11-27T18:00:53Z` – `2026-11-27T18:00:54Z`.
- Eurostat `namq_10_gdp`: `updated = 2026-11-25T23:00:00+0100`.
- Eurostat `gov_10dd_edpt1`: `updated = 2026-10-21T11:00:00+0200`.
- INE y BdE no devolvieron una fecha de actualización de la serie en el cuerpo. El INE sí envía `Last-Modified`, pero coincide con el instante de la petición (`Fri, 27 Nov 2026 18:00:52 GMT`), por lo que **no identifica una vintage**; el `ETag` también parece dinámico.

---

## 7. Validación

### 7.1 Integridad de las series

| Comprobación | INE PIB | Eurostat PIB | BdE deuda anual | BdE deuda trimestral | Eurostat deuda |
|---|---|---|---|---|---|
| Observaciones | 127 | 107 | 31 | 127 | 26 |
| Periodos duplicados | 0 | 0 | 0 | 0 | 0 |
| Valores nulos | 0 | 0 | 0 | 0 | 0 |
| Valores negativos | 0 | 0 | 0 | 0 | 0 |
| Marcados como secreto | 0 | — | — | — | — |
| Flags de estado | `FK_TipoDato` 1 y 2 | `p` = 11 | Ninguno | Ninguno | Ninguno |
| Mínimo | 109 022 (1995-T1) | 153 640 (2000-T1) | 283 457 (1995) | 249 508 (1994-T4) | 374 557,2 (2000) |
| Máximo | 451 268 (2025-T4) | 451 268 (2025-T4) | 1 698 355 (2025) | 1 762 936 (2026-T2) | 1 698 354,8 (2025) |

> **Corrección tras la auditoría P0.1.1.1 (2026-11-28).** La versión original de este informe indicaba como máximo de Eurostat 441 029 M€ en 2026-T3. Era incorrecto: 441 029 M€ es el **último valor** de la serie (2026-T3), no su máximo. El máximo real es **451 268 M€ en 2025-T4**, idéntico al del INE. La corrección se basa en [`REVISION_VALIDACION_PIB.md`](REVISION_VALIDACION_PIB.md), donde se verifican los 107 trimestres comunes con diferencia cero. Esa coincidencia refleja que Eurostat armoniza y redistribuye datos del INE: **no constituye una validación estadística independiente** del PIB.

### 7.2 Interpretación de fechas

- **INE**: `Fecha` es epoch en milisegundos. El instante es medianoche en **Europe/Madrid** del primer día del trimestre. Si se convierte a UTC de forma ingenua, `1995-01-01` se convierte en `1994-12-31` y el trimestre aparente cambia. La validación convierte con el huso `Romance Standard Time` y obtiene 1995-T1. Este detalle fue la causa de un falso desajuste detectado y corregido durante el piloto.
- **BdE anual**: `fechaInicio = 2025-01-01` representa el año 2025.
- **BdE trimestral**: la fecha es el **primer día del trimestre cuyo cierre mide el stock**. `2025-10-01` = deuda a 31-12-2025. Se verificó que coincide exactamente con la serie anual de 2025.
- **Eurostat**: periodos etiquetados `2000-Q1` … `2026-Q3` y `2000` … `2025`. No requieren conversión.

### 7.3 Unidades

- **INE**: la serie declara `FK_Unidad=7` y `FK_Escala=13`. Los catálogos oficiales descargados confirman que `7 = Euros` y que `13 = Millones`, factor `1E6`. La unidad efectiva es **millones de euros**, no euros ni miles.
- **BdE**: los metadatos de la API declaran «Millones de euros» y el campo `simbolo` de la serie es `M  EUR` (anual) y `M&euro;` (trimestral). Las observaciones (1 762 936 en 2026-T2) solo son coherentes con millones.
- **Eurostat**: `CP_MEUR` y `MIO_EUR` significan **million euro**. No hay ambigüedad.

No se detectó confusión entre porcentajes, índices, euros y millones en las series descargadas. Las tasas del INE (`FK_Unidad=135`) existen en la tabla 67823, pero **no se descargaron** ni se mezclaron con los niveles.

### 7.4 Estado provisional/definitivo

- **INE**: 116 observaciones con `FK_TipoDato=1` y 11 con `FK_TipoDato=2`. Las 11 con valor 2 son exactamente 2024-T1 a 2026-T3, las mismas que Eurostat marca con `p`. La correspondencia es perfecta, pero **la API del INE no publica el catálogo de `FK_TipoDato`**: la lectura de 2 como «provisional» es una inferencia documentada, no una declaración oficial recuperada.
- **Eurostat**: el campo `status` solo aparece en las 11 posiciones provisionales. El resto no lleva flag.
- **BdE**: la respuesta JSON no incluye flag por observación. El catálogo oficial de series declara la serie como FINAL. No se dispone de una marca de provisionalidad por observación en el recurso descargado.

### 7.5 Duplicados y ausencias

No hay duplicados de periodo ni valores nulos en ninguna de las cinco series. Tampoco hay huecos intermedios: INE y Eurostat PIB son trimestres consecutivos; BdE trimestral es consecutivo; las series anuales son años consecutivos. La única diferencia de cobertura es el inicio: INE y BdE comienzan en 1995 (BdE trimestral en 1994-T4), mientras que Eurostat se solicitó desde 2000 para alinear la comparación.

---

## 8. Comparación entre organismos

### 8.1 PIB nominal: INE `CNTR6548` vs Eurostat `namq_10_gdp`

| Dimensión | INE | Eurostat | ¿Equivalente? |
|---|---|---|---|
| Concepto | PIB a precios de mercado, dato base | `B1GQ`, PIB a precios de mercado | Sí |
| Precios | Corrientes | `CP_MEUR` (corrientes) | Sí |
| Ajuste estacional | No ajustado | `NSA` | Sí |
| Frecuencia | Trimestral | Trimestral | Sí |
| Unidad | Millones EUR | Millones EUR | Sí |
| Cobertura | 1995-T1 – 2026-T3 | 2000-T1 – 2026-T3 | Comparables desde 2000 |
| Estado | `FK_TipoDato` 1/2 | flags `p` | Coincidentes en las 11 provisionales |

**Resultado:** 107 trimestres comunes, **107 coincidencias exactas**, diferencia máxima 0 M€ y diferencia media 0 M€.

**Lectura correcta:** Eurostat armoniza y redistribuye las cuentas nacionales transmitidas por los Estados miembros. La coincidencia exacta demuestra **consistencia de difusión**, no una validación independiente del PIB. No debe presentarse como dos mediciones independientes del mismo fenómeno.

### 8.2 Deuda PDE: BdE vs Eurostat `gov_10dd_edpt1`

| Dimensión | BdE | Eurostat | ¿Equivalente? |
|---|---|---|---|
| Concepto | Deuda PDE, total AAPP | `GD`, deuda bruta consolidada, `S13` | Sí, mismo concepto PDE |
| Metodología | PDE / SEC 2010 | PDE / SEC 2010 | Sí |
| Frecuencia | Anual (y trimestral complementaria) | Anual | Sí para la anual |
| Unidad | Millones EUR | Millones EUR | Sí |
| Cobertura | 1995–2025 | 2000–2025 | Comparables desde 2000 |
| Decimales | 0 | 1 | Diferencia de precisión |

**Resultado:** 26 años comunes (2000–2025), diferencia máxima absoluta **0,5 M€**, diferencia media absoluta **0,22 M€**. Ejemplos:

| Año | BdE | Eurostat | Diferencia |
|---|---:|---:|---:|
| 2000 | 374 557 | 374 557,2 | −0,2 |
| 2007 | 384 662 | 384 662,0 | 0,0 |
| 2012 | 927 813 | 927 813,3 | −0,3 |
| 2020 | 1 346 916 | 1 346 916,4 | −0,4 |
| 2025 | 1 698 355 | 1 698 354,8 | +0,2 |

Las diferencias son compatibles con el redondeo del BdE a millones enteros. No se observa una discrepancia conceptual.

**Lectura correcta:** la coincidencia es consistente con que ambos publican el mismo agregado PDE, pero el piloto no recuperó las notas metodológicas completas de Eurostat (los endpoints SDMX de estructura fallaron). No se afirma identidad más allá de lo que muestran los datos y los metadatos disponibles.

### 8.3 Coherencia interna del BdE

La serie trimestral y la anual comparten unidad y concepto. Se compararon los 31 cierres anuales (observación trimestral con fecha `01-10`, que representa el stock a 31-12):

- 31/31 comparaciones.
- Desviación relativa máxima: **0,000000 %**.
- Ejemplo 2025: trimestral `2025-10-01` = 1 698 355; anual 2025 = 1 698 355.

Esto confirma dos cosas: la convención de fechas del BdE y que la unidad de la serie trimestral es millones (no miles), a pesar de la discrepancia del catálogo CSV.

### 8.4 Lo que no se puede concluir

- No se puede afirmar que una serie sea «más correcta» que la otra.
- No se puede inferir causalidad ni efecto de políticas a partir de la evolución 1995–2026.
- No se puede tratar la deuda de 2025 como definitiva solo porque Eurostat no la marque con flag: el dato está sujeto al procedimiento de déficit excesivo (PDE) y puede revisarse.
- No se puede construir todavía el ratio deuda/PIB con estos ficheros sin decidir antes la regla de alineación temporal (stock de cierre de trimestre vs flujo trimestral) y la vintage de cada serie.

---

## 9. Discrepancias y limitaciones detectadas

1. **BdE — conflicto de unidad en el catálogo CSV.** `catalogo_be.csv` declara exponente 3 («Miles de euros») para `DTNPDE2010_P00000_PS_APU`, mientras que los metadatos de la API declaran «Millones de euros». Las observaciones (1 762 936 en 2026-T2) y la coincidencia exacta con la serie anual confirman **millones**. Se documenta la discrepancia; no se corrige el catálogo ni el dato.
2. **INE — codificación declarada incorrecta.** La cabecera dice UTF-8, pero el cuerpo es ISO-8859-1/Windows-1252. Un consumidor que confíe en la cabecera obtendrá texto corrupto. Se conserva el byte original y se registra la codificación real en el sidecar.
3. **INE — `FK_TipoDato` sin catálogo público.** La interpretación 1 = definitivo, 2 = provisional se apoya en la coincidencia exacta con los flags de Eurostat, no en una lista oficial recuperada. Debe tratarse como hipótesis documentada.
4. **INE — parámetro `nult` obligatorio.** Sin `nult` o con `nult=0`, `DATOS_SERIE` devuelve 404. `nult=200` funcionó para la serie completa; es un valor suficientemente amplio, no un parámetro documentado como «todo».
5. **Eurostat — estructura SDMX no disponible.** `sdmx/2.1/datastructure/ESTAT/DSD_namq_10_gdp` devolvió 404 (con y sin barra final) y `sdmx/2.1/dataflow/ESTAT/namq_10_gdp` devolvió 400. El metadato archivado es el que incorpora el JSON-stat, no el DSD completo.
6. **BdE — orden descendente.** Los arrays del BdE vienen del más reciente al más antiguo. Un consumidor que asuma orden ascendente (como en INE y Eurostat) invertirá la serie.
7. **BdE — fecha de stock.** La fecha trimestral no es el fin del trimestre, sino su primer día. Es una convención del productor, no un error; se documenta y se verifica contra la anual.
8. **Cobertura desigual.** Eurostat se solicitó desde 2000; INE y BdE conservan historia desde 1995 (1994-T4 en el trimestral). La comparación se limita al tramo común.
9. **Vintage.** Los hashes identifican la versión descargada el 2026-11-27. No se ha descargado una segunda vintage para medir revisiones.
10. **Licencia y condiciones de uso.** No se registraron en los sidecars. Es un campo pendiente para el registro de fuentes; no se inventó.
11. **BdE — `Content-Encoding: gzip`.** El cliente descomprimió el transporte. El fichero guardado es el JSON descomprimido, que es el contenido útil; el hash no corresponde al cuerpo gzip de la red.
12. **Catálogo del BdE no archivado.** El `catalogo_be.csv` que permitió localizar los códigos y detectar el conflicto de exponente se consultó en línea pero no se guardó en `data/raw/pilot/`. La afirmación sobre el exponente 3 depende de ese recurso externo; conviene archivarlo en una próxima iteración para que la discrepancia sea verificable sin conexión.

---

## 10. Errores y endpoints descartados

Se registran para evitar que se repitan y para dejar constancia de que no se inventó una vía alternativa:

| Petición | Resultado | Lectura |
|---|---|---|
| `INE /wstempus/js/ES/TABLAS_OPERACION/CNTR` | HTTP 500 | El identificador de operación textual no es aceptado; hay que usar el id numérico (237) |
| `INE /wstempus/js/ES/TABLA/67823` | Respuesta con mensaje «La operación indicada no existe (TABLA)» | Endpoint inadecuado para esta consulta |
| `INE DATOS_SERIE/CNTR6548` sin `nult` o con `nult=0` | HTTP 404 | `nult` es obligatorio |
| `INE DATOS_SERIE/CNTR6548?date=2000` | HTTP 500 | El filtro por año no está soportado en este endpoint |
| `Eurostat sdmx/2.1/datastructure/ESTAT/DSD_namq_10_gdp` | HTTP 404 | Estructura no publicada en esa ruta |
| `Eurostat sdmx/2.1/dataflow/ESTAT/namq_10_gdp` | HTTP 400 | Petición no aceptada |
| `BdE listaSeries?...&ultimos=1` | HTTP 400 | Parámetro no admitido; se usó `rango=MAX` |

Ninguno de estos errores afectó a la descarga final: las ocho peticiones válidas devolvieron 200.

---

## 11. Incidencias de documentación (no corregidas)

No se modificó ningún documento fuera de `data/raw/pilot/` y `docs/INFORME_ADQUISICION_PILOTO.md`.

1. **`data/raw/README.md` está desactualizado.** Afirma que hay **0 ficheros** y que el DNS no resuelve. Ambas cosas son falsas tras este piloto: hay 8 descargas y el DNS resuelve. **No se editó** porque el encargo prohíbe modificar documentación de estado sin autorización. La corrección propuesta es sustituir la sección «Estado P0.1» por el estado real y remitir al piloto.
2. **`data/source_registry.json` mantiene estados obsoletos.** Varias fuentes figuran como `resource_verified; observations_not_downloaded`. Tras el piloto, al menos las series utilizadas tienen observaciones descargadas y verificadas. **No se editó** el registro.
3. **`docs/REGISTRO_FUENTES.md`** describe la exportación de Eurostat como «pendiente». Sigue siendo cierto para la exportación completa, pero no para las dos series del piloto. No se editó.

Estas tres actualizaciones requieren autorización explícita y deben hacerse en una fase separada, con revisión de los campos de trazabilidad.

---

## 12. Recomendaciones (propuestas, no ejecutadas)

1. **Autorizar la actualización de estado** de `data/raw/README.md`, `data/source_registry.json` y `docs/REGISTRO_FUENTES.md`, limitada a reflejar las descargas verificadas. Sin cambiar definiciones ni añadir fuentes.
2. **Fijar una política de provisionalidad**: conservar el flag por observación, no sobrescribir una vintage definitiva con una provisional y almacenar siempre la fecha de descarga.
3. **Añadir una validación automática de unidades** que cruce `FK_Unidad`/`FK_Escala` del INE, la unidad declarada por el BdE y la unidad del dataset de Eurostat antes de cargar cualquier serie.
4. **Normalizar fechas en la capa de ingesta**, no en `data/raw/`: convertir el epoch del INE con `Europe/Madrid` y registrar para el BdE tanto el periodo como la fecha de cierre del stock.
5. **Reintentar la estructura SDMX de Eurostat** en otra fase y, si sigue sin estar disponible, documentar la limitación en la ficha de la fuente.
6. **Ampliar el piloto, con autorización**, a empleo/población (INE vs Eurostat LFS) y a déficit (`B.9`) para cubrir los indicadores P0 que aún no tienen observaciones descargadas.
7. **Registrar licencia y condiciones de uso** de cada organismo en el registro de fuentes.
8. **No construir todavía el motor ni la interfaz.** Este piloto solo demuestra que la adquisición es viable; no valida el modelo.

---

## 13. Reproducibilidad

```powershell
# Descarga (sobrescribe ficheros y regenera sidecars + manifest.json)
powershell -ExecutionPolicy Bypass -File scripts\pilot_descarga.ps1

# Validación (solo lectura)
powershell -ExecutionPolicy Bypass -File scripts\pilot_validacion.ps1
```

- No hay semillas aleatorias: no se ejecutó ningún modelo estocástico.
- La reproducibilidad es **de procedimiento**, no de contenido: repetir la descarga en otra fecha puede devolver una revisión distinta y, por tanto, otro SHA-256.
- Los hashes de este informe corresponden a la vintage del **2026-11-27**.
- Los scripts no transforman datos. Cualquier cálculo posterior debe vivir fuera de `data/raw/`.

---

## Anexo A — Hashes completos

```
d289a98fd48a0c2199031a88657403a6ad26d42f63d3d1c800bd630375d1ae8b  ine/ine_CNTR6548_pib_nominal_trimestral.json
aa77d6e5d7f8f9f1a823adb3a40f95ee1ba357319b41dbbf0aa1b5dfee1a7e0c  ine/ine_tabla_67823_metadatos_series.json
ae6988892bad98952e75c5c959d95ffba74030687ebd1acbd501881235cb06a4  ine/ine_catalogo_unidades.json
e7e560879f7c220c210f6055f12832d4ae3e7dab8e37c126377c168074beb830  ine/ine_catalogo_escalas.json
1616bc2eda2ff6e1b8dcd6c64d810b0bbfe26417a11b9cefef89aec3c65c6bcc  bde/bde_DANPDE2010_P00000_PS_APU_deuda_pde_anual.json
16d6b221c8021d63aedebc33b17a9507c5b8aef3e6ba53c31c4e57db203a353a  bde/bde_DTNPDE2010_P00000_PS_APU_deuda_pde_trimestral.json
f25be11a635590ab792699e78c4687e34dec43fe92ca585975af397c451b526c  eurostat/eurostat_namq_10_gdp_ES_B1GQ_CP_MEUR_NSA.json
33c429faf146ca392cd31d311c9a757c82265f8e37b675e91935475f32e015bf  eurostat/eurostat_gov_10dd_edpt1_ES_S13_GD_MIO_EUR.json
```

## Anexo B — Correspondencia con el diccionario de indicadores

| Indicador del diccionario | Fuente del piloto | Estado |
|---|---|---|
| `gdp_nominal` | INE `CNTR6548` | Observaciones descargadas y verificadas |
| `gdp_nominal` (contraste) | Eurostat `namq_10_gdp` | Observaciones descargadas y verificadas |
| `general_government_debt_pde_nominal` | BdE `DANPDE2010_P00000_PS_APU` y `DTNPDE2010_P00000_PS_APU` | Observaciones descargadas y verificadas |
| `general_government_debt_pde_nominal` (contraste) | Eurostat `gov_10dd_edpt1` | Observaciones descargadas y verificadas |
| `general_government_debt_pde_gdp` | — | **No calculado**: requiere decidir alineación stock/flujo y vintage |
| `gdp_real`, `gdp_deflator`, `gdp_per_capita_nominal` | — | Fuera del alcance de este piloto |

---

*Fin del informe. No se ha ejecutado ninguna acción posterior a la escritura de este documento y del README del piloto.*
