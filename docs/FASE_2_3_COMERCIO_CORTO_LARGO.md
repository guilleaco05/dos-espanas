# Fase 2.3 — Comercio con elasticidades de corto y largo plazo

**Versión:** `motor` 0.5.0 · `motor_parametros_v3` · **Salidas experimentales, no validadas. Ningún parámetro del comercio es causal.**

> **Documento histórico (`motor` 0.5.0).** El estado vigente, con `v1` como referencia y pruebas reformuladas, está en [CIERRE_BLOQUE_EXTERIOR.md](CIERRE_BLOQUE_EXTERIOR.md). Las cifras de abajo son anteriores a la corrección salarial.

## Estado

- **Conseguido:** los ratios comerciales dejan de divergir y, a muy largo plazo, el modelo converge como la referencia unitaria.
- **No conseguido:** a 2046, `v3` **no supera las cuatro pruebas de comportamiento** con sus umbrales originales. La referencia unitaria (`v1`) sí las supera. Una quinta, sobre `pi_obj`, tampoco se cumple.
- `v3` es la configuración por defecto. `--parametros parametros/motor_parametros_v1.json` vuelve a la referencia.

## Mecanismo

Corrección de error en `motor/demand.py` (`trade_adjustment`) y `motor/engine.py`:

```
senda de largo plazo   ln X* = ln X0 + eps_xd_lr·ln F − eta_x_lr·ln p
                       ln M* = ln M0 + eps_md_lr·ln(Z/Z0) + eta_m_lr·ln p
volumen                ln X = ln X* + dX          ln M = ln M* + dM
desviación             dX = (1−lambda_x)·dX[t−1] + (eps_xd−eps_xd_lr)·Δln F − (eta_x−eta_x_lr)·Δln p
                       dM = (1−lambda_m)·dM[t−1] + (eps_md−eps_md_lr)·Δln Z + (eta_m−eta_m_lr)·Δln p
```

`p = q[t−1]/q[t0−1]`; `F` demanda exterior; `Z` demanda ponderada por contenido importado.

- El primer año responde exactamente con las elasticidades de corto plazo.
- Un shock temporal no deja desviación permanente en la ecuación.
- Con demanda creciendo a tasa constante `g`, `d` tiende a `(corto − largo)·ln(1+g)/lambda` (si el precio es estable): un desplazamiento constante, no una deriva.
- `dX = dM = 0` en el año inicial. Es una **hipótesis**: 2025 se supone sobre la senda.
- El shock transitorio de demanda exterior entra en `F` efectiva.
- Controles anuales nuevos: la recursión de `dX` y `dM` (33 identidades).
- Indicadores nuevos: senda de largo plazo y desviación respecto a ella.

## Parámetros `v3`

| | Corto plazo | Largo plazo |
|---|---|---|
| `eps_xd` | 1,30 · estimación **provisional**, frágil | 1,0 · H |
| `eta_x` | 0,45 · estimación **provisional** | 0,8 · H |
| `eps_md` | 1,48 · estimación **provisional** | 1,0 · H |
| `eta_m` | 0,5 · H | 0,5 · H |

`lambda_x = lambda_m = 0,3` (H, rango 0,1–1). Todos los valores nuevos se fijaron antes de ejecutar y no se han ajustado después.

- **Las elasticidades de demanda de largo plazo iguales a 1 son una hipótesis, no una evidencia.** Sus rangos no se abren, porque con otro valor no hay crecimiento equilibrado.
- **En precios,** el largo plazo toma los valores de la referencia unitaria. Se ha interpretado que «elasticidades unitarias» se refería a la demanda; abajo está la alternativa con precios en 1.
- La estimación de corto plazo procede de diferencias con constante. No es un modelo de corrección de error: `lambda` y el largo plazo no se han estimado.
- `v1` y `v2` no se modifican. Al cargarlos, y solo con esos dos identificadores, el ajuste queda desactivado (`lambda = 0`). En cualquier otro fichero, un parámetro ausente es un error. `v2` y la comparación anterior se reproducen.

## Trayectorias: escenario técnico

