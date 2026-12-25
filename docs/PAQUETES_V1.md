# Paquetes de programa v1 (bloque 19)

Fecha: 24-12-2026. Protocolo 1.3. Nada de esto se ha ejecutado al escribirlo.

Ficheros: [`paquetes.json`](../politicas/paquetes_v1/paquetes.json) · [informe de cobertura](../politicas/paquetes_v1/informe_cobertura.md) · [matriz de canales](../politicas/paquetes_v1/matriz_canales.csv) · [batería](../politicas/bateria_v1.json). Código: `comparacion/paquetes.py` y `comparacion/bateria.py`.

## Qué contiene

| | PSOE | PP |
|---|---|---|
| Paquete central | vacío | vacío |
| Paquete de sensibilidad | `psoe-032`: plan de firmes, inversión pública, 185 a 550 millones al año en 2027-2031 | `pp-180`: IVA de alimentos, 1.703 millones al año menos (0,11 % del PIB) |

**Qué saldrá, antes de ejecutar:** con el paquete central no hay diferencia por construcción, y con lo excluido ningún indicador puede pasar de «No concluyente por cobertura». La ejecución solo describirá cómo difieren dos medidas pequeñas. No es una comparación de los programas.

## Decisiones de traducción

| Decisión | Motivo | A quién afecta |
|---|---|---|
| El plan de firmes es E3, no E2 | No es memoria ni presupuesto aprobado. La batería ejecuta también la lectura contraria | PSOE |
| El plan de firmes es inversión (`ig`) | **Clasificación propia**: programa y plan lo llaman inversión y reparar firmes suele alargar la vida de la carretera, pero ninguno lo acredita como inversión en contabilidad nacional. Alternativa en la batería: que no sume capital | PSOE |
| Su calendario es el del plan; en modalidad B se corta en 2030. La batería repite con los cuatro años del programa (407 millones cada uno) y concentrado en 2029-2030 | Protocolo 4.3 y 6 | PSOE |
| El IVA de alimentos se traduce como 1.703/PIB de 2023, constante | Cambio paramétrico con coste estimado. Sensibilidad: euros fijos | PP |
| Su duración se ejecuta temporal y permanente | «Mientras persista la actual crisis»: no determinada | PP |
| La cifra del IVA no cubre carne, pescado ni conservas | No hay estimación admisible de esa parte | PP (magnitud mínima) |
| La cifra del IVA es lo recaudado de menos en 2023, en caja | La rebaja empezó en enero y el IVA se ingresa con desfase: probablemente es menos de un año completo (inferencia propia) | PP (magnitud baja) |
| Las fichas de cotizaciones pasan a `excluida_sin_cifra` | Hay palanca desde el motor 0.10.0 y ninguna cifra | Los dos |
| Deflactar el IRPF (`pp-178`) no se representa en la lectura principal | La base ya lo supone en las dos economías | PP no puede diferenciarse; PSOE recibe el supuesto sin proponerlo. Es la omisión más grande conocida: unos 8.300 millones al año en 2030 |
| A = PP, B = PSOE | Orden alfabético; invertirlo intercambia los resultados | — |

## Lecturas alternativas

Se informan aparte y no cuentan para las etiquetas de la batería.

- `psoe-032_como_central`: el plan de firmes cuenta como cifra central.
- `base_sin_deflactar`: las dos economías parten sin deflactar el IRPF y el paquete del PP lo deflacta. Las cifras acumuladas salen de la AIReF.

## Barreras antes de ejecutar

La batería exige las huellas del registro y que motor, código, datos y políticas sigan como en la etiqueta `bateria-congelada`. Deuda y déficit no pasan de «No concluyente por cobertura».

## Límites

- La segunda revisión de las fichas no es independiente.
- La búsqueda de costes no es exhaustiva y no hay ninguna E5.
- La base común no incluye la legislación identificada y sin cuantificar.
- Solo el partido que gobernaba podía tener planes ministeriales sobre sus propuestas.
- Antes de congelar se simularon paquetes inventados con los mismos instrumentos; los reales, no.
