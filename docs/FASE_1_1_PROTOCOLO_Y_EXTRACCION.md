# Fase 1.1 — Protocolo 1.1 y extracción de programas

> **Aviso (24-12-2026): documento histórico.** El protocolo vigente es el 1.2. Reconstruir las fichas depende de la versión de `pdftotext`: con poppler 26.09.0 la prueba se omite y `CitasReales` comprueba las citas.

Fecha: 29-11-2026. **Estado: extracción completa.** (La segunda revisión, no independiente, es del 24-12-2026: [nota](revisiones/fichas_2026-12-24.md); las cifras de esta página son las del 29-11.) Resultados en la [comparación documental](COMPARACION_DOCUMENTAL_29N.md). No se ha ejecutado ninguna simulación partidista ni consultado resultados electorales.

## 1. Estado de los entregables

| Entregable | Estado |
|---|---|
| Protocolo 1.1 | Hecho y registrado antes de descargar los programas |
| Programas archivados y verificados | Hecho: 2 de 2 |
| Fichas de ambos partidos | Hecho: PSOE 302, PP 168 (307 y 169 tras la revisión del 24-12) |
| Catálogo actualizado | Áreas ampliadas; describe las palancas del motor, no el contenido de los programas |
| Comparación documental | Hecha, con 42 grupos de medidas comunes |
| Medidas que requieren ampliar el motor | Hecho: PSOE 156, PP 73 |

El protocolo (apartado 1) no permitía empezar con un solo programa. Una vez archivados ambos (apartado 3), la extracción se autorizó y se hizo el 29-11-2026, con los [criterios de codificación](../politicas/extraccion_v1/CRITERIOS.md). Los apartados 3 y 4 describen la situación **anterior** a la extracción.

## 2. Protocolo 1.1

[Protocolo 1.1](historico/PROTOCOLO_COMPARACION_POLITICA_1.1.md) · [1.0 conservada](historico/PROTOCOLO_COMPARACION_POLITICA_1.0.md) · [registro](../politicas/protocolo_registro.json)

- **SHA-256 (finales de línea LF):** `3a3408aae7b3ba0baa9db475c9708878431a6d52807d576cf6e90d4609741ebd`
- **Registrado:** 29-11-2026, 10:56:25 UTC. La primera descarga fue a las 10:56:32 UTC.
- Una prueba comprueba que el documento sigue coincidiendo con la huella. El registro es local, sin commit ni sello externo: no demuestra la fecha ante terceros.

Reglas que concretan las decisiones del encargo y conviene conocer:

- **Dos clases de coste en euros.** Un *importe fijo* de la propuesta conserva los euros en ambas economías. Un *cambio paramétrico* (tipo, deducción) con coste estimado para un año se trata como proporción del PIB, porque su base crece; el importe fijo es su sensibilidad. Es una convención **[S]**.
- **`g` e `ig` se dividen por el PIB potencial nominal propio**, que es como está definido el instrumento.
- El denominador propio depende de la política: se resolverá por iteración fuera del motor. **Especificado, no implementado.**
- Los mismos euros pesan más dentro del motor que en la senda común, porque su PIB nominal es menor (en la variante moderada, 14,7 % menos en 2046).
- Etiqueta nueva **Exploratorio**: diferencias que solo aparecen con cifras de sensibilidad. Si apenas hay estimaciones E1 o E2, el paquete central quedará casi vacío.

## 3. Programas

| | PP | PSOE |
|---|---|---|
| URL | `programaelectoralpp.com/programa-electoral.pdf` | `psoe.es/media-content/2026/11/PROGRAMAPSOE29N26.pdf` |
| Descarga, 29-11-2026 10:56 UTC | PDF, 12.304.990 bytes | **Bloqueada:** HTML anti-bots de 212 bytes con HTTP 200 |
| Descarga manual, 11:08 UTC | — | PDF, 11.983.706 bytes |
| Estado | Archivado, 64 páginas | Archivado, 114 páginas |
| SHA-256 | `ae0c35d7ef3faf540acaa79d47abbe3ae2bf56a3a755c4e78a8f5bf3ea49789c` | `e9c8341339538b550641b6ddb1c3fdfeef7fda6a8a1a4be9e8d6a44cbc229bf5` |
| Fecha de publicación | No consta (`null`) | No consta en lo revisado (`null`) |
| Convocatoria | Página 6: «próximo 29 de noviembre»; página 64: 2026 | Página 1: «Programa elecciones generales 29 noviembre 2026» |

Se hizo una sola petición estándar a cada una. El bloqueo no se ha intentado sortear. El PDF declara el 10-11-2026 como fecha de creación y el servidor indica `Last-Modified` el 24-11-2026: ninguna es una fecha de publicación.

