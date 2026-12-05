# Demografía y mercado laboral

**Versión:** `motor` 0.7.0 · parámetros de referencia `motor_parametros_v1` · **Salidas experimentales, no validadas.** No son una previsión ni comparan políticas.

> **Motor 0.8.0:** la limitación 1 se aborda en los escenarios con módulo de [pensiones](PENSIONES_Y_SOSTENIBILIDAD.md), que también diagnostica el paro inicial y las horas.

## Uso

```powershell
python -m motor --escenario escenarios/laboral/laboral_central_v1.json
python -m motor --escenario escenarios/laboral/laboral_central_v1.json --salida <carpeta>   # incluye laboral.csv
python scripts/laboral_compara.py       # reescribe resultados/motor_0.7.0/laboral/
python scripts/demografia_descarga.py   # no sobrescribe originales existentes
python scripts/demografia_normaliza.py  # reescribe data/processed/demografia_v1/
```

Sin `--escenario`, `python -m motor` sigue ejecutando el escenario técnico (activos y horas constantes).

## Datos

Originales en `data/raw/demografia/` (11 respuestas con SHA-256, URL y fecha). Derivados en `data/processed/demografia_v1/`; la procedencia por serie está en su `manifest.json`. Descarga: 28-11-2026.

| Serie | Fuente | Periodo | Naturaleza |
|---|---|---|---|
| Población a 1 de enero, edad simple y sexo | Eurostat `demo_pjan` | 2000–2025 | Observado |
| Proyección central y siete variantes | INE, Proyecciones 2026–2076 (tablas 36643 y 36652, 17-06-2026) | 2026–2048 | Proyección oficial |
| Proyección de contraste | Eurostat `proj_25np`, línea base | 2026–2048 | Proyección oficial |
| Tasas de actividad, activos, ocupados y parados | Eurostat `lfsa_argan`, `agan`, `egan`, `ugan` (EPA) | 2000–2025 | Observado |
| Horas totales y ocupados | Eurostat `nama_10_a10_e` | 2000–2025 | Observado (marcas conservadas) |
| Horas semanales por sexo y edad | Eurostat `lfsa_ewhan2` | 2008–2025 | Observado; contexto, no se usa |

En las series de Eurostat la fecha guardada es la **última actualización del dataset**, no la de primera publicación.

**Compatibilidad** (`compatibility.json`):

- En todas las fuentes de población las edades suman los totales publicados. Los quinquenios EPA suman 15–74, salvo redondeo.
- Enlace observado 2025 → INE 2026: población total +0,94 % y 15–74 +1,27 % (2024→2025 total: +1,05 %). Por cohortes va de +3,1 % (20–34) a −1,4 % (70–74). Son fuentes distintas: parte del salto puede ser de medición.
- La población implícita de la EPA (hogares privados) difiere de la residente: en 2024, alrededor de −1 % hasta los 69 años y hasta +3,8 % en 70–74.
- INE frente a Eurostat, 15–74: +0,1 % en 2026, +1,1 % en 2030, +2,3 % en 2047.

## Construcción

```
población[s,g,t] = media de los 1 de enero de t y t+1
M[t]  = Σ tasa[s,g,t] · población[s,g,t]          s = sexo; g = 12 quinquenios 15–74
LF[t] = LF_observado_2025 · M[t] / M[2025]
h[t]  = h_2025 · (1 + crecimiento)^(años desde el inicio de la hipótesis)
ln(LF[t]/LF_2025) = tamaño + composición por sexo y edad + participación
```

- Las tasas actúan como **índice** y el nivel se ancla a los activos observados de 2025 (factor 0,9937). La «tasa de actividad del modelo» (activos / residentes) no es la tasa EPA.
- La población es proyección oficial. **Los activos futuros son un cálculo propio** y van marcados como `supuesto`.
- Edad de trabajar: 15–64. Población potencialmente activa del modelo: 15–74. Se publica también 20–64.
- El bloque llega a 2047; el motor, a 2046.

## Integración

El bloque solo genera series **exógenas** (`labour_force_ths`, `hours_per_worker`, `population_ths`). No lee resultados del motor, así que no hay ciclos. Un escenario lo activa con `labour_block`.

