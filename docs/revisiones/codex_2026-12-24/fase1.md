# Auditoría con Codex, Fase 1 (bloque 8), 24-12-2026

Revisión adversarial de solo lectura sobre el árbol de trabajo. Informe literal y, al final, su resolución.

## Informe de Codex

Target: working tree diff
Verdict: needs-attention

No enviar: hay dos P1 que permiten corromper o perder silenciosamente la política/resultados de una rama.

Findings:
- [high] [P1] La caché expone y reutiliza filas de financiación mutables (comparacion/laboratorio.py:187-189)
  `financiacion` se construye como una tupla de `dict` mutables y el mismo `ResultadoEconomia` se guarda en `_CACHE`. Un consumidor puede modificar, por ejemplo, `resultado.economias['A'].financiacion[0]['compensacion_meur']`; una ejecución posterior de la misma huella recupera ese valor alterado y `exportar` lo escribe. Esto rompe la inmutabilidad y permite exportar financiación que no corresponde a la simulación.
  Recommendation: Representar cada fila con un dataclass inmutable o con `MappingProxyType`, y no exponer objetos mutables compartidos desde la caché. Añadir una regresión que mutile el resultado recibido y compruebe que una nueva ejecución y su exportación siguen reproduciendo los valores calculados.
- [high] [P1] `derivar` descarta gobiernos duplicados sin rechazar la entrada (comparacion/ramas.py:263)
  La comprensión de diccionario conserva silenciosamente solo el último `Gobierno` de una misma legislatura. Si el llamador entrega dos modificaciones para el mismo mandato, las decisiones del primero desaparecen antes de la validación y la huella y simulación representan una política distinta de la solicitada. La ruta JSON no evita este caso porque la pérdida ocurre dentro de la API pública `derivar`.
  Recommendation: Detectar legislaturas repetidas antes de construir `new` y lanzar `ValidationError`; añadir una prueba que pase dos gobiernos para 2027 y exija el rechazo.

Next steps:
- Corregir ambos P1 y añadir las pruebas de regresión antes de cerrar la Fase 1.


## Resolución

| Hallazgo | Corrección | Prueba de regresión |
|---|---|---|
| P1, caché mutable | Las filas de financiación son de solo lectura (`MappingProxyType`) | `test_la_cache_no_se_puede_alterar` |
| P1, gobiernos duplicados | `derivar` rechaza dos gobiernos del mismo mandato | `test_derivar_rechaza_dos_gobiernos_del_mismo_mandato` |

Sin hallazgos P0 ni P2. No se ha hecho una segunda pasada de Codex.
