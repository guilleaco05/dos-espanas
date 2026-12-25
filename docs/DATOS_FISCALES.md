# Datos fiscales, calculadora y validación

Bloque 15, 24-12-2026. Desarrolla `METODO_E5.md` y `DISENO_FASE_4.md`.

## Resultado

- **La calculadora funciona** para tres categorías: `irpf_deduccion`, `iva_reclasifica` e `is_tipo`. Uso: `python -m calculadora cambio.json`.
- **Tres categorías se retiran** porque no existe la tabla oficial que exigen.
- **Ninguna reforma pasada cumple las cuatro condiciones** del método con lo consultado. Sin error medido no hay banda, y sin banda **no hay cifras E5** para los programas. La calculadora sirve para el laboratorio, con esa advertencia.

## Categorías retiradas

| Categoría | Por qué |
|---|---|
| `irpf_escala_general` | La AEAT publica el IRPF por tramos de **rendimientos**, no de base liquidable |
| `irpf_escala_ahorro` | Lo mismo para la base del ahorro |
| `iva_tipo` | Las bases por tipo del modelo 390 incluyen las ventas entre empresas, que se deducen (al 21 %, 1,48 billones de euros en 2024, frente a 0,69 billones de gasto total de los hogares en la encuesta). Aplicar un cambio de tipo sobre ellas exageraría la recaudación. Este defecto del método no lo vio la revisión de Codex |

Es la consecuencia más importante para la comparación: los cambios de escala del IRPF y de tipos generales del IVA quedan sin cifra propia.

## Datos archivados

`data/raw/fiscal_v1/` (con URL y huella) y `data/processed/fiscal_v1/bases.json`.

| Uso | Fuente | Ejercicio |
|---|---|---|
| Deducciones estatales del IRPF (partidas 547, 549, 552, 560, 562, 567, 607, 608) | AEAT, declarantes del IRPF | 2024 |
| Base imponible positiva de Sociedades por cifra de negocios | AEAT, cuentas consolidadas del IS | 2024 |
| Gasto de los hogares por categoría | INE, EPF (media por persona × población a 1 de enero) | 2025 |

Limitaciones: la encuesta de presupuestos recoge menos gasto que la contabilidad nacional (0,69 billones en total); las deducciones autonómicas y las de actividades económicas con arrastre quedan fuera; no se recalculan límites de cuota.

## Validación por retrocálculo

Inventario cerrado y automático en `data/processed/fiscal_v1/inventario_reformas.json`: 177 modificaciones de las leyes del IRPF, el IVA y Sociedades publicadas entre 2011 y 2025, cada una con su motivo. Las que no tocan los artículos de tipos o deducciones se descartan de forma automática; las que sí, una a una. En los preceptos no enumerados, el descarte se juzga por el objeto de la norma, sin cotejo línea a línea.

Quedan **dos pendientes**, que podrían dar una banda:

| Reforma | Qué falta |
|---|---|
| Sociedades al 23 % para empresas de menos de 1 millón (Ley 31/2022) | La única cifra localizada es una presentación de Hacienda (292 M€), que no es fuente admitida. Consultar el informe de la AIReF sobre el Plan Presupuestario 2023 (su web corta la conexión desde aquí) |
| Aceite de oliva al 4 % (RDL 4/2024) | Localizar la memoria de análisis de impacto normativo y su cifra anual |

Si esos documentos aparecen, se colocan en `data/raw/fiscal_v1/manual/` antes del bloque 18. El registro `metodo-e5` se hace entonces, antes de asignar cualquier medida.

`comparacion/perfiles.py` no se amplía con el nivel E5 mientras no pueda haber ninguna cifra E5.