Se conservan sin cambios la ley de Okun, `E = LF·(1−u)`, el potencial `H* = LF·(1−u_n)·h` y el efecto del IRPF sobre los activos (`eps_l`).

**Un cambio de ecuación: la ecuación salarial pasa a ser por hora.**

```
salario por ocupado[t] = salario por ocupado[t−1] · (1 + w) · h[t]/h[t−1]
```

Antes la paga por ocupado no dependía de las horas: al reducirlas bajaba el potencial, pero no la paga, y la distribución de la renta se desplazaba sin límite.

- Con horas constantes no cambia nada: `tecnico_constante_v1` reproduce los resultados 0.6.0.
- `horas_decrecientes_v1`: deuda 2046 de **99,9 % a 114,9 %**. La anomalía «menos horas, menos deuda», atribuida antes solo a la demanda exterior, procedía en buena parte de esto.
- Backtest (horas observadas): con umbral de 0,05 pp de MAE, de 66 celdas mejoran 10 y empeoran 7; de las 69 exteriores, mejoran 15 y empeoran 4. El mayor cambio es en la deuda, hasta unos 0,5 pp menos de error. No se ha ajustado ningún parámetro y esto no valida la ecuación.
- Es una hipótesis: supone que toda variación de horas se traslada a la paga en el mismo año (en un ERTE o un shock transitorio, también).
- El código 0.6.0 está en `resultados/codigo_motor_0.6.0.zip`.

Se añaden tres identidades anuales (36 en total): potencial por oferta, salario por ocupado y activos = ocupados + parados. Los indicadores laborales se escriben aparte, en `laboral.csv`; `results.csv` conserva su formato.

## Hipótesis (ninguna estimada)

| Escenario (`escenarios/laboral/`) | Supuesto |
|---|---|
| `laboral_central_v1` | Tasas EPA 2025 por sexo y edad y horas 2025 constantes (continuidad) |
| `actividad_alta_v1` / `actividad_baja_v1` | ±2 pp (20–54), ±6 pp (55–64), ±4 pp (65–69); rampa 2027–2040; igual para ambos sexos |
| `horas_menos_v1` / `horas_mas_v1` | ∓0,3 % anual desde 2027 |
| `horas_tendencia_v1` | Media observada 2000–2019: −0,229 % anual |
| `central_demanda_coherente_v1` | Central con demanda exterior = activos × horas + 0,6 % de eficiencia |

2026 es común a las hipótesis de actividad y horas. La demanda exterior central sigue siendo 0,6 % fijo; la variante «coherente» es un artificio para aislar la oferta, porque la demanda exterior no depende de la demografía española. Su 0,006 se declara en el escenario y no sigue automáticamente a `g_A`.

Parámetros configurables en `labour_block`: `population_scenario`, `participation.base_years`, `participation.changes`, `hours` (`annual_growth_pct` o `trend_years`, y `start_year`) y `foreign_demand`.

## Resultados (simulados)

### Demografía y trabajo, caso central

| | 2025 | 2030 | 2035 | 2040 | 2046 |
|---|---|---|---|---|---|
| Población, millones | 49,36 | 51,60 | 52,98 | 53,78 | 54,39 |
| 15–64, millones | 32,76 | 34,01 | 34,14 | 33,35 | 32,30 |
| 65+ sobre 15–64, % | 31,5 | 34,4 | 38,5 | 43,7 | 49,6 |
| Activos, miles | 24.811 | 25.735 | 26.021 | 25.707 | 25.091 |
| Ocupados, miles | 22.203 | 22.795 | 23.469 | 23.330 | 22.634 |
| Horas, base CN, millones | 37.063 | 38.052 | 39.177 | 38.944 | 37.783 |

(2025 usa la media de la población observada a 1-1-2025 y la proyectada a 1-1-2026.)

Activos 2025→2046 (100 × log): tamaño de la población 15–74 **+4,68**, composición por sexo y edad **−3,56**, neto +1,12. Máximo en 2035.

| Crecimiento potencial, media anual (log) | 2026–30 | 2031–35 | 2036–40 | 2041–46 |
|---|---|---|---|---|
| Total | 1,26 | 0,76 | 0,39 | 0,24 |
| de ello, activos | +0,73 | +0,22 | −0,24 | −0,40 |

