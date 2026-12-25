# Preparación de la extracción de programas

> **Aviso (24-12-2026): documento histórico.** La extracción que aquí figura como pendiente ya está hecha; ver `FASE_1_1_PROTOCOLO_Y_EXTRACCION.md`.

> **Documento de la fase anterior.** La enmienda del apartado 5 se resolvió en el protocolo 1.1, y el esquema, el recuento legislativo y el estado de los programas han cambiado. Estado vigente: [FASE_1_1_PROTOCOLO_Y_EXTRACCION.md](FASE_1_1_PROTOCOLO_Y_EXTRACCION.md).

Fecha: 29-11-2026. Protocolo aprobado: 1.0. Motor 0.8.3 sin cambios. **No se ha extraído ninguna medida, no se ha descargado ningún programa y no se ha ejecutado ninguna comparación.**

## 1. Fichas: `perfil_v2`

Código: [`comparacion/perfiles.py`](../comparacion/perfiles.py). Los perfiles de PP y PSOE se han migrado y siguen vacíos.

**Medidas incompletas.** Todas las claves son obligatorias. Un dato desconocido es `null` y lleva su motivo en `motivos_null`. No hay valores por defecto, sobran las claves no previstas y una lista vacía de efectos no representados se rechaza. La cita (documento, URL, apartado y texto literal) es siempre obligatoria; en un programa, también la página del PDF y la huella del original.

### Correspondencia con el protocolo

Los campos pedidos usan categorías más breves. La ficha guarda también el detalle del protocolo, así que ninguna regla cambia.

| Campo | Valores | Detalle del protocolo que se conserva |
|---|---|---|
| `estado` | `vigente`, `aprobada`, `propuesta`, `declaracion` | `vigente` y `aprobada` = C1 (`aprobada`: publicada, con efectos posteriores). `declaracion` = C4. `propuesta` = C2 si está cuantificada, C3 si no. La clase se deduce |
| `representabilidad.nivel` | `completa`, `parcial`, `no_representable` | `representada`; `parcial`; `excluida_motor`, `excluida_sin_cifra` o `excluida_rango` |
| `instrumento` | `iva`, `irpf`, `is`, `g`, `ig`, `ninguno` | Más descripción del instrumento económico |
| `magnitud` | Valor o rango, unidad y texto original | Sin punto medio |
| `fuente` | Documento, huella, URL, fecha, página PDF e impresa, apartado, cita | |
| `evidencia` | `oficial`, `independiente`, `partido`, `hipotesis`, por separado para propuesta, coste y mecanismo | `hipotesis` solo para el mecanismo; un coste hipotético no se admite (E0) |
| `costes` | Lista, con fuente en cada elemento | Niveles E1–E4; E3 solo sensibilidad; E4 no es principal si hay E1 o E2 |
| `financiacion` | `identificada`, `parcial`, `sin_identificar`, o `null` (sin evaluar) | Los cuatro estados del apartado 5 |
| `duracion` | `permanente`, `temporal`, `escalonada` | `escalonada` describe el calendario; `persistencia` conserva `ligada_a_mandato` y `no_determinada` |
| `retardo` | Inicio de aplicación y años | Retardo de la norma. Los del motor no se escriben en la trayectoria |
| `efectos_no_representados`, `motivo_exclusion` | Obligatorios según la representabilidad | |

`completa` significa que la medida cabe en un instrumento, no que el modelo recoja todos sus efectos: los no representados son obligatorios también en ese caso.

El validador comprueba forma y coherencia, **no que la evidencia sea cierta**. Tampoco impide congelar sin segunda revisión (`revision.verificada_por`), no comprueba que un coste E1 sea de un organismo competente y no detecta medidas omitidas o solapadas. La suma de rangos de un paquete y `perfil → PolicyInputs` no están implementados.

## 2. Senda común de PIB nominal (propuesta)

[`data/processed/pib_nominal_v1/`](../data/processed/pib_nominal_v1/) · lectura en [`comparacion/pib_nominal.py`](../comparacion/pib_nominal.py). Es un fichero fijo, igual para ambos, que no usa el motor ni ninguna política. **Solo sirve de denominador**; el PIB de la propia fuente del coste tiene prioridad.

| Tramo | PIB real | Deflactor | Naturaleza del nivel |
|---|---|---|---|
| 2025 | INE, 1.690.012 M EUR | — | Observado, provisional |
| 2026–2028 | Comisión, previsión de otoño 2026: 2,6 / 2,1 / 1,9 % | Misma fuente: 3,0 / 3,1 / 2,4 % | **Cálculo propio** sobre previsión oficial |
| 2029–2046 | PIB potencial del Ageing Report 2027 | **Supuesto propio:** igual al IPCA de ese informe | **Estimación propia** |

