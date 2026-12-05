# Fase 2 / 2.1 — Motor económico

> **Motor 0.8.0:** módulo opcional de pensiones. Ver [PENSIONES_Y_SOSTENIBILIDAD.md](PENSIONES_Y_SOSTENIBILIDAD.md).

> **Motor 0.7.0:** la ecuación salarial pasa a ser por hora y hay un bloque demográfico y laboral. Ver [DEMOGRAFIA_Y_MERCADO_LABORAL.md](DEMOGRAFIA_Y_MERCADO_LABORAL.md).

> **Motor 0.6.0:** cambian las ecuaciones de salarios, precios y brecha salarial, y la configuración de referencia es `motor_parametros_v1`. Ver [CIERRE_BLOQUE_EXTERIOR.md](CIERRE_BLOQUE_EXTERIOR.md).

> Actualizado por [FASE_2_2_SECTOR_EXTERIOR.md](FASE_2_2_SECTOR_EXTERIOR.md) (motor 0.4.0): retardo del comercio, parámetros exteriores y resultados. Lo que sigue describe el motor 0.3.0.

**Versión:** `motor` 0.3.0 · parámetros `motor_parametros_v1` · **Salidas experimentales, no validadas.** No son una previsión de España ni permiten comparar políticas de partidos.

## Uso

```powershell
python -m motor                                           # escenario técnico; no escribe ficheros
python -m motor --salida resultados/tecnico_constante_v1 --sensibilidad --esquinas 1000
python -m motor --comparar escenarios/*.json --salida resultados/comparacion_supuestos_v1   # con y sin capital
python -m motor --backtest --salida resultados/backtest_v1
python -m unittest discover -s tests -v
```

`--sin-capital` apaga `alpha_g` y `alpha_p`. Un escenario nuevo es un JSON en `escenarios/`; con `"extends"` solo declara las series que cambia: activos, horas, demanda e inflación exterior, tipos externos, ajuste déficit-deuda y transferencia extraordinaria. `tecnico_constante_v1` (activos y horas constantes) es un **supuesto técnico**. El capital inicial teórico, `I·(1+g_A)/(δ+g_A)`, es una **hipótesis** (P1-C).

`resultados/experimental_base_v0/` conserva la salida del motor 0.2.0, con su escenario y sus parámetros. Su código no está en Git: no se puede volver a ejecutar desde el repositorio.

## Ecuaciones que cambian respecto a spec-0.2 y al motor 0.2.0

| Bloque | Antes | Ahora |
|---|---|---|
| PIB | `Y = Y*(1+x)`, `x = ρ·x[t−1] + impulso` | `Y = C+G+IP+IG+EXIST+X−M`; `x = Y/Y* − 1` es un resultado. PIB y consumo se resuelven a la vez por punto fijo; sin convergencia, error |
| Multiplicadores | `ρ_x`, `m_g`, `m_ig`, `m_iva`, `m_irpf`, `m_is`, `m_X`, `η_r` impuestos | Eliminados: emergen de renta, importaciones e inversión |
| Exportaciones | tasa exógena | `X = X₀·F^eps_xd·q[t−1]^(−eta_x)`; `F` demanda exterior, `q = Pd/Pf` |
| Importaciones | residuo | `M = M₀·(Z/Z₀)^eps_md·q[t−1]^(eta_m)`; `Z = Σ ω_k·F_k` (contenido importado de cada componente) |
| Cuña de IVA | `V = 1 + chi·(Y₀/C₀)·z` | `V = 1 + chi·z·Y/C`: el precio recauda exactamente `chi·T` |
| Renta no salarial de hogares | `z_hog·PIB_d` | `h·(PIB_d − COMP − (1−chi)·T_IVA) − h·T_IS`; `h` = 36,5 % calibrado en 2025 |
| Sociedades | base `PIB_d` | base `PIB_d − (1−chi)·T_IVA` |
| Inversión privada | — | añade `−iota_cf·Δ(beneficio retenido perdido por IVA)` |
| Paro | Okun | añade `+eps_uw·(crecimiento de W/Pd − g_A)[t−1]` |
| Ingresos | `R₀·(B/B₀)^e` | `R₀·T^elas_lr·(B/(B₀·T))^e`, con `T = Pd·Y*/Y*₀` |
| Gasto extraordinario | salía sin receptor | transferencia a hogares |
| `shock_D` | impulso sobre la brecha | gasto privado autónomo de un año |

Identidad nueva por rentas: `PIB_nom = COMP + T_IVA + excedente`. Cada año se comprueban 30 identidades.

Parámetros nuevos, **todos H** salvo `h` (C): `eps_xd` 1,0 · `eta_x` 0,8 · `eps_md` 1,0 · `eta_m` 0,5 · `import_rel_g/i/x` 0,3/1,3/1,2 · `eps_uw` 0,2 · `iota_cf` 1,5 (igual a `iota_cit`) · `elas_lr` 1,0 · `margin_household_share_offset` 0. Rangos en el JSON. No hay tablas input-output ni series exteriores en el repositorio.