| | Referencia `v1` | Una elasticidad `v2` | Corto/largo `v3` |
|---|---|---|---|
| PIB 2026 (M€ 2025) | 1.680.089 | 1.686.345 | 1.686.345 |
| PIB 2035 | 1.785.519 | 1.768.924 | 1.773.280 |
| PIB 2046 | 1.910.496 | 1.898.890 | 1.918.276 |
| Brecha 2046, % | −0,03 | −0,38 | +0,39 |
| Paro 2046, % | 10,03 | 9,98 | 9,83 |
| IPC 2046, % | 2,06 | 1,82 | 2,22 |
| X/PIB 2046, % | 36,6 | 38,9 | 37,0 |
| M/PIB 2046, % | 32,6 | 34,8 | 32,9 |
| Deuda/PIB 2035 · 2046, % | 109,5 · 114,6 | 110,9 · 121,8 | 111,2 · 115,0 |

La referencia incluye la corrección del retardo de la Fase 2.2. El motor 0.3.0, sin ella, daba una deuda de 112,0 en 2046. En 2046, las exportaciones de `v3` están un 0,8 % sobre su senda y las importaciones un 1,0 %.

## Las cuatro pruebas de comportamiento

| Métrica y umbral | `v1` | `v2` | `v3` |
|---|---|---|---|
| 1. Shock de demanda: efecto en 2030 (< −3,0) | −3,58 ✔ | −2,63 ✘ | −2,64 ✘ |
| 1. Resto en 2046 sobre el de 2030 (< 0,10) | 0,05 ✔ | 0,03 ✔ | 0,08 ✔ |
| 2. Política permanente: mayor brecha en 2046 (< 0,10) | 0,05 ✔ | 0,18 ✘ | 0,20 ✘ |
| 3. IPC 2046 (2,0 ± 0,1) | 2,06 ✔ | 1,82 ✘ | 2,22 ✘ |
| 4. Estrés, amplitud en los años 46–60 (< 0,05) | 0,024 ✔ | 0,561 ✘ | 0,068 ✘ |
| 4. Estrés, amplitud en los años 106–120 | 0,013 | 0,634 | 0,013 |

- **Prueba 1:** el tamaño del efecto lo fija la respuesta de corto plazo. Con `eps_md` = 1,48, parte mayor del shock se va en importaciones y el efecto en el PIB es menor que el propio shock. `lambda` apenas lo cambia (−2,63 a −2,64). El umbral de −3,0 expresa un multiplicador mayor que 1, una propiedad del modelo anterior y no una condición de estabilidad. El shock sí se desvanece.
- **Prueba 2:** en `v3`, IVA, IRPF, gasto e inversión pública superan 0,10 (0,17; 0,12; 0,16; 0,20); Sociedades queda en 0,096.
- **Pruebas 2 a 4:** `v3` converge más despacio. **Corrección:** aquí se atribuía sobre todo al precio de exportación. Una descomposición posterior mostró que separar corto y largo plazo en la demanda frena de forma parecida, y que una respuesta al precio permanentemente débil no frenaba la amortiguación en esa prueba.
- **`pi_obj`:** un ancla más alta sube la inflación media y el nivel de precios, pero la prueba mira solo 2046, y ese año cae en otra fase del ciclo. **Corrección:** la explicación era incompleta. Con la inflación exterior sin cambiar, `pi_obj` no fija la inflación de largo plazo.

### Convergencia (estrés de 240 años, datos ficticios)

| Peso sobre el PIB, año 60 → 240 | `v1` | `v2` | `v3` |
|---|---|---|---|
| Exportaciones | 36,6 → 36,7 | 43,4 → 76,6 | 37,0 → 37,0 |
| Importaciones | 32,6 → 32,4 | 39,6 → 73,6 | 32,9 → 32,8 |

En `v3` la inflación interior vuelve al 2 % y la amplitud cae hasta el mismo suelo que en la referencia. Esto **no sustituye** a las pruebas a 2046.

## Sensibilidad (no se ha elegido ningún valor con ella)