Fuentes: [previsión de otoño 2026](https://economy-finance.ec.europa.eu/document/download/e6bb4d2e-5c46-44e6-a716-6624a57494f3_en?filename=ip348_en.pdf) (tabla III.7.1, página 137 del PDF; transcrita a mano; supone políticas sin cambios y sin presupuesto de 2027) y [supuestos del Ageing Report 2027](https://economy-finance.ec.europa.eu/publications/2027-ageing-report-underlying-assumptions-projection-methodologies_en) (4-11-2026; fichas por país leídas por script). El Ageing Report publica supuestos de largo plazo, no una previsión de PIB nominal.

| Año | Central (M EUR) | Deflactor −0,5 pp | Deflactor +0,5 pp | Real del Ageing Report 2024 |
|---:|---:|---:|---:|---:|
| 2027 | 1.880.004 | = | = | = |
| 2030 | 2.123.040 | 2.102.292 | 2.143.890 | 2.080.698 |
| 2046 | 3.570.181 | 3.267.977 | 3.898.644 | 3.474.074 |

Otras hipótesis: desde 2029 el PIB potencial se usa como real (el informe cierra la brecha de producción en 2030); el nivel de 2028 de la previsión de otoño se empalma con tasas del informe, elaborado sobre la previsión de primavera; y la amplitud de ±0,5 pp no tiene fuente. No son intervalos de probabilidad.

**Aviso importante: la senda no coincide con el PIB del motor.** En `cohortes_moderada_v2` el PIB nominal simulado es un 5,2 % menor que la senda en 2027, un 9,1 % en 2030 y un 14,7 % en 2046. Un importe convertido a pp con la senda equivale, dentro del motor, a menos euros que en la fuente. La conversión mantiene el peso sobre el PIB, no el importe. No se ha ajustado ninguna de las dos series. Cada ficha cuantificada así debe mostrar este desfase; no se han comparado las otras variantes.

## 3. Legislación común

[`politicas/legislacion_comun_v1.json`](../politicas/legislacion_comun_v1.json). Corte 28-11-2026. Se aplica a ambos y no se atribuye a ningún partido. **Todavía no modifica ninguna simulación:** no se ha recogido ningún coste (`null` no es cero).

### Alcance de la búsqueda

- **Sistemático:** los 49 reales decretos-ley publicados del 1-12-2025 al corte (4 de 2025 y del 1 al 45 de 2026), según los sumarios diarios del BOE: 35 convalidados, 10 derogados y 4 sin acuerdo publicado. Cada uno está incluido (18), descartado con motivo (21) o derogado (10). Ver [`criba_rdl.csv`](../data/processed/legislacion_v1/criba_rdl.csv).
- **No sistemático:** leyes ordinarias, reales decretos y órdenes (solo palabras clave en el título) y normas anteriores con efectos diferidos (solo la Ley 7/2024 y las cotizaciones ya modeladas). **No es un inventario completo.** Quedan fuera la normativa autonómica, foral y local, el derecho de la UE sin transposición y los convenios.
- La selección y los resúmenes se basan en la lectura de los artículos relevantes, no de cada norma completa. Algunos descartados contienen elementos fiscales sin evaluar; constan en su nota.

### Las 21 entradas

| Tratamiento | Entradas |
|---|---|
| **Ya en el motor (2)** | Revalorización del 2,7 % en 2026 (RDL 3/2026, RD 241/2026). MEI, solidaridad y tope máximo (con la Orden PJC/297/2026 como contexto de 2026) |
| **Representables si se obtiene coste, o canal por decidir (9)** | Calendario de tipos reducidos de Sociedades (Ley 7/2024) · deducción de IRPF para rentas bajas desde 2027 (RDL 38/2026) · autónomos en IRPF e IVA (RDL 43/2026) · cambios de IRPF e IVA ligados a vivienda (RDL 29/2026) · deducción por innovación (RDL 40/2026) · medidas de IRPF y Sociedades de 2026 (RDL 7/2026) · impuesto a la banca en 2027 (RDL 43/2026, **sin canal asignado**) · dependencia (RDL 17 y 36/2026, **canal por decidir**) · copago farmacéutico (RDL 11/2026, **canal por decidir**) |
| **Sin canal (8)** | Retribuciones públicas 2026 y 2027, +1,5 % más 0,5 % condicionado y hasta +4,5 % (RDL 14/2025 y 37/2026) · SMI 2027, 1.286 EUR (RD 1013/2026) · acción protectora de la Seguridad Social (RDL 31/2026) · familias (RDL 35/2026) · transporte 2027 (RDL 45/2026) · transparencia retributiva y permisos (RDL 39 y 42/2026) |
| **Vencen antes de 2027 (2)** | Rebajas energéticas temporales (RDL 7, 18 y 25/2026, como máximo hasta el 31-12-2026) · SMI 2026 |

- Los RDL 42, 43, 44 y 45/2026 estaban en vigor y sin convalidar al corte. Si alguno se deroga después, se registra y se decide en una nueva versión.
- No se encontró ley de Presupuestos Generales del Estado para 2026 ni 2027 (búsqueda por título); el RDL 38/2026 se refiere a la prórroga.
- Los derogados (entre ellos los RDL 16/2025 y 2/2026) no entran. No se han evaluado sus posibles efectos mientras estuvieron en vigor.
- Las retribuciones no se introducen en `g`: es volumen de consumo público.
- Las medidas de 2026 que faltan en el motor no caben en el año puente. Ese efecto queda sin representar.

## 4. Archivo de los programas

Registro: [`politicas/programas_v1.json`](../politicas/programas_v1.json). Ambos están en `pendiente_de_archivo`, con fuente oficial; fecha de publicación, fecha de descarga y SHA-256 son `null`.

1. Una persona descarga cada PDF **a mano** desde la fuente oficial, con el mismo procedimiento para ambos. No se sortea ningún bloqueo. Si una fuente no lo permite, se pide al partido o la extracción comparada no empieza.
2. `python scripts/programas_registra.py DOCUMENTO_ID archivo.pdf --fecha-descarga AAAA-MM-DD --descargado-por NOMBRE`. Comprueba la firma PDF, calcula SHA-256, copia byte a byte y no sobrescribe. La firma no demuestra autenticidad.
3. La fecha de publicación solo se anota con su evidencia (`--fecha-publicacion` y `--evidencia-fecha`); no se deduce de la URL. Si no consta, queda `null`. El número de páginas (`--paginas`) permite rechazar citas fuera del documento.
4. `python scripts/verificar_integridad.py` comprueba las huellas.

Los PDF van a `data/raw/programas/<partido>/` y **Git los ignora**, porque no se han revisado las condiciones de redistribución. Conviene guardar una copia aparte. Cada medida remite a la huella, la página y el apartado. El validador rechaza medidas de programa sin original archivado; `require_both_archived` es la puerta para iniciar la extracción comparada.

## 5. Enmienda propuesta: protocolo 1.1 (pendiente de aprobación)

El protocolo 1.0 no se ha modificado. Resultados vistos al redactar esto: ninguno de partidos; solo la referencia neutral.

| # | Cuestión | Propuesta | Mientras no se apruebe |
|---|---|---|---|
| E1 | El 1.0 deja pendiente todo importe fuera de la cobertura oficial | Admitir la senda en 2029–2046 como estimación propia, ejecutando central y tres sensibilidades | El validador **rechaza** la senda con costes posteriores a 2028 |
| E2 | En 2026–2028 los niveles son cálculo propio sobre tasas oficiales | Aceptarlos como la «senda oficial» del apartado 4.2 | Se admiten, etiquetados como cálculo propio. Confirmar |
| E3 | Un coste de partido puede no decir si es estático | Admitirlo solo en sensibilidad si no lo declara | El validador exige naturaleza estática declarada. Esas cifras no entran, y pueden ser muchas |

E3 conviene decidirlo **antes** de leer los programas: se aplica igual a ambos, pero no se sabe a quién afecta más. La sensibilidad de E3 requiere además definir su ejecución.

## 6. Pendiente antes de extraer

1. Aprobar la senda y resolver E1–E3.
2. Decidir sobre la base común: el protocolo pide fijarla antes de extraer. La lista está identificada, pero **sin cuantificar** y sin canal decidido en tres casos. Hace falta cerrar qué se busca y con qué procedimiento, y ampliar la criba si se quiere un inventario completo. La capa común no está implementada.
3. Obtener y archivar ambos PDF.
4. Autorizar expresamente la extracción.

## 7. Reproducción y verificación

```
python scripts/pib_nominal_descarga.py && python scripts/pib_nominal_construye.py
python scripts/legislacion_descarga.py
python scripts/verificar_integridad.py
python -m unittest discover -s tests
```

Las descargas conservan los originales existentes. La criba vuelve a consultar los sumarios y reescribe su resultado y la fecha; de esas respuestas solo se guarda la huella. La lista de normas es de redacción manual.

Resultado del 29-11-2026: **480 pruebas superadas** (línea base previa: 458); 145/145 originales coinciden; derivados nuevos y sello de `core_v2` correctos; `core_v2` se reconstruye idéntico y la línea base coincide con `HEAD`. Los 594 ficheros previos de `motor/`, `nucleo_contable/`, `parametros/`, `escenarios/`, `resultados/` y `data/` conservan su huella.

Otros cambios: `verificar_integridad.py` recorre ahora todos los manifiestos (antes, cuatro) y comprueba los derivados nuevos y el archivo de programas; las pruebas de perfiles se han trasladado a `tests/test_extraccion_programas.py`; `.gitignore` excluye los PDF de programas.