## Comportamiento

**Exportaciones.** Shock de demanda exterior del +5 % en 2027, en M€ de 2025 salvo paro y deuda:

| X | M | C | IP | PIB | Paro | Deuda/PIB |
|---|---|---|---|---|---|---|
| +31.771 | +16.004 | +7.299 | +14.716 | +38.078 | −1,11 pp | −3,16 pp |

Después, la mayor inflación resta competitividad y el PIB queda algo por debajo de la base durante varios años.

**Multiplicadores resultantes** (% de PIB por pp de política):

| | 2027 | Pico | 2035 |
|---|---|---|---|
| Consumo público | 1,27 | 1,55 | 0,07 |
| Inversión pública (efectiva 0,4 en 2027) | 0,46 | 1,11 | 0,37 |
| IVA | −0,66 | −0,69 | −0,35 |
| IRPF | −0,69 | −0,81 | −0,28 |
| Sociedades (efectivo 0,5 en 2027) | −0,28 | −0,56 | −0,20 |

La brecha vuelve hacia cero por competitividad, en unos 8–10 años y con un ciclo amortiguado.

**Incidencia de impacto del IVA** (+1 pp en 2027; % de la recaudación ex ante):

| `chi` | Consumidores (precio) | Hogares propietarios | Beneficio retenido | Hacienda (menos Sociedades) |
|---|---|---|---|---|
| 0,3 | 30,0 | 25,6 | 42,2 | 2,2 |
| 0,7 (T = 17.765 M€) | 70,0 | 11,0 | 18,1 | 1,0 |
| 1,0 | 100 | 0 | 0 | 0 |

Con `chi` = 0,7 en 2027: IPC +1,20 pp, deflactor del PIB +0,62 pp, consumo −1,09 %, inversión −1,68 %, PIB −0,66 %. La recaudación total sube 13.138 M€, menos que la ex ante, porque las bases caen.

**Es incidencia de impacto, no final.** En 2046 el nivel de precios de consumo queda en −0,05 % frente a la base: la cuña sigue, pero el precio interior ha caído un 1,32 %.

## Deuda

**Por qué importaba 0,9 frente a 1 (motor 0.2.0).** La base de cotizaciones se multiplicaba por 1,748 hasta 2046, sobre todo por precios. La elasticidad sobre el nivel nominal reducía el tipo efectivo como 1,748^(−0,1) = 0,946 sin cambio normativo. De los 8,5 pp de deuda: recaudación acumulada perdida 7,0; intereses 2,1; retroalimentación macro −0,7; PIB nominal 0,1. La elasticidad se había orientado con variaciones anuales y se aplicaba a la tendencia. Ahora actúa solo sobre la desviación de la tendencia.

**La palanca no ha desaparecido:** ahora es explícita en `elas_lr`, que es una hipótesis.

Deuda/PIB 2046, base **112,0** (variación 2025–2046: intereses +67,0; crecimiento nominal −56,1; déficit primario +0,5):

| Motor | Valores | Deuda |
|---|---|---|
| Elasticidad de cotizaciones | 0,8 / 0,9 / 1,0 | 112,0 en los tres |
| Elasticidad de Sociedades | 2,0 | 112,3 |
| `elas_lr` | 0,95 / 1,05 | 124,3 / 99,9 |
| Tipos externos | −1 / +1 / +2 pp | 94,8 / 132,5 / 156,9 |
| `g_A`, demanda exterior fija | 0,2 % / 1,0 % | 113,8 / 110,2 |
| `g_A`, demanda exterior coherente | 0,2 % / 1,0 % | 123,8 / 101,5 |
| Transferencia extraordinaria (déficit primario) | −1 / +1 % PIB | 91,9 / 132,7 |
| Ajuste stock-flujo | −1 / +0,42 / +1 % PIB | 87,0 / 122,8 / 138,0 |
| Prima `sigma_d` | 0 / 0,05 | 110,5 / 114,7 |

Escenarios conjuntos «plausibles» (juicio del proyecto): favorable 98,1; adverso 151,9; adverso con +1 % de transferencia 175,8. Extremos: el adverso llega a 360,9 con senda explosiva; el favorable es inviable por tipo negativo. Uno a uno, lo que más pesa es la brecha inicial (−6,5 / +13,3) y `elas_lr` (±12).

De 1.000 esquinas (todos los parámetros en un extremo, elegidas por hash): 874 ejecutables (802 sin avisos, 26 con avisos, 46 con deuda explosiva), con deuda entre 5 % y 346 % y mediana 118 %; 121 rechazadas por `ω + ψ·ι ≥ 1`; 5 inviables (3 por tipo negativo, 1 por paro fuera de rango, 1 sin solución). No son probabilidades.

## Backtest condicional

