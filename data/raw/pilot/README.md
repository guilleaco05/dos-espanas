# `data/raw/pilot/` — Piloto P0.1.1

Respuestas **originales** descargadas directamente de las APIs oficiales del INE, del Banco de España y de Eurostat el **2026-11-27**. Este directorio no contiene datos limpios, agregados, convertidos ni corregidos: solo bytes tal y como los devolvió cada organismo, más los metadatos de descarga.

El informe que interpreta estos ficheros está en [`../../../docs/INFORME_ADQUISICION_PILOTO.md`](../../../docs/INFORME_ADQUISICION_PILOTO.md).

## Contenido

```
pilot/
├── manifest.json                  Índice global: id, código, fichero, SHA-256, tamaño, obs, fechas
├── ine/
│   ├── ine_CNTR6548_pib_nominal_trimestral.json        PIB nominal trimestral (serie)
│   ├── ine_tabla_67823_metadatos_series.json           Metadatos de la tabla 67823 (234 series)
│   ├── ine_catalogo_unidades.json                      Catálogo oficial de unidades
│   └── ine_catalogo_escalas.json                       Catálogo oficial de escalas
├── bde/
│   ├── bde_DANPDE2010_P00000_PS_APU_deuda_pde_anual.json       Deuda PDE anual (stock)
│   └── bde_DTNPDE2010_P00000_PS_APU_deuda_pde_trimestral.json  Deuda PDE trimestral (stock)
└── eurostat/
    ├── eurostat_namq_10_gdp_ES_B1GQ_CP_MEUR_NSA.json           PIB nominal trimestral (contraste)
    └── eurostat_gov_10dd_edpt1_ES_S13_GD_MIO_EUR.json          Deuda PDE anual (contraste)
```

Cada fichero de datos tiene un sidecar `<fichero>.meta.json`. Los catálogos del INE (`UNIDADES`, `ESCALAS`) también llevan sidecar porque se descargaron por HTTP y se verifica su integridad igual que la del resto.

## Convención del sidecar

Los `*.meta.json` son **metadatos generados**, no datos originales. Campos:

| Campo | Contenido |
|---|---|
| `organismo`, `indicador`, `codigo_oficial` | Productor y código oficial verificado |
| `fichero` | Ruta relativa a la raíz del repositorio |
| `url_peticion`, `url_final` | URL exacta solicitada y URL tras redirecciones |
| `redirecciones` | `si` / `no` |
| `fecha_descarga_utc` | Instante de descarga en UTC |
| `latencia_ms` | Duración de la petición |
| `http_status`, `tipo_contenido`, `content_encoding` | Respuesta HTTP |
| `last_modified`, `etag` | Cabeceras del servidor cuando existen |
| `tamano_bytes`, `sha256` | Integridad del fichero almacenado |
| `frecuencia`, `unidad`, `estado` | Definición estadística y estado (provisional/definitivo) |
| `primera_observacion`, `ultima_observacion`, `numero_observaciones` | Cobertura |
| `codificacion_declarada`, `codificacion_real` | Codificación de caracteres |
| `metadatos_api`, `unidad_declarada_api`, `actualizado_fuente` | Metadatos estadísticos devueltos por el organismo |

`manifest.json` repite el subconjunto necesario para verificar el conjunto sin abrir cada sidecar.

## Reglas de integridad

1. **No editar** los `.json` de datos. Cualquier transformación va fuera de `data/raw/`.
2. Verificar un fichero con `Get-FileHash -Algorithm SHA256` contra su sidecar.
3. El `sha256` identifica una **vintage** concreta. Los organismos revisan series: si se vuelve a descargar, el hash puede cambiar aunque la URL sea la misma.
4. No se ha sustituido ningún valor ausente, ni se han eliminado duplicados, ni se han convertido unidades.

## Particularidades que debe conocer quien consuma estos ficheros

- **INE — codificación**: la cabecera HTTP declara `application/json;charset=UTF-8`, pero los bytes son ISO-8859-1/Windows-1252. Leer como UTF-8 corrompe tildes y eñes. El sidecar lo registra en `codificacion_real`.
- **INE — fechas**: `Fecha` es epoch en milisegundos a medianoche **local de Madrid** del primer día del trimestre. Convertir a UTC sin huso desplaza un día y puede cambiar el trimestre aparente (p. ej. `1995-01-01` aparece como `1994-12-31` en UTC).
- **INE — estado**: `FK_TipoDato=1` se interpreta como definitivo y `FK_TipoDato=2` como provisional por correspondencia con los flags de Eurostat. La API no publica el catálogo de códigos; la interpretación es una hipótesis documentada, no un dato oficial.
- **INE — `nult`**: `DATOS_SERIE` exige `nult`; sin él o con `nult=0` devuelve 404. `nult=200` es el valor usado para obtener la serie completa.
- **BdE — orden**: los arrays `fechas` y `valores` vienen en orden **descendente** (la observación más reciente primero). No reordenar sin dejarlo documentado.
- **BdE — fechas**: en la serie trimestral la fecha es el primer día del trimestre cuyo cierre mide el stock (`2025-10-01` = deuda a `2025-12-31`). En la anual, `2025-01-01` representa el cierre de 2025.
- **BdE — unidad**: los metadatos de la API y el símbolo (`M €`) indican millones de euros. El catálogo CSV `catalogo_be.csv` declara por error exponente 3 para `DTNPDE2010_P00000_PS_APU`. Las observaciones confirman millones. Ver la discrepancia en el informe.
- **BdE — compresión**: el servidor responde con `Content-Encoding: gzip`, pero se almacena el JSON **descomprimido** por el cliente HTTP. El SHA-256 corresponde a esos bytes, no al cuerpo gzip de la red.
- **Eurostat — estructura**: JSON-stat 2.0. `value` es un objeto indexado por posición, no un array; hay que mapear los índices con `dimension.*.category.index`.
- **Eurostat — estado**: el campo `status` solo aparece en las posiciones con flag. `p` = provisional.
- **Eurostat — metadatos**: los endpoints SDMX de estructura (`DSD_*`, `dataflow`) no respondieron; el metadato disponible es el que incorpora el propio JSON-stat.

## Reproducir la descarga y la validación

```powershell
powershell -ExecutionPolicy Bypass -File scripts\pilot_descarga.ps1
powershell -ExecutionPolicy Bypass -File scripts\pilot_validacion.ps1
```

`pilot_descarga.ps1` sobrescribe los ficheros y regenera sidecars y manifiesto. `pilot_validacion.ps1` es de solo lectura. Ninguno de los dos transforma datos.

## Estado

- 8 descargas, todas HTTP 200, sin redirecciones.
- 5 series/catálogos de datos + 3 recursos de soporte.
- Validación de integridad, unidades, fechas, duplicados y contrastes: correcta (detalle en el informe).
- No se ha actualizado todavía `data/raw/README.md`, que sigue describiendo el estado anterior (0 ficheros, DNS no resuelto). Esa corrección requiere autorización.
