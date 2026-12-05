# Fase 1 — Núcleo contable

**Estado:** implementado y probado · **Versión:** `nucleo_contable` 0.1.0 sobre spec-0.2 · **Datos:** `core_v2`

No es un simulador. No calcula ningún año posterior a 2025.

## Uso

```powershell
python -m nucleo_contable                  # imprime el cierre 2025; no escribe ficheros
python -m unittest discover -s tests -v
```

Solo biblioteca estándar.

```python
from nucleo_contable.init_state import load_state_2025
state = load_state_2025()
```

## Módulos

| Módulo | Contenido |
|---|---|
| `schema` | Unidades, tolerancias, errores, `Observation`, `DerivedValue`, `Parameter`, procedencia |
| `init_state` | Verificación del sello y de los originales; estado contable de 2025 y cuentas 1996–2025 |
| `accounts` | PIB en volumen y nominal (`Pd`, `V`, `N`), renta de hogares, indicador operativo |
| `fiscal` | Partidas de ingresos y gastos; funciones estáticas con bases y macro como entradas |
| `debt` | Saldo, saldo primario, intereses, ajuste déficit-deuda, deuda y ratios |
| `checks` | Identidades, clasificadas como contraste de datos o por construcción |

## Cierre 2025 (millones EUR)

| Concepto | Valor |
|---|---|
| PIB | 1.690.012 |
| Ingresos / gastos públicos | 725.655 / 766.296 |
| Saldo (déficit) | −40.641 (−2,40 % PIB) |
| Saldo primario | −209 (−0,01 % PIB) |
| Intereses | 40.432 |
| Deuda 2024 → 2025 | 1.620.578 → 1.698.355 (100,49 % PIB) |
| Ajuste déficit-deuda (residuo) | 37.136 |
| Indicador operativo **provisional** | 10,05 % |

De las 22 observaciones del estado, 9 están marcadas como provisionales por la fuente. Las demás no tienen marca, lo que **no** significa que sean definitivas.

## Qué validan las identidades

| Tipo | Identidades | Qué demuestran |
|---|---|---|
| **Contraste de datos** (3) | PIB por demanda frente a PIB publicado; consumo final frente a hogares más administraciones; ingresos menos gastos frente a B9 | Coherencia entre cifras publicadas por separado. Las series de consumo y PIB proceden del mismo sistema de cuentas: no es una auditoría con fuentes independientes |
| **Por construcción** (6) | Partidas de ingresos y gastos; saldo primario; deuda; renta de hogares; PIB nominal a precios base | Solo que el código no introduce errores. Cada una contiene un residuo o su propia definición |

La deuda de 2025 «cuadra» porque el ajuste déficit-deuda se calcula como residuo. Sin él quedan 37.136 M€ sin explicar.

Tolerancias: 0,1 M€ para identidades con datos de origen (máximo redondeo observado en 1995–2025) y 0,01 M€ para las calculadas por el núcleo.

## El indicador operativo

`100 · (1 − Pc·C / YD)`. El resultado es un `OperationalSavingIndicator`, con `provisional=True` y `comparable_with_official_statistics=False`, que no se pueden desactivar. Mezcla la renta del sector S14 con el consumo de S14+S15 y no incluye el ajuste D8. No debe publicarse como tasa de ahorro ni compararse con `B8G/B6G`.

## Trazabilidad

Cada observación guarda organismo, URL, fichero original, SHA-256, fecha de descarga, actualización declarada por la fuente, periodo, unidad, código y marca de estado.

**Incumplimiento parcial de la regla 3 de `AGENTS.md`:** `publication_date` es `null` en todas las observaciones del núcleo: ninguna fecha de publicación de las series usadas se ha podido verificar. El [registro de fechas](../data/trazabilidad/fechas_publicacion.json) recoge lo verificable ([cierre administrativo](FASE_1_CIERRE_ADMINISTRATIVO.md)). El campo «actualización de la fuente» es `updated` de Eurostat, no una fecha de publicación. La metodología se identifica por el código de la serie, sin una ficha metodológica propia. Los valores derivados guardan la fórmula y los nombres de sus entradas.

## Decisiones de implementación

- **Estado restringido a lo contable.** La tabla de estado de la especificación (§2.1) incluye precios, salarios, tipos y trabajo: pertenecen a fases posteriores y no se cargan. La excepción es `u_2025`, disponible aparte como ancla de calibración de las prestaciones.
- **Sin políticas.** Las funciones de ingresos y gasto no tienen términos `z`. `V` es una entrada de la identidad de precios; no se implementa la fórmula que lo deriva de un cambio de IVA.
- **Sin parámetros incorporados.** Elasticidades y `theta_ben` son argumentos obligatorios sin valor por defecto. Los usados en los tests son arbitrarios.
- **Pensiones:** todo `D62PAY` es un agregado único. COFOG no se carga.
- **Brecha:** `potential_from_gap` exige una fracción como supuesto; el estado no fija ninguna.
- **Cuentas 1996–2025:** se usan para probar identidades. Sus volúmenes están a precios del propio año; solo 2025 coincide con la base del modelo.
- **Sello:** el hash de `core_v2` ignora la diferencia entre finales de línea CRLF y LF. El de los originales es byte a byte.

## Pruebas

| Fichero | Pruebas |
|---|---|
| `tests/test_fase1_nucleo.py` | 38, sobre las funciones reales |
| `tests/test_p0_2_1_spec_checks.py` | 24. Cuentas nominales, indicador, ratios e ingresos usan ya el código real; brecha, cuña de IVA y orden anual siguen como referencias de fases no implementadas |
| `tests/test_p0_2_core.py` | 10, sobre las transformaciones de datos |

Además, en una copia temporal se introdujeron 12 fallos deliberados (signo de la deuda, saldo primario, PIB, cuña de IVA, indicador y su etiqueta, ingresos, prestaciones, potencial, rechazo de ausentes, barrera de 2025 y sello). Los tests detectaron los 12. Es una comprobación puntual, no una medida de cobertura.

## Limitaciones

- Reproducir 2025 no valida el modelo económico: los ratios se calibran con esos mismos datos.
- Las cifras de 2025 pueden revisarse. Cambiar de vintage exige reconstruir `core_v2` y aprobar un nuevo sello.
- El paquete no se instala; se ejecuta desde la raíz del repositorio.
- Los «restos» de ingresos, gastos y renta no tienen interpretación económica.
