# `data/raw/`

Este directorio está reservado exclusivamente para ficheros originales, sin editar, descargados desde recursos oficiales identificados en [`../source_registry.json`](../source_registry.json).

## Estado P0.1.1 (2026-11-27)

- Ficheros originales descargados: **8** (5 recursos de datos y 3 de soporte).
- Todos con HTTP 200, sin redirecciones, SHA-256 y sidecar `*.meta.json`.
- Organismos: INE, Banco de España y Eurostat.
- Contenido: PIB nominal trimestral (INE y Eurostat), deuda PDE anual y trimestral (BdE), deuda PDE anual (Eurostat), metadatos de la tabla 67823 y catálogos de unidades y escalas del INE.
- Ubicación: `data/raw/pilot/`. Índice: `data/raw/pilot/manifest.json`.
- Informe: `docs/INFORME_ADQUISICION_PILOTO.md`. Auditoría del PIB: `docs/REVISION_VALIDACION_PIB.md`.
- Los productos derivados (CSV de comparación) viven en `data/validation/`, no en `data/raw/`.

## Procedimiento de incorporación posterior

1. Descargar el binario desde `download_url` o desde el enlace visible del `access_url` registrado.
2. Conservar su nombre original o usar `organismo__serie__vintage.ext` sin modificar contenido.
3. Calcular SHA-256, tamaño, fecha de obtención, URL final tras redirecciones y licencia/condiciones de uso.
4. Añadir esos campos a una revisión del registro de fuentes.
5. No editar, descomprimir y reempaquetar, ni convertir el fichero raw. Las transformaciones viven fuera de `data/raw/`.

Un fichero no se considera reproducible solo porque exista una nota de prensa: debe conservarse el recurso de datos y su metadato de descarga.
