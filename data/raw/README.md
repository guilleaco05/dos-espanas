# `data/raw/`

Este directorio está reservado exclusivamente para ficheros originales, sin editar, descargados desde recursos oficiales identificados en [`../source_registry.json`](../source_registry.json).

## Estado P0.1

- Ficheros originales descargados: **0**.
- Motivo: el entorno no resolvió DNS para descargas HTTP (`curl` a `servicios.ine.es` falló con “Could not resolve host”). El servicio Firecrawl tampoco resolvió su endpoint.
- No se ha creado un CSV, XLS, PDF ni copia manual como sustituto. Así se evita presentar datos no descargados como originales.

## Procedimiento de incorporación posterior

1. Descargar el binario desde `download_url` o desde el enlace visible del `access_url` registrado.
2. Conservar su nombre original o usar `organismo__serie__vintage.ext` sin modificar contenido.
3. Calcular SHA-256, tamaño, fecha de obtención, URL final tras redirecciones y licencia/condiciones de uso.
4. Añadir esos campos a una revisión del registro de fuentes.
5. No editar, descomprimir y reempaquetar, ni convertir el fichero raw. Las transformaciones viven fuera de `data/raw/`.

Un fichero no se considera reproducible solo porque exista una nota de prensa: debe conservarse el recurso de datos y su metadato de descarga.
