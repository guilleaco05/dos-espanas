# Fase 2.2 — Integración del sector exterior

**Versión:** `motor` 0.4.0 · `motor_parametros_v2` · **Salidas experimentales, no validadas.**

> Documento histórico: describe `v2`. Estado vigente en [CIERRE_BLOQUE_EXTERIOR.md](CIERRE_BLOQUE_EXTERIOR.md).

## Fallo abierto: leer antes de usar resultados

Las elasticidades estimadas salen de **variaciones anuales** y el motor las aplica a **niveles** durante 20 años o más. Con `eps_md` distinto de 1 no hay senda de crecimiento equilibrado:

- En el escenario técnico, en 2046 la inflación es del 1,82 % (ancla: 2 %) y la brecha del −0,38 %.
- En una prueba de estrés de 120 años, el peso de las importaciones sobre el PIB sigue subiendo y el ciclo deja de amortiguarse. Con `eps_xd = eps_md = 1` se amortigua.
- Cuatro pruebas de mecanismo (ancla de precios, amortiguación, retorno de la brecha tras un shock y tras una política) **no se cumplen con `v2`**. Conservan sus umbrales, pero se ejecutan con las elasticidades anteriores. `KnownLimitationOfEstimatedElasticities` registra el fallo.

El protocolo de estimación no exigía esta propiedad; fue un defecto de su diseño. **Pendiente de decisión:** (a) volver a las elasticidades unitarias como valor central y dejar las estimadas como sensibilidad, o (b) separar en la ecuación la respuesta anual de la de largo plazo. Ninguna se ha aplicado. `v2` no debe usarse para conclusiones de largo plazo.

## Datos y transformación

`scripts/exterior_transforma.py` genera `data/processed/exterior_model_v1/` (con hashes) a partir de `exterior_v1`, tras comprobar que coincide con los originales. El motor solo accede por `motor/exterior.py`.

| Serie | Uso |
|---|---|
| OCDE `XMKT` | Demanda exterior `F`; indexada al año inicial |
| BCE `H03.NRD0` | Competitividad principal; subida = pérdida |
| BCE `H03.NRC0` | Sensibilidad |

`XMKT` es solo una aproximación: las importaciones de cada socio incluyen sus compras a España, y las crisis comunes mueven a la vez demanda y oferta. Los pesos son de 2021.

## Ecuaciones y retardo

`X = X₀·F^eps_xd·(q[t−1]/q[t0−1])^(−eta_x)` · `M = M₀·(Z/Z₀)^eps_md·(q[t−1]/q[t0−1])^(eta_m)`

**Corrección:** las exportaciones e importaciones del año inicial ya respondían a `q[t0−1]`. Antes el motor suponía `q[t0−1] = q[t0]` y perdía el último cambio. Ahora usa el observado (REER 2025/2024 = +1,8 % con `NRD0`).

- **Hacia delante:** `q = Pd/Pf` es endógeno. `Pf` crece según el supuesto `foreign_inflation_pct` (2 %). Del REER histórico solo entra la razón 2025/2024, como condición inicial.
- **Backtest:** `Conditioning.relative_price` impone `q` observado. El motor lo rechaza después de 2025.
- **Demanda futura:** 0,6 % anual, **supuesto técnico provisional**. No se sustituye por el 3,43 % histórico de `XMKT`.
- Nueva identidad: ecuación de exportaciones (31 en total).

## Estimación

Protocolo y regla de adopción en `parametros/protocolo_estimacion_exterior_v1.json`, fijados antes de calcular coeficientes (ya se habían visto trayectorias y correlaciones). El orden no queda acreditado por Git, porque no hay commits. Resultados completos en `estimacion_exterior_v1.json` (`python scripts/exterior_estima.py`).

MCO en diferencias logarítmicas, errores Newey-West (2 retardos), intervalos al 95 %. Con el retardo quedan **24 observaciones** (2002–2025), y 20 sin 2009 y 2020–2022.

| `NRD0` | Completa, con constante | Sin excepcionales | Sin constante | Dejando un año fuera | Central `v2` |
|---|---|---|---|---|---|
| `eps_xd` | 1,30 [0,71; 1,89] | 0,72 [0,34; 1,09] | 1,16 | 1,01–1,52 | **1,30 (E)**, antes 1,0 |
| `eta_x` | 0,45 [0,16; 0,73] | 0,37 [0,14; 0,60] | 0,44 | 0,38–0,57 | **0,45 (E)**, antes 0,8 |
| `eps_md` | 1,48 [0,99; 1,97] | 1,53 [0,97; 2,09] | 1,47 | 1,27–1,80 | **1,48 (E)**, antes 1,0 |
| `eta_m` | 0,13 [−0,31; 0,57] | 0,18 [−0,21; 0,57] | 0,13 | 0,01–0,28 | **0,5 (H)**, sin cambio; rango 0–1,2 |

- **E** es una estimación reducida, **no causal**.
- **`eps_xd` es frágil:** cumple la condición de estabilidad por 0,005 (diferencia 0,585; límite 0,590), y quitar cuatro años la reduce casi a la mitad.
- La regresión de exportaciones tiene una constante de −1,54 pp (intervalo −4,13; 1,05) que el motor no tiene.
- En importaciones, sin años excepcionales, hay autocorrelación (Durbin-Watson 1,00).
- Con `NRC0`: `eps_xd` 1,29, `eta_x` 0,41, `eps_md` 1,50, `eta_m` 0,04.
- **Intensidades importadoras:** `import_rel_g/i/x` siguen como H (0,3 / 1,3 / 1,2); no están identificadas. En sus rangos, `eps_md` va de 1,44 a 1,55 y `eta_m` de 0,05 a 0,19.