El resto es eficiencia (0,60, supuesto) y capital (−0,07 a +0,05).

### Escenarios en 2046

Cada celda: demanda exterior **0,6 % fijo / coherente con la oferta**.

| Escenario | PIB, miles de M€ 2025 | Paro, % | Brecha, % | Deuda/PIB, % |
|---|---|---|---|---|
| Central | 1.949 / 1.932 | 9,8 / 10,0 | +0,8 / 0,0 | 111,9 / 111,3 |
| Actividad alta | 2.029 / 2.012 | 9,6 / 10,0 | +0,9 / 0,0 | 111,1 / 106,1 |
| Actividad baja | 1.867 / 1.853 | 10,0 / 10,0 | +0,6 / 0,0 | 112,7 / 117,1 |
| Horas +0,3 % | 2.057 / 2.052 | 9,8 / 10,0 | +0,4 / 0,0 | 111,0 / 103,9 |
| Horas −0,3 % | 1.846 / 1.819 | 9,8 / 10,0 | +1,2 / 0,0 | 112,8 / 119,3 |
| Horas, tendencia | 1.870 / 1.845 | 9,8 / 10,0 | +1,1 / 0,0 | 112,6 / 117,3 |

PIB por habitante, central con demanda fija: 34.239 € en 2025 → 35.828 € en 2046 (+4,6 %).

Variantes de población (central, 2046, deuda fija / coherente): migración alta 111,6 / 105,7; migración baja 112,2 / 117,5; **migración nula 116,4 / 149,4** (PIB 1.552 / 1.500); fecundidad alta o baja, casi sin efecto en este horizonte; Eurostat 113,0 / 115,7. Con tasas base 2023–2025 en lugar de 2025 apenas cambia (111,9).

**Estabilidad:** los siete escenarios de la carpeta llegan a 2046 sin avisos con `v1` y `v3`, y superan las identidades. En el central y en el coherente, con `v1`, tres choques en 2027 (demanda −3, activos +2 %, horas −2 %) dejan en 2042–2046 menos del 35 % de su efecto máximo sobre la brecha. No es una demostración general. Tablas completas en `resultados/motor_0.7.0/laboral/`.

## Limitaciones pendientes

1. **El coste fiscal del envejecimiento no está en las cifras.** Las prestaciones siguen al PIB potencial, no a la población de 65+, que pasa de 10,3 a 16,0 millones. Menos activos incluso **reducen** el volumen de prestaciones. Déficit y deuda no sirven para valorar la sostenibilidad. Requiere el módulo de pensiones, no autorizado. El envejecimiento actúa aquí solo por la oferta de trabajo.
2. **La conclusión sobre la deuda depende de la demanda exterior.** Con demanda fija, la inflación compensa y la oferta laboral casi no la mueve; con demanda coherente, la mueve entre 103,9 y 119,3.
3. **2026–2029: paro del 11,4–11,7 % en el central.** La demanda débil del año puente ya estaba en el escenario técnico (PIB 2026 −0,59 %, paro 11,19 %). Con el bloque, el potencial crece además un 1,45 % y la demanda tarda en absorberlo. 2026 no debe leerse como estimación de lo ocurrido.
4. La inmigración no tiene canal propio de demanda ni diferencias de productividad, actividad u horas. La población no responde a la economía.
5. Las tasas constantes ignoran el relevo de cohortes (sobre todo la actividad femenina) y los cambios en la edad de jubilación.
6. `u_n` es constante (10 %) y no depende de la edad. No hay desajuste ni histéresis laboral.
7. Las horas por ocupado no dependen de la composición por sexo, edad o tipo de jornada.
8. Conceptos mezclados: ocupados EPA y horas de Contabilidad Nacional (22.702 frente a 22.203 miles de ocupados en 2025). `horas_totales_modelo` queda un 2,2 % por debajo de las observadas; `horas_totales_base_cn` es un índice anclado a ellas.
9. Siguen abiertas las del [bloque exterior](CIERRE_BLOQUE_EXTERIOR.md) y del [motor](FASE_2_MOTOR_MVP.md).
