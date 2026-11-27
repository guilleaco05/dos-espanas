# Paquete de revisión externa — P0.1

**Generado:** 27-11-2026  
**Raíz de origen:** `/Users/Guille/2Españas`  
**Finalidad:** revisión metodológica y documental de P0.1. No contiene datos normalizados, estimaciones de cierre de 2026, motor ni resultados de simulación.

## Inventario

| Archivo | Origen | Estado de inclusión |
|---|---|---|
| `docs/DICCIONARIO_INDICADORES.md` | Copia exacta del original | Incluido |
| `docs/REGISTRO_FUENTES.md` | Copia exacta del original | Incluido |
| `docs/METODOLOGIA_BASELINE.md` | Copia exacta del original | Incluido |
| `docs/INFORME_CARencias_DATOS.md` | Copia exacta del original | Incluido |
| `data/source_registry.json` | Copia exacta del original | Incluido |
| `data/raw/README.md` | Protocolo de conservación y descarga de originales | Incluido |

## Comprobaciones efectuadas antes del empaquetado

- JSON: válido mediante `jq`; `sources` es un array de **31** recursos.
- Indicadores: el recuento de filas de indicadores con ID del diccionario es **83**, no 78.
- Recursos: el registro contiene los **31** recursos anunciados.
- Vacíos: no se detectaron archivos incluidos vacíos.
- Igualdad de las copias: debe verificarse contra el origen con comparación byte a byte al recibir el paquete.

## Incidencias para revisión externa

1. El anuncio previo de 78 indicadores no coincide con las 83 filas de indicador presentes en el archivo fuente. Este paquete no corrige el diccionario.
2. El nombre físico del informe en origen es `INFORME_CARencias_DATOS.md` (capitalización mixta). En un sistema de archivos no sensible a mayúsculas coincide al referirlo como `INFORME_CARENCIAS_DATOS.md`, pero el ZIP conserva el nombre físico exacto de origen.
3. `data/raw/README.md` informa de que no se descargaron binarios originales en P0.1 por fallo de resolución DNS. Por ello no hay conjuntos raw, hashes de ficheros ni baseline candidato dentro del paquete.
