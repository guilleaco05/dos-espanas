# Cierre del bloque exterior

**Versión:** `motor` 0.6.0 · **Salidas experimentales. Ninguna configuración está validada para hacer previsiones.**

## Configuraciones

| Fichero | Papel |
|---|---|
| `motor_parametros_v1` | **Referencia de desarrollo** (por defecto) |
| `motor_parametros_v3` | Variante **experimental**, corto y largo plazo: `--parametros parametros/motor_parametros_v3.json` |
| `motor_parametros_v2` | Conservada solo para comparar: sus ratios comerciales no se asientan |

- Las elasticidades de demanda iguales a 1 (en `v1`, y a largo plazo en `v3`) y las de precio de `v1` **son hipótesis, no estimaciones empíricas**.
- `v1` es la referencia por tener menos supuestos sin respaldo y amortiguar antes en los extremos de precio. Eso no demuestra que sea más realista.
- Las estimaciones de corto plazo de `v3` siguen siendo provisionales y no causales. No se ha estimado ni recalibrado nada.

## Correcciones

### 1. Anclas de inflación

`pi_obj` es el **objetivo interior** (salarios y precios). `foreign_inflation_pct` es la inflación **exterior**. Son entradas independientes y no se obliga a que coincidan.

- El escenario base usa 2 % en ambas. Con anclas coherentes y demanda exterior creciendo como el potencial, brecha, inflación, paro y brecha salarial convergen a sus anclas.
- Si difieren, cambia `Pd/Pf` y el comercio responde. El manifiesto (`anclas_inflacion`) y la consola lo declaran.
- La sensibilidad de `pi_obj` aislada queda etiquetada, y se añaden casos con ambas anclas juntas. La diferencia importa: en `v1`, bajar `pi_obj` a 1,5 deja la deuda de 2046 en 111,0 % si la inflación exterior sigue en 2 %, y en 128,1 % si baja también.

**Limitación abierta: con anclas distintas no hay estado estable.** La inflación se acerca a la exterior, pero quedan brecha y paro desviados. Como `u ≠ u_n`, el salario real se separa de la productividad sin límite y la distribución de la renta no se asienta. Aproximación del bloque precios–salarios–paro (la simulación completa se aparta de ella poco a poco):

| Objetivo · exterior | Brecha | `u − u_n` | Deriva del salario real |
|---|---|---|---|
| 1,5 · 2 | +1,10 % | −0,14 pp | −0,07 pp/año |
| 3 · 2 | −2,19 % | +0,28 pp | +0,14 pp/año |
| 2 · 3 | +2,19 % | −0,28 pp | −0,14 pp/año |

Estos escenarios solo son exploratorios dentro del horizonte. Resolverlo exige decidir un mecanismo nuevo (por ejemplo, cómo se adaptan las expectativas), que no se ha introducido.

La coherencia de anclas tampoco basta: si la demanda exterior no crece de forma compatible con el potencial, `Pd/Pf` tiene que seguir cambiando. El escenario técnico usa 0,6 % frente a un potencial de 0,6018 %.

### 2. Brecha salarial real

Se sumaba `g_A`, una tasa logarítmica, a tasas porcentuales, y la brecha se medía en logaritmos. Con salarios creciendo «como la productividad», la brecha no era cero. Ahora las tasas se componen:

```
1 + w  = (1 + n)·exp(g_A),   n = iota·pi_cpi[t−1] + (1−iota)·pi_obj − gamma_u·(u[t−1] − u_n)
precios: psi·( (1+w[t−1])·exp(−g_A) − 1 − pi_obj )
brecha:  100·[ ln(1+w) − ln(1+pi_d) − g_A ]        (también en el año inicial)
```

Esto **modifica las ecuaciones de spec-0.2 (3.6)** y cambia las cifras de todas las configuraciones. En `v1`, la deuda de 2046 pasa de 114,6 % a 113,9 %.

### 3. Backtest

Con exportaciones impuestas, `exports_long_run_real_meur_2025` y su desviación quedan **vacíos**: la senda se construía con supuestos que no generaron el dato. El estado interno `exports_adjustment` tampoco es interpretable en esos casos. Las trayectorias no dependen de esos indicadores.

## Pruebas de comportamiento

En `tests/test_comportamiento.py`, para `v1` y `v3`. Se han retirado los cinco fallos esperados y los umbrales de magnitud o de 2046 heredados.