## Resultados: escenario técnico

Sin cambios de política. Cifras de PIB en millones de euros de 2025. «Solo retardo» usa los parámetros `v1`.

| | Anterior | Solo retardo | `v2` |
|---|---|---|---|
| PIB 2026 (crecimiento) | 1.698.974 (+0,53 %) | 1.680.089 (−0,59 %) | 1.686.345 (−0,22 %) |
| PIB 2046 | 1.912.349 | 1.910.496 | 1.898.890 |
| Paro 2026 / 2046 | 10,65 / 10,00 | 11,20 / 10,03 | 11,02 / 9,98 |
| IPC 2046 | 2,05 | 2,06 | 1,82 |
| X/PIB · M/PIB 2046 | 36,7 · 32,5 | 36,6 · 32,6 | 38,9 · 34,8 |
| Deuda/PIB 2035 / 2046 | 106,4 / 112,0 | 109,5 / 114,6 | 110,9 / 121,8 |

El crecimiento negativo de 2026 depende del supuesto de demanda del 0,6 %; **no es una previsión**.

| Sensibilidad | PIB 2046 | Deuda/PIB 2046 |
|---|---|---|
| `v2` | 1.898.890 | 121,8 |
| `v2` con `eps_xd` = 1,0 | 1.890.949 | 126,5 |
| `v2` con `eps_md` = 1,0 | 1.922.072 | 109,6 |
| `v2` con `eta_x` = 0,8 | 1.901.595 | 120,4 |
| Coeficientes sin constante | 1.881.074 | 127,8 |
| Coeficientes sin años excepcionales | 1.857.844 | 140,0 |
| `NRC0`, mismos parámetros | 1.899.005 | 121,4 |
| `NRC0`, coeficientes `NRC0` | 1.879.321 | 126,5 |

Detalle en `resultados/integracion_exterior_v1/comparacion.csv`. En los «coeficientes» cambian los cuatro, incluido `eta_m`.

**Extremos:** de 1.000 combinaciones, 875 son ejecutables y 85 tienen deuda explosiva (antes 874 y 46). La mediana es 125 % (antes 118) y el máximo 6.788 % (antes 346 %). Las tres que superan el 400 % tienen `eps_md` en su máximo; limitarlo a 1,3 en un diagnóstico baja el máximo a 1.179 %, así que explica una parte, no todo. Hay combinaciones sin sentido económico (en la peor, inflación del −18 % y tipo del 159 %); no se recortan. No son probabilidades.

## Backtest

**Las ventanas están dentro de la muestra de estimación: no validan nada.** Además, consumo e inversión pública, activos, horas, tipo y ajuste déficit-deuda siguen impuestos.

Error absoluto medio en pp, con `XMKT` y `q` observados y exportaciones calculadas (PIB · deuda):

| Variante | 2010–13 | 2014–19 | 2022–25 |
|---|---|---|---|
| `NRD0`, `v2` | 2,87 · 7,77 | 0,47 · 0,81 | 1,60 · 16,04 |
| `NRD0`, parámetros anteriores | 3,16 · 8,43 | 0,56 · 2,68 | 1,97 · 12,86 |
| `NRD0`, sin excepcionales | 1,47 · 2,41 | 1,32 · 7,75 | 1,92 · 21,30 |
| `NRC0`, mismos parámetros | 2,35 · 6,56 | 0,62 · 1,14 | 1,26 · 17,25 |

Ninguna variante gana en todas las ventanas. No se ha elegido nada por estos errores.

En el backtest condicional anterior (exportaciones impuestas), al pasar de `v1` a `v2`, el MAE del PIB baja en 2010–13 (1,76 → 1,57) y sube en 2014–19 (0,39 → 0,93) y 2022–25 (0,38 → 1,06). El de la deuda en 2022–25 pasa de 8,12 a 14,72.

## Pruebas

245 de 245. Se añaden pruebas de transformaciones, retardo, signos, identidades, backtest, estimación y la limitación abierta. Cambios en pruebas anteriores:

- La que prohibía usar datos exteriores exige ahora un único módulo de acceso.
- El recuento de identidades pasa de 30 a 31.
- Se admite la etiqueta E.
- La reproducción de resultados apunta a `tecnico_constante_v2`.
- Las cuatro pruebas de mecanismo usan las elasticidades anteriores (ver arriba).

## Reproducción

```powershell
python scripts/exterior_transforma.py
python scripts/exterior_estima.py
python -m motor --salida resultados/tecnico_constante_v2 --sensibilidad --esquinas 1000
python -m motor --comparar escenarios/*.json --salida resultados/comparacion_supuestos_v2
python -m motor --backtest --salida resultados/backtest_v2
python scripts/exterior_compara.py
python -m unittest discover -s tests
```

Los resultados `v1` se conservan. El motor actual con `--parametros parametros/motor_parametros_v1.json` **no** los reproduce, por la corrección del retardo; sin ella (caso `sin_correccion_de_retardo_v1`) coinciden en las cifras comparadas.