| 2046 | IPC | Deuda/PIB | Mayor brecha tras política | Amplitud 46–60 |
|---|---|---|---|---|
| `v3` (`lambda` 0,3) | 2,22 | 115,0 | 0,20 | 0,068 |
| `lambda` 0,1 | 2,10 | 117,8 | 0,23 | 0,024 |
| `lambda` 0,6 | 2,16 | 114,4 | 0,11 | 0,049 |
| `lambda` 1,0 | 2,11 | 114,5 | 0,07 | 0,037 |
| Precios a largo plazo = 1 | 2,33 | 112,4 | 0,29 | 0,569 |
| Precios a largo = corto | 2,12 | 116,0 | 0,21 | 0,021 |

**Ninguna variante probada supera las cuatro.** Todas fallan el tamaño del shock y el IPC de 2046. Los ratios comerciales de 2046 se mantienen entre 36,7–37,6 % (X) y 32,7–33,5 % (M).

**Extremos:** de 1.000 combinaciones, 856 son ejecutables y 71 tienen deuda explosiva; el máximo es 569 % (en `v2`: 875, 85 y 6.788 %). Al haber más parámetros, las esquinas muestreadas no son las mismas. No son probabilidades.

## Backtest

Dentro de la muestra de estimación: **no valida**. Error absoluto medio en pp, `NRD0` con comercio calculado (referencia · `v2` · `v3`):

| | 2010–13 | 2014–19 | 2022–25 |
|---|---|---|---|
| Exportaciones | 1,72 · 2,21 · 1,74 | 1,20 · 1,17 · 0,81 | 3,11 · 2,25 · 2,31 |
| Importaciones | 2,05 · 1,90 · 1,29 | 2,09 · 1,75 · 1,50 | 2,07 · 0,93 · 0,87 |
| PIB | 3,16 · 2,87 · 2,92 | 0,56 · 0,47 · 0,44 | 1,97 · 1,60 · 1,61 |
| Deuda/PIB | 8,43 · 7,77 · 7,87 | 2,68 · 0,81 · 1,26 | 12,86 · 16,04 · 15,19 |

## Pruebas

270: 265 pasan y **5 son fallos esperados** (`expectedFailure`): las cuatro de comportamiento y la de `pi_obj`. Sus aserciones y umbrales son los originales y se ejecutan con `v3`; si alguna empezara a pasar, la batería lo señalaría. Un fallo esperado detiene la prueba en su primera aserción fallida, así que las pruebas nuevas cubren aparte la parte que se desvanece del shock y la convergencia.

- Nuevas, en `tests/test_comercio_corto_largo.py`: configuración, compatibilidad, equivalencias con `v1` y `v2`, respuesta inicial, transición a largo plazo, identidades, no divergencia, convergencia, referencia unitaria y reproducibilidad.
- Cambios en anteriores: la línea de `pi_obj` pasa a una prueba propia; las fórmulas de exportaciones usan la nueva ecuación; la limitación de `v2` carga `v2` explícitamente; el backtest condicional apaga también los precios de largo plazo; 31 → 33 identidades; resultados de referencia en `v3`.

## Decisión pendiente

Los umbrales de 2046 se fijaron con el modelo unitario. Opciones, ninguna aplicada:

1. **Mantener `v3` con los fallos visibles** y no interpretar la fase del ciclo en 2046.
2. **Volver a `v1` como valor por defecto** hasta que la dinámica esté resuelta.
3. **Revisar los criterios** antes de mirar más resultados: separar estabilidad (convergencia y ratios) de magnitudes (multiplicador, estado en 2046).
4. **Estimar un modelo de corrección de error** para `lambda` y el largo plazo. Requiere autorización; con 24 observaciones, probablemente será poco preciso.

## Reproducción

```powershell
python -m motor --salida resultados/tecnico_constante_v3 --sensibilidad --esquinas 1000
python -m motor --comparar escenarios/*.json --salida resultados/comparacion_supuestos_v3
python -m motor --backtest --salida resultados/backtest_v3
python scripts/comercio_compara.py        # resultados/integracion_exterior_v2/
python -m unittest discover -s tests
```
