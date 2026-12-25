# Informe final de la v1 (25-12-2026)

Para el responsable del proyecto. La v1 queda cerrada: batería ejecutada ([resultados](RESULTADOS_COMPARACION_V1.md)), todo **no concluyente por cobertura** o no evaluable.

## Criterios de `PLAN_MAESTRO.md` §7

| Criterio | Estado |
|---|---|
| Elegir gobierno y decisiones desde la interfaz y ver 2027–2046 | Cumplido (probado hoy en navegador, con las dos plantillas) |
| Cada decisión con unidad, financiación, supuestos y limitaciones | Cumplido |
| Ramas inmutables y resultado reproducible | Cumplido (pruebas) |
| Paquetes integrados, con exclusiones y etiquetas | Cumplido con una salvedad: la pantalla muestra rótulo de cobertura y exclusiones; las etiquetas de conclusión están en los resultados, porque el protocolo (apartado 0) no da etiquetas a un escenario con plantilla |
| Suite e integridad; sin P0 ni P1 pendientes | Cumplido. La revisión del motor **no es independiente** |
| Guía breve | [GUIA.md](GUIA.md) |

## Decidido sin consultar (bloques 8 a 21)

El detalle está en el historial de [REGISTRO_EJECUCION.md](REGISTRO_EJECUCION.md).

- **Interfaz (9 y 10):** paleta sin colores de partido; rango de 6 ejecuciones; la parada se sustituyó por una prueba en navegador.
- **Gasto por partidas y motor 0.9.0 (11 y 13):** las seis decisiones de `DISENO_FASE_3.md` §9; suelo de `ig` en −2,99; valores extremos se ejecutan marcados como extrapolación.
- **E5 y cotizaciones (14 a 16):** reglas y diseño sellados con aprobación delegada; sin ninguna cifra E5, porque ninguna reforma cumple las condiciones.
- **Fichas y costes (17 y 18):** se conservaron las citas de la primera extracción; costes buscados solo en las 138 fichas con palanca o de cotizaciones.
- **Paquetes y batería (19):** reglas de traducción y correcciones del revisor antes de sellar.
- **Auditoría (20):** la batería informa ahora los desfases por retardos; nueva congelación, conservando la etiqueta anterior.
- **Cierre (21):** salvedad de las etiquetas, arriba.

## Pendiente de tu revisión

1. Aprobar o no lo que se selló sin tu revisión: el protocolo 1.3, los paquetes y la batería (con sus reglas de traducción y las correcciones previas al sellado) y los sellos delegados del método E5 y de las cotizaciones. El protocolo pide tu aprobación en cada hito; darla ahora es aprobar después de ver los resultados.
2. Mirar la interfaz.
3. P2 sin resolver del motor: retardos de `ig`, `phi` y `omega` sin variar, umbral de cero y valores por defecto ([auditoria_motor.md](revisiones/codex_2026-12-25/auditoria_motor.md)). Los dos primeros exigen nueva versión del protocolo o de la batería.
4. Revisión independiente del motor con Codex, cuando haya cuota (24-01-2027).

## Lo que el registro no demuestra

- El protocolo 1.3, los paquetes y la primera batería comparten commit (`0db6905`): Git no prueba que las reglas se fijaran antes que los paquetes.
- El protocolo (apartado 7) dice que una prueba comprueba el orden de cada registro; solo existe para la batería (`tests/test_paquetes.py`).
- El protocolo y `DISENO_COTIZACIONES.md` llaman «independiente» a la revisión de otro agente Claude. Léase como segunda pasada, no como revisión independiente.

## Límite de la comparación

La cobertura es lo que limita la comparación. Con más costes externos los subpaquetes serían más representativos, pero la etiqueta seguiría siendo «No concluyente por cobertura» mientras quede una sola exclusión con canal plausible o desconocido (protocolo, apartado 8).
