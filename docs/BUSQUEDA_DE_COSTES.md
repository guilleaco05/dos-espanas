# Búsqueda de costes (bloque 18)

Fecha: 24-12-2026. Protocolo 1.2, paso 7. Registro completo, consulta por consulta: [`politicas/costes_v1/busquedas.json`](../politicas/costes_v1/busquedas.json). Originales citados: `data/raw/costes_v1/`.

## Resultado

**No se ha encontrado ninguna cifra E1 ni E2 para ninguna medida de ninguno de los dos programas, y no hay ninguna E5.** El paquete central sigue sin cifras de coste. No significa que las medidas no cuesten: significa que no hay una estimación admisible.

Tres cifras que conviene conocer:

| Ficha | Cifra | Tratamiento |
|---|---|---|
| `psoe-032`, firmes | 1.629 millones, 2027-2031 (Ministerio de Transportes) | **Solo sensibilidad.** El documento la presenta como incremento sobre el presupuesto, pero es un plan, no una memoria de impacto ni un presupuesto aprobado |
| `pp-180`, IVA de alimentos al 0 % | 1.703 millones en 2023 (AEAT) | **Solo sensibilidad.** Medida comparable y más estrecha: no incluía carne, pescado ni conservas |
| `pp-178`, deflactar el IRPF | No deflactar recauda 1.900 a 2.200 millones **más cada año** desde 2027, que se acumulan: unos 8.300 millones al año en 2030 (AIReF) | **Fuera de la lectura principal**: el motor ya supone el IRPF deflactado. La lectura `base_sin_deflactar` del bloque 19 la mide |

Las dos primeras caen una en cada partido, pero eso no es un equilibrio buscado: son las que aparecieron.

## Cómo se ha buscado

- 25 consultas por tema, limitadas a dominios oficiales, con el mismo criterio para los dos partidos.
- Cubren las 138 fichas con palanca en el motor o de cotizaciones, más algunas que coincidían por tema. Las otras 338 no se han buscado. A 231 (223 sin palanca en el motor y 8 declaraciones) ningún coste las haría entrar en un paquete. Las 107 restantes (67 del PSOE y 40 del PP) son gasto sin desglose o cambios fiscales sin impuesto identificado: un importe solo no bastaría, pero una estimación oficial que además documentara la naturaleza del gasto o el impuesto sí podría, y no se ha buscado. El texto «no se han buscado estimaciones» de las fichas es anterior a esta búsqueda; qué se buscó está en `busquedas.json`. Esto recorta el balance de financiación, que las mostrará como `null`.

**Límites.** No es una búsqueda exhaustiva: se han leído resúmenes del buscador y solo tres documentos completos o en parte. No se localizaron las memorias de impacto del proyecto de ley de ratios ni del RDL 4/2024. Puede existir alguna estimación que no haya aparecido.

## Cuándo vale una cifra de otra medida (E3)

Regla escrita en la revisión del bloque 19, **conociendo ya las cifras**: misma acción sobre el mismo objeto (o sobre una parte, declarando lo que falta), con la intensidad que fija el programa, sin escalado propio e incremental sobre la base. Con ella entran las dos cifras de arriba. Las descartadas están en el registro (`cifras_descartadas`).

## Cálculo propio (E5)

Los dos documentos que podían dar una banda de error no se han localizado. Ninguna reforma cumple la regla del método, así que **ningún impuesto tiene E5** y no se hacen las pasadas de asignación. El informe de la AEAT no vale para medir el error: el método exige memoria o AIReF publicada antes de la entrada en vigor. El registro queda en `reglas_fijadas`, sin etiqueta `metodo-e5`.

## Resuelto en el bloque 19

- Las dos cifras E3 entran solo en sensibilidad.
- `psoe-229` (21.000 millones) es una transferencia entre administraciones: no se suma como gasto.
- `psoe-088`, `psoe-134b`, `pp-177a` y `pp-177b` no son una deflactación pura ni tienen cifra: siguen `excluida_sin_cifra`.