**Impuesto desde fuera:** activos, horas, exportaciones reales, consumo e inversión públicos reales (la inversión, deflactada con el deflactor del PIB), tipo a 10 años y ajuste déficit-deuda. **No valida** la ecuación de exportaciones ni los precios relativos (`eta_x = eta_m = 0`). No mide capacidad de predicción: la referencia ingenua (media histórica previa para tasas; último valor para paro y ratios) no dispone de esa información.

**Calibración y validación:** las razones salen del año inicial. Los parámetros centrales se eligieron mirando datos hasta 2025, así que **ninguna ventana es una validación limpia**. No se ha ajustado ningún parámetro tras ver los errores.

Variante central. MAE en pp / sesgo (modelo − observado) / razón de RMSE frente a la ingenua:

| Variable | 2010–13 (estrés) | 2014–19 (desarrollo) | 2022–25 (reservada) |
|---|---|---|---|
| Crecimiento del PIB | 1,76 / +1,76 / 0,44 | 0,39 / −0,24 / 0,48 | 0,38 / +0,03 / 0,18 |
| Paro | 7,60 / −7,60 / 1,44 | 1,61 / −1,61 / 0,20 | 0,11 / +0,10 / 0,04 |
| Deflactor del PIB | 1,52 / +1,52 / 0,53 | 1,73 / +1,73 / 1,15 | 1,39 / −0,94 / 0,65 |
| IPC | 0,70 / −0,61 / 1,15 | 1,92 / +1,92 / 0,92 | 1,71 / −1,00 / 0,80 |
| Importaciones | 2,44 / +1,01 / 0,38 | 2,03 / −1,62 / 1,25 | 1,44 / +0,05 / 0,65 |
| Deuda/PIB | 4,54 / −4,54 / 0,17 | 1,26 / −1,24 / 0,78 | 8,12 / +8,12 / 0,74 |
| Variables con RMSE menor que la ingenua | 8 de 11 | 7 de 11 | 10 de 11 |

- **Peor que la ingenua:** ingresos/PIB en las tres ventanas (los cambios fiscales no se modelan); en 2014–19, también consumo (razón 1,59), importaciones y deflactor.
- **Años difíciles:** PIB en 2010; paro en 2013; precios en 2019 y 2022 (no hay energía); importaciones en 2023.
- **Importaciones aisladas** (con componentes observados): 2010, +1,0 frente a +6,2 observado; 2014, +3,0 frente a +6,8; 2017, +4,5 frente a +6,7; 2023, +2,8 frente a −0,1. En expansión suelen quedarse cortas.
- **El buen paro de 2022–25 no es evidencia:** `u_n` = 10 % está junto al paro final observado. Con `g_A` y `u_n` calculados solo con datos previos, el MAE pasa a 2,47. Esa variante tampoco es creíble en `u_n` (17,9–22 %), porque el paro empieza en 2009; en 2014–19 solo supera a la ingenua en 4 de 11.
- Ventanas de 4–6 años, datos revisados y no los disponibles en cada momento.

Detalle anual en `resultados/backtest_v1/`.

## Pruebas

202 de 202. Las 79 de Fase 1 y datos no cambian. De las 75 del motor 0.2.0 se adaptaron las que comprobaban mecanismos retirados (multiplicadores, `ρ_x`, importaciones residuales, series y parámetros antiguos), y la de la limitación del IVA describe ahora el comportamiento actual. Hay 48 nuevas en `tests/test_fase21_estabilizacion.py`. En copias temporales, las pruebas del motor detectaron 14 de 17 fallos deliberados; los otros 3 se detectaron tras añadir sus pruebas.

## Problemas pendientes

1. **Exógenos incoherentes dominan inflación y deuda.** Si la demanda exterior no acompaña al potencial, se ajusta el precio interior. Por eso, con horas decrecientes la deuda **baja** (98,1 frente a 112,0): la demanda sobra, sube la inflación y crece el PIB nominal. Las variantes de activos, horas y `g_A` no deben leerse sin ese supuesto.
2. **IVA y salarios:** tras +1 pp, `W/Pd` queda un 0,92 % por encima; ahora lo paga el excedente, pero el paro solo sube temporalmente porque vuelve a `u_n`.
3. **Canal de caja asimétrico:** el beneficio retenido que se pierde por IVA reduce la inversión; el que se pierde por subidas salariales, no.
4. **Sin relación de intercambio ni BCE:** exportaciones e importaciones usan `Pd`; el precio exterior solo afecta a los volúmenes.
5. **Parámetros comerciales H** sin estimación; la velocidad de ajuste de la brecha depende de ellos.
6. **Multiplicadores no validados:** el del consumo público (pico 1,55) está en la parte alta y depende de `iota_y`, orientado con FBCF total.
7. `elas_lr` carece de respaldo: hacen falta cambios normativos separados.
8. Sin pensiones, envejecimiento, vivienda, regla fiscal ni efectos productivos del consumo público (P1-B).
