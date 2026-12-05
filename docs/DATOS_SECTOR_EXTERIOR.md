# Datos del sector exterior (`exterior_v1`)

Adquisición del 28-11-2026. Anual, España, 2000–2025. Desde la Fase 2.2 el motor usa `XMKT` y las series BCE `H03` `NRD0` y `NRC0` mediante `exterior_model_v1` (ver `FASE_2_2_SECTOR_EXTERIOR.md`). Las demás no se usan.

| Qué | Dónde |
|---|---|
| Originales (9 ficheros: 3 de datos y 6 de soporte), con URL, fecha de descarga y SHA-256 | `data/raw/exterior/` y su `manifest.json` |
| Observaciones normalizadas, una fila por serie y año | `data/processed/exterior_v1/series_long.csv` |
| Ficha de cada serie y notas de método | `data/processed/exterior_v1/catalog.json` |
| Controles de calidad | `data/processed/exterior_v1/diagnostico.json` |
| Descarga y normalización | `scripts/exterior_descarga.py`, `scripts/exterior_normaliza.py` |

Cada valor se copia como texto del original. No hay redondeos, cambios de base, empalmes ni relleno de huecos. Las cifras derivadas de este documento y de `diagnostico.json` son solo controles.

Se usa frecuencia anual porque el modelo es anual y las fuentes publican la serie anual. La trimestral no aportaba una ventaja clara.

## 1. Series adquiridas

66 series, 1.716 observaciones. Todas tienen los 26 años.

### Demanda exterior: OCDE, Economic Outlook 119

| Código | Contenido | Unidad |
|---|---|---|
| `XMKT` | Mercado de exportación de España, bienes y servicios | USD en volumen, año de referencia 2021 |
| `XPERF` | Rendimiento exportador: `XGSVD / XMKT`. **No es una cuota de mercado** | Factor |
| `XGSVD` | Exportaciones de España en volumen; solo para controlar | USD en volumen |

**Ponderación** (documentación EO119, página 71 del PDF archivado):

`XMKT_España = Σ_p (X_España→p / X_mundo→p) × M_p`

El apartado de fórmulas (A5.1, página 71) declara que el **año de referencia de la OCDE es 2021** salvo indicación contraria; la fórmula de `XMKT` dice «año de referencia», así que los pesos se leen como de 2021. `M_p` incluye las compras del socio a España (se deduce de la fórmula).

`M_p` es el volumen de importaciones de bienes y servicios del socio `p`. La ponderación es la parte de las compras de `p` que procede de España **en el año de referencia**. El numerador y el denominador son exportaciones de bienes y servicios conjuntas.

Los tres códigos son históricos hasta 2025 según el fichero de últimos datos observados de la OCDE. La descarga termina en 2025, así que no contiene proyecciones.

| Crecimiento medio anual, % | 2000–07 | 2007–13 | 2013–19 | 2019–25 | 2000–25 |
|---|---|---|---|---|---|
| Mercado de exportación (`XMKT`) | 5,48 | 1,80 | 3,81 | 2,33 | 3,43 |
| Exportaciones (`XGSVD`) | 3,89 | 1,56 | 3,95 | 2,05 | 2,90 |

`XPERF` pasa de 1,28 en 2000 a 1,11 en 2008, 1,01 en 2020 y 1,13 en 2025. Es una descripción, sin atribución de causas.

### Competitividad: BCE (35 series) y Comisión Europea vía Eurostat (28 series)

En todos estos índices, una **subida es una apreciación** (menor competitividad). Los metadatos de Eurostat lo definen así. La página archivada del BCE no fija el signo; se comprueba porque sus series IC-37 e IC-42 coinciden con las de Eurostat.

| Fuente | Grupos de socios | Deflactores | Base |
|---|---|---|---|
| BCE, `EXR.A.<grupo>.ESP.<tipo>.A` | `H00` zona euro; `H01`/`H02`/`H03` zona euro + 12/17/40 | `NN00` nominal, `NRC0` consumo, `NRD0` PIB | 1999 T1 = 100 |
| | `H00`, `H01`, `H02` (no `H03`) | además `NRP0` producción y `NRU1` coste laboral unitario | 1999 T1 = 100 |
| | `E01`/`E02`/`E03`: 12/17/40 socios | los de sus equivalentes (`E03` sin `NRU1` ni `NRP0`) | 1999 T1 = 100 |
| | `H37`, `H42`: grupos IC-37 e IC-42 | nominal y consumo | 2015 = 100 |
| Eurostat, `ert_eff_ic_a` | IC-37, IC-42, UE-27, zona euro 20 y 21 | nominal, consumo y coste laboral unitario (este, no para IC-42) | 2015 = 100 y 2020 = 100 |

El BCE titula estas series «Spanish peseta» y usa `ESP` como código de país. Llegan hasta 2025. Las variaciones trianuales (`.T`) quedan en el original, pero no se normalizan por ser derivadas.

### Fechas de difusión

| Fuente | Fecha registrada | Comprobación |
|---|---|---|
| OCDE EO119 | 03-06-2026 | **Indirecta:** resultado de búsqueda que cita la convocatoria oficial; no se leyó ni archivó la página. El corte de datos, 27-05-2026, sí consta en el PDF archivado |
| Eurostat | 18-11-2026 11:00 (+01:00) | Directa: campo `updated`. Es la última actualización del conjunto, no la primera publicación de cada dato |
| BCE | **Vacía** | No verificada. `Last-Modified` cambia según la consulta y se guarda solo como cabecera. El calendario archivado fija la siguiente difusión el 04-12-2026 |