| Grupo | Criterio |
|---|---|
| Estabilidad | La diferencia entre la senda con choque y sin él cae en cada tramo de 30 años: cuatro choques, valores centrales y extremos de precio; y cinco políticas permanentes |
| Magnitud | Signo, orden y que un choque mayor tenga más efecto. **El tamaño no aprueba ni suspende** |
| Convergencia | Con anclas coherentes, estado estable (año 300, tolerancia numérica). Ratios comerciales que se asientan. Con anclas distintas, se comprueba la limitación |

También pasan a signos u orden los umbrales de magnitud de las Fases 2 y 2.1. Se conservan las comprobaciones aritméticas, las identidades, las tolerancias numéricas y las pruebas de avisos.

**Alcance de estas pruebas:**

- No son ciegas: se redactaron conociendo resultados anteriores, y la ventana de 30 años se eligió después.
- **Disipar un choque no basta.** `v2` lo cumple; solo la delata que sus ratios no se asientan sin choque.
- **Disipar no implica hacerlo en un plazo útil** (véase `v3` abajo).
- Solo cubren los choques, extremos y horizontes indicados. No son una demostración de estabilidad. Los horizontes largos van sin prima de deuda ni regla fiscal.

## Comparación `v1` frente a `v3`

Escenario técnico, 2046:

| | `v1` | `v3` |
|---|---|---|
| PIB (M€ 2025) | 1.910.751 | 1.918.503 |
| Brecha, % | −0,02 | +0,40 |
| Paro, % | 10,04 | 9,85 |
| IPC, % | 2,06 | 2,23 |
| X/PIB · M/PIB, % | 36,6 · 32,6 | 37,0 · 32,9 |
| Deuda/PIB 2035 · 2046, % | 109,4 · 113,9 | 111,0 · 114,3 |

Magnitudes (diagnóstico, pp de brecha):

| | `v1` | `v3` |
|---|---|---|
| Choque de demanda −3: impacto · resto en 2046 | −3,58 · −0,17 | −2,64 · −0,22 |
| Consumo público +1: impacto | +1,25 | +1,05 |
| IVA +1: impacto | −0,64 | −0,47 |
| Mayor efecto de una política que queda en 2046, en valor absoluto | 0,05 | 0,20 |

Estabilidad y convergencia:

- Las dos superan los criterios de envolvente en todos los casos probados y convergen con anclas coherentes.
- **Valores centrales:** tras el primer tramo, `v3` conserva más ciclo en los años 31–60 (0,08–0,35 pp según el choque; `v1`, 0,03–0,14).
- **Extremo alto de precios** (1,5 y 1,2 a largo plazo): en los años 121–150, `v1` queda por debajo de 0,0001 pp y `v3` todavía oscila entre **0,23 y 1,02 pp**. Supera el criterio, pero es demasiado lento para considerarlo satisfactorio.

Backtest con `NRD0`, error absoluto medio en pp (`v1` · `v3`). **Dentro de la muestra de estimación: no valida ni sirve para elegir.**

| | 2010–13 | 2014–19 | 2022–25 |
|---|---|---|---|
| Exportaciones | 1,72 · 1,74 | 1,20 · 0,81 | 3,11 · 2,31 |
| Importaciones | 2,05 · 1,29 | 2,08 · 1,50 | 2,07 · 0,87 |
| PIB | 3,16 · 2,92 | 0,56 · 0,44 | 1,97 · 1,61 |
| Deuda/PIB | 8,44 · 7,88 | 2,68 · 1,26 | 12,84 · 15,17 |

Extremos de todos los parámetros, 1.000 combinaciones: ejecutables 864 (`v1`) y 856 (`v3`); con deuda explosiva, 61 y 70. Mezclan anclas distintas y no son probabilidades.

## Versiones y reproducción

- Resultados nuevos en `resultados/motor_0.6.0/`. Los anteriores no se han modificado.
- Los resultados anteriores **no se reproducen con 0.6.0** por la corrección salarial. El código 0.5.0, que reproducía `v2` y `v3`, está en `resultados/codigo_motor_0.5.0.zip`.
- `scripts/exterior_compara.py` y `scripts/comercio_compara.py` escriben ahora en la carpeta 0.6.0.

```powershell
python -m motor --salida resultados/motor_0.6.0/tecnico_v1 --sensibilidad --esquinas 1000
python -m motor --parametros parametros/motor_parametros_v3.json --salida resultados/motor_0.6.0/tecnico_v3 --sensibilidad --esquinas 1000
python scripts/comercio_compara.py
python -m unittest discover -s tests
```

`--comparar` y `--backtest` generan las carpetas `comparacion_supuestos_*` y `backtest_*`.