**Lo leído del PP:** el título de portada y los dos fragmentos necesarios para identificar la convocatoria. Para contar páginas y localizar las fechas se convirtió el PDF a texto y se buscaron patrones; no se ha revisado su contenido.

El PDF está en `data/raw/programas/pp/`, ignorado por Git. Conviene guardar una copia aparte.

### Archivo del programa del PSOE

El responsable lo descargó a mano; la diferencia de método respecto del PP queda registrada. La marca de descarga de Windows indica como origen `https://www.psoe.es/media-content/2026/11/PROGRAMAPSOE29N26.pdf?utm_source=chatgpt.com` (ruta oficial con un parámetro de seguimiento). Es un metadato local, no una prueba criptográfica.

Se archivó con `scripts/programas_registra.py`. Hay tres ficheros idénticos byte a byte: el de Descargas (sin cambios), `politicas/programas/PSOE_29N_2026_original.pdf` (pedido por el responsable) y el del archivo, `data/raw/programas/psoe/` (el que usa el registro). Git ignora las dos copias del proyecto. `verificar_integridad.py` comprueba la del registro, no la copia adicional.

**Lo leído:** portada y fragmentos con la fecha en las páginas 1, 9 y 112; este último mostró parte de un punto numerado sobre voto exterior. El texto se convirtió para contar páginas y palabras y buscar patrones. No se ha fichado nada.

## 4. Preparado antes de leer

Se ha fijado sin conocer el contenido de las propuestas:

- **Fichas:** reglas 1.1 en [`perfiles.py`](../comparacion/perfiles.py). Solo E1/E2 estáticos son centrales; un coste con respuestas no entra; tres formas de conversión. Perfiles vacíos con 17 áreas.
- **Reglas de extracción:** apartado 3 del protocolo.
- **Catálogo:** [17 áreas](CATALOGO_POLITICAS.md). Nuevas: otros impuestos, sanidad, educación, protección social, y demografía y familia; «Salarios y salario mínimo». Las nuevas fichas figuran como «requiere desarrollo».
- **Citas:** [`citas.py`](../comparacion/citas.py) comprueba que cada texto literal esté en su página. Requiere `pdftotext`; la comparación es estricta. Comprobado con un PDF de la Comisión; los programas pueden exigir revisar cortes de columna o de página.
- **Comparación:** [`documental.py`](../comparacion/documental.py) distingue comunes, sin equivalente identificado, cuantificadas, coste, financiación y falta de palanca. Se niega a generar tablas con un partido incompleto o sin las [equivalencias](../politicas/equivalencias_v1.json) revisadas. No puntúa.

## 5. Legislación según el alcance 1.1

[`legislacion_comun_v1.json`](../politicas/legislacion_comun_v1.json): **19 entradas** en alcance, cada una con el instrumento o mecanismo afectado. Salen permisos laborales y transparencia retributiva. Sigue sin cuantificar ni aplicarse, y la búsqueda sistemática solo cubre reales decretos-ley.

Los cuatro RDL se firmaron el 24 y se publicaron el 25-11-2026. Al corte no constaba acuerdo de convalidación o derogación; el plazo constitucional es de 30 días desde la promulgación. No se ha consultado nada posterior.

| RDL | Entrada en vigor | Efectos | En la base común |
|---|---|---|---|
| 42/2026 (jornada, permisos y otras) | 26-11-2026 | Sin otra fecha identificada; transitorio no revisado por completo | No: fuera de alcance |
| 43/2026 (tributario y competitividad) | 26-11-2026 | IRPF e IVA, según artículo, desde 2026 o 2027; impuesto a la banca para periodos iniciados en 2027 | Sí; resto de la norma sin evaluar |
| 44/2026 (crédito al consumo) | 25-01-2027, general | Partes a los tres meses, seis meses y tres años; otras dependen de reglamento | No: fuera de alcance |
| 45/2026 (transporte y flota) | 26-11-2026 | Bonificaciones en 2027 | Sí |

## 6. Verificación

- **499 pruebas superadas** tras la extracción.
- 147/147 originales coinciden; sello y reconstrucción de `core_v2` correctos; línea base igual a `HEAD`. Los dos programas archivados coinciden con sus huellas.
- Antes de la extracción: de los 702 ficheros fotografiados al empezar (`motor/`, `nucleo_contable/`, `parametros/`, `escenarios/`, `resultados/`, `data/`), solo cambia `data/raw/legislacion/manifest.json`, al añadir dos originales: el RDL 44/2026 y el RD 806/2026. Los 48 anteriores y sus metadatos están intactos.
- Sin commits, sin cambios en el motor y sin interfaz.