## 2. Diagnóstico de calidad

| Control | Resultado |
|---|---|
| Cobertura 2000–2025 | 66 de 66 series completas; sin duplicados ni valores no positivos |
| `XGSVD / XMKT = XPERF` | Error máximo 0,0012 % |
| Exportaciones OCDE frente a `core_v2`, variación anual | Diferencia media 0,07 pp; máxima 1,00 pp, en 2025; correlación 0,999 |
| Eurostat, base 2015 frente a 2020 | La proporción entre ambas varía como máximo un 0,011 % |
| Marcas provisionales | Solo el BCE: 66 observaciones |
| Marcas de la OCDE y Eurostat | Sin marcas. Esto **no** significa que sean definitivas |

El control con `core_v2` valida las exportaciones, **no `XMKT`**.

**Series provisionales del BCE relevantes:** zona euro + 40 con deflactor del PIB, 2015–2025; zona euro + 17 con coste laboral unitario, 2016–2025; zona euro + 40 con consumo, 2025. El detalle por serie está en `diagnostico.json`.

### Comparación entre fuentes y métodos (variaciones anuales, 2001–2025)

| Comparación | Diferencia media / máxima, pp | Años con signo distinto | Variación acumulada 2000–25 |
|---|---|---|---|
| Mismo concepto, nominal IC-37 e IC-42 | 0,000 / 0,000 | 0 | Idéntica |
| Mismo concepto, consumo IC-37 e IC-42 | 0,002 / 0,009 | 0 | Idéntica |
| Consumo: BCE zona euro + 40 frente a Eurostat IC-42 | 0,24 / 0,78 | 1 | +12,0 % / +13,0 % |
| Coste laboral: BCE zona euro + 17 frente a Eurostat IC-37 | 0,48 / 1,25 | 4 | +0,6 % / +6,8 % |
| BCE zona euro + 40: deflactor del PIB frente a consumo | 0,91 / 2,80 | 3 | +8,7 % / +12,0 % |
| BCE zona euro + 17: coste laboral frente a deflactor del PIB | 1,23 / 3,94 | 7 | +0,6 % / +8,1 % |

- La coincidencia en el mismo concepto indica que la lectura es correcta. No demuestra que sean dos mediciones independientes.
- La elección del deflactor cambia el resultado más que la de la fuente. La medida debe fijarse **antes** de estimar y no según cuál ajuste mejor.

**Diferencias de método.** El BCE pondera comercio de manufacturas y servicios, con importaciones y exportaciones (estas con doble ponderación), y actualiza los pesos cada tres años. Los metadatos de Eurostat describen la doble ponderación de exportaciones de la Comisión, con datos bilaterales del FMI y producción interior; no aclaran si sus pesos incluyen servicios. Eurostat advierte de que no hay un método estándar.

## 3. Limitaciones

### Demanda exterior

1. **Una sola fuente.** No hay contraste independiente de `XMKT`. En mis búsquedas no localicé una serie larga descargable del Banco de España; no revisé a fondo AMECO ni las bases de proyecciones del BCE.
2. **Pesos fijos de 2021,** año de referencia de la OCDE. No recogen año a año el cambio de destinos, y 2021 estuvo afectado por la pandemia (su efecto sobre los pesos no se ha medido). No he verificado la lista de socios incluidos para España.
3. **No es estrictamente externa a España.** Las importaciones totales de cada socio incluyen las compradas a España. Es una deducción de la fórmula; no he medido su importancia.
4. **Es una construcción de la OCDE,** con datos revisados a fecha de la edición. No sirve para reproducir lo que se sabía en cada año.
5. **Rótulos incoherentes.** El fichero de últimos datos habla de precios de 2005; la API declara 2021. Además, el flujo lleva la anotación `NonProductionDataflow=true`, sin explicación en lo consultado.
6. **Edición móvil.** No está garantizado que la versión 1.5 de la API conserve la edición 119. El script rechaza otra edición; el original archivado es la referencia.

### Competitividad y precios

7. **Son precios relativos en índice, no precios exteriores.** No hay una serie de `Pf` en euros ni se ha deducido una.
8. **Cobertura desigual.** El deflactor del PIB está solo en el BCE. No hay coste laboral unitario para zona euro + 40 en el BCE ni para IC-42 en Eurostat.
9. **Revisiones.** El BCE advierte de que las medidas con coste laboral se revisan más y de que las del deflactor del PIB pueden ser volátiles. Hay tramos provisionales desde 2015.
10. **Grupos `E01`–`E03`.** La página de metodología archivada describe los grupos que incluyen la zona euro; no documenta la relación de estas tres series con ellos.

### Antes de usarlas en el modelo

11. **El supuesto técnico de demanda exterior (0,6 % anual) queda por debajo del crecimiento observado de `XMKT`** (3,43 % en 2000–25; 2,85 % en 2015–25). Se eligió para acompañar el potencial. El pasado no es una previsión y se mantiene como provisional.
12. **Decisión adoptada en la Fase 2.2:** `XMKT` aproxima la demanda `F`; `H03.NRD0` es la competitividad principal (2015–2025 provisional) y `H03.NRC0` la sensibilidad.

## Reproducción

```
python scripts/exterior_descarga.py    # no sobrescribe originales existentes
python scripts/exterior_normaliza.py   # sin red
python scripts/verificar_integridad.py
python -m unittest tests.test_datos_exterior
```

La descarga usa el `curl` del sistema. El almacén de certificados de Python no validó la cadena del BCE; la verificación TLS no se desactiva.
