# P0.2 — Especificación del motor económico MVP

**Fecha:** 28-11-2026 · **Versión:** spec-0.1 (propuesta; no implementada ni validada)
**Complementos:** [inventario de datos](P0_2_CORE_DATA_INVENTORY.md) · [decisiones pendientes](P0_2_DECISIONS_AND_OPEN_QUESTIONS.md)

## 0. Cómo leer los parámetros

| Etiqueta | Significado |
|---|---|
| **C** | Calibrado: razón o nivel calculado de los datos del panel |
| **D** | Orientado por diagnóstico: el valor central se elige mirando una regresión MCO simple. **No es una estimación causal** |
| **H** | Hipótesis del proyecto. No procede de datos ni de una revisión de literatura (el repositorio no contiene ninguna) |
| **N** | Nulo: pendiente de fuente. El motor debe rechazar su uso, no sustituirlo por cero |

Los rangos son intervalos de sensibilidad elegidos, **no intervalos de confianza ni distribuciones de probabilidad**.

## 1. Arquitectura

### 1.1 Principio

Modelo anual de **brecha de producción con contabilidad de stocks y flujos**:

- la **oferta** (trabajo, productividad, capital) determina el PIB potencial;
- la **demanda** (política, tipos, exterior, shocks) genera desvíos transitorios;
- las **cuentas públicas** y la deuda se cierran por identidad;
- consumo, inversión y sector exterior descomponen el PIB.

Se descarta para el MVP un modelo en el que el PIB sea la suma de ecuaciones de demanda estimadas. Con unas 30 observaciones anuales sus parámetros no se identifican, y el multiplicador quedaría oculto en la combinación de todos ellos. Aquí es un parámetro explícito y sometible a sensibilidad (decisión D-1).

**Consecuencia:** el consumo no retroalimenta el PIB dentro del año. Afecta a las bases fiscales. La inversión privada afecta al potencial a través del capital, con retardo. Así los multiplicadores no se cuentan dos veces.

### 1.2 Función central

```text
step(estado[t-1], politica[t], exogenos[t], shocks[t], parametros) -> (estado[t], flujos[t], avisos[t])
```

Función pura y única para A y B. No recibe el nombre del partido. La etiqueta del gobierno solo existe en los metadatos del escenario.

Módulos propuestos para la fase siguiente: `schema`, `init_state`, `demography`, `supply`, `demand`, `labour`, `prices`, `fiscal`, `debt`, `housing`, `policy`, `shocks`, `engine`, `scenarios`, `checks`.

### 1.3 Calendario

| Año | Papel |
|---|---|
| 2025 | Estado inicial: último año anual completo (cifras de Contabilidad Nacional provisionales) |
| 2026 | **Año puente** simulado, idéntico para A y B. Se contrastará con datos parciales; no es dato observado |
| 2027–2046 | 20 rondas con políticas modificables |
| cierre de 2046 | Estado final («entrada en 2047»), según el plan maestro (D-2) |

### 1.4 Unidades y precios

Variables reales en **M€ a precios de 2025**, aditivas dentro del modelo. El año base se obtiene reescalando: real 2025 = nominal 2025. Los volúmenes encadenados de Eurostat solo se usan como tasas de crecimiento. `P` es el deflactor (2025 = 1) y `X_nom = X × P`. En el MVP hay un único deflactor para todos los componentes (**H**).

Tasas en %, saldos y deuda en M€. «pp» = puntos porcentuales. `Δ` = variación respecto a t−1. Las ecuaciones en logaritmos usan fracciones; las de precios y tipos, puntos porcentuales divididos por 100 al aplicarlas.

## 2. Variables

### 2.1 Estado (se arrastra entre años)

| Símbolo | Variable | Acumulativa | Inicial 2025 | Origen |
|---|---|---|---|---|
| `A` | Eficiencia tendencial por hora | Sí | se deriva de `Y*` y `H*` | C + H |
| `Y*`, `Y`, `x` | PIB potencial, PIB real, brecha | `x` persiste | `Y` = 1.690.012; `x` = 0 | C; `x` es **H** [−1, +2] % |
| `u`, `LF` | Paro, activos | `u` persiste | 10,5 %; 24.810,9 mil | Observado / derivado |
| `h` | Horas por ocupado | No (exógena) | 1.632,6 | Observado |
| `π`, `πc`, `P`, `W` | Inflación total y tendencial, deflactor, remuneración | `P`, `W` sí | 2,7 %; 2,4 %; 1; 41.980,8 € | Observado (IAPC); `πc` usa la subyacente como proxy |
| `r10`, `i` | Tipo a 10 años, tipo implícito | persisten | 3,21 %; 2,49 % | Observado / derivado |
| `D` | Deuda PDE | Sí | 1.698.355 (100,49 % PIB) | Observado |
| `KG`, `KGb` | Capital público y su referencia | Sí | inventario permanente 1995–2025 | C con `δg` **H** |
| `KP`, `KPb` | Capital privado y su referencia | Sí | ídem | C con `δp` **H** |
| `PENS` | Gasto en vejez (proxy) | Sí | ≈ 174.494 | **Supuesto:** cuota 2024 (10,32 % PIB) × PIB 2025 |
| `N0_14`, `N15_64`, `N65` | Población por edad | Sí (trayectoria exógena) | 6.344.063; 32.605.609; 10.178.625 (1-ene-2025) | Observado |
| `HH` | Hogares | Sí (exógena) | 19.736,5 mil (EPA, media) | Observado |
| `DEF` | Déficit relativo de vivienda desde 2025 | Sí | 0 por definición | Normalización, no dato |
| `PH`, `RENT` | Índices de precio y alquiler | Sí | 100 en 2025 | Normalización |
| `PERM[t-1]`, `PERM[t-2]` | Licencias en cartera | Sí | 200,0 y 179,4 mil | Observado |
| `C`, `IP`, `X` | Consumo, inversión privada, exportaciones | Persisten | 932.945; 303.705; 616.488 | Observado / derivado |
| `z` e historial | Políticas decididas y aplicadas | Sí | 0 | Definición |
| memoria de shocks | Shocks activos y cicatriz | Sí | vacía | Escenario |

Cierre contable 2025, en M€. Los residuos son **puentes contables sin interpretación económica**:

| Bloque | Componentes |
|---|---|
| Demanda | C 932.945 + G 324.514 + FBC 367.451 (de ello FBCF 354.333 y existencias y otros 13.118) + X 616.488 − M 551.386 = 1.690.012 |
| Ingresos 725.655 | IVA 114.428 + IRPF 161.400 + Sociedades 53.623 + cotizaciones 223.230 + resto 172.974 |
| Gastos 766.296 | consumo público 324.514 + inversión 50.628 + prestaciones 285.936 + subvenciones 19.903 + intereses 40.432 + resto 44.883 |
| Hogares | YD 1.037.222 = remuneración 817.261 + prestaciones 285.936 − IRPF 161.400 − cotizaciones 223.230 + resto 318.655 |

El consumo público no es una partida de gasto homogénea con las demás: incluye consumo de capital fijo y otros ajustes. Por eso el «resto» de gasto no tiene significado propio.

### 2.2 Resultado (se calcula, no se arrastra)

PIB nominal y per cápita; productividad `Y/(E·h)`; ocupación `E` y horas; remuneración real; importaciones; ingresos, gastos, saldo, saldo primario e intereses; ratios sobre PIB; ahorro; gasto en vejez / PIB; mayores de 65 / población de 15–64; construcción; asequibilidad.

### 2.3 Otras categorías

- **Parámetros:** §4. Iguales para A y B y constantes dentro de cada réplica.
- **Instrumentos de política:** §5.
- **Shocks y exógenos:** §6. Idénticos para A y B en cada réplica.

## 3. Ecuaciones

### 3.1 Orden de resolución anual

1. Exógenos y shocks. 2. Políticas efectivas. 3. Población, activos y hogares. 4. Potencial (capital retardado). 5. Tipos (deuda retardada). 6. Brecha y PIB. 7. Paro y empleo. 8. Salarios y precios. 9. Gasto público e ingresos (sin intereses). 10. Renta, consumo, inversión y exterior. 11. Intereses, saldo y deuda. 12. Capital. 13. Vivienda. 14. Comprobaciones.

Ningún paso necesita un valor posterior: no hace falta resolver sistemas simultáneos.

### 3.2 Demografía y población activa

**Mecanismo:** la edad y la migración determinan activos y presión sobre pensiones.

```text
N_edad[t]  = trayectoria exogena (comun a A y B)
LF[t]      = LF_exo[t] * (1 - eps_L * z_irpf[t-1]/100) * (1 + shock_LF[t])
```

- **Calibración:** población por edad simple (`demo_pjan`), nacimientos, defunciones y saldo migratorio.
- **No estimable:** `eps_L`. Tampoco supervivencia y migración por edad por separado.
- **Limitaciones:** la trayectoria 2026–2047 es **N**. Opción preferida: proyección oficial, etiquetada como previsión (D-3). Alternativa: cohortes con el residuo histórico por edad, que mezcla mortalidad y migración. Los activos son de 15–74 años y el grupo de edad disponible es 15–64. Hay que construir la población 15–74 a partir de las edades simples. En el MVP las políticas no alteran fecundidad ni migración.

### 3.3 Potencial y productividad a largo plazo

**Mecanismo:** el potencial crece con las horas disponibles y la eficiencia. El capital público y privado por encima de su referencia lo eleva, con retardo.

```text
H*[t]     = LF[t] * (1 - u_n/100) * h[t]
ln A[t]   = ln A[t-1] + g_A + shock_A[t] - cicatriz[t]
ln Y*[t]  = ln A[t] + ln H*[t]
            + alpha_g * ln(KG[t-2]/KGb[t-2]) + alpha_p * ln(KP[t-1]/KPb[t-1])
KG[t]     = (1-delta_g)*KG[t-1]  + IG[t]
KGb[t]    = (1-delta_g)*KGb[t-1] + s_IG*Y*[t]
KP, KPb   = analogas, con IP[t], delta_p y s_IP
```

En el año inicial `KG = KGb` y `KP = KPb`; para t ≤ 2025 el término de capital es cero. `A` es un índice interno: `Y*/H*` mezcla EPA y horas de Contabilidad Nacional, y no es la productividad oficial. El efecto del capital no se duplica con `g_A`, porque solo cuenta la desviación frente a la referencia.

- **Calibración:** `g_A` con la productividad por hora; `s_IG` = 3,0 % y `s_IP` = 17,97 % (2025); capital inicial por inventario permanente, deflactando la inversión pública con el deflactor de la FBCF.
- **No estimable:** `alpha_g`, `alpha_p`, `delta_*`, `u_n`.
- **Limitaciones:** la productividad media fue 0,57 % anual en 1996–2025, 0,21 % en 1996–2007 y 1,63 % en 2008–2013 (efecto composición). La media depende mucho de la ventana. No hay capital humano ni tecnología endógena.

### 3.4 Demanda agregada, PIB y política fiscal

**Mecanismo:** el cambio de postura fiscal, los tipos y la demanda exterior mueven el PIB temporalmente respecto al potencial.

```text
x[t] = rho_x*x[t-1]
       + sum_gasto    m_j * (z_j[t] - z_j[t-1])/100
       - sum_impuesto m_k * (z_k[t] - z_k[t-1])/100
       - eta_r * (r10[t] - r10[t-1])/100
       + m_X * s_X * (g_X[t] - g_X_base)
       + shock_D[t]
Y[t] = Y*[t] * (1 + x[t])
```

`s_X` = exportaciones/PIB. `z` se mide en pp del PIB.

**Propiedad que debe probarse:** una medida permanente tiene efecto de demanda **transitorio**, porque `x` vuelve a 0. Sus efectos permanentes solo llegan por el potencial y por las cuentas públicas.

- **Calibración:** no se calibra por regresión; son parámetros de sensibilidad.
- **No estimable:** todos los multiplicadores. Una regresión de PIB sobre gasto confundiría la causalidad en ambos sentidos.
- **Limitaciones:** multiplicadores constantes, sin dependencia del ciclo, sin expectativas ni anticipación. El `x` inicial no se ha estimado.

### 3.5 Empleo y paro

**Mecanismo:** ley de Okun con retorno gradual al paro estructural.

```text
u[t] = u[t-1] - beta_u * 100*(dln Y[t] - dln Y*[t]) - kappa*(u[t-1] - u_n) + shock_u[t]
E[t] = LF[t] * (1 - u[t]/100)
productividad_obs[t] = Y[t] / (E[t]*h[t])
```

- **Diagnóstico (Δu sobre crecimiento):** −0,28 (e.e. 0,09; n = 16, 2010–2025) y −0,68 (e.e. 0,12; n = 14, sin 2020–21). La diferencia coincide con la exclusión de los años de pandemia (los ERTE son una explicación plausible, no contrastada aquí).
- **No estimable:** `kappa`, `u_n`.
- **Limitaciones:** la regresión usa el crecimiento, no la desviación frente al potencial. Posible asimetría entre recesión y expansión no modelada. Como `h` es exógena y `E` sale de Okun, la productividad observada absorbe los desajustes: hay que vigilarla.

### 3.6 Salarios e inflación

**Mecanismo:** la inflación tendencial tiene inercia y ancla, y responde a la brecha y a los costes salariales. El IVA y la energía son efectos puntuales. Los salarios siguen precios, productividad y holgura laboral.

```text
w[t]  = iota*pi[t-1] + (1-iota)*pi_obj + 100*g_A - gamma_u*(u[t-1]-u_n)
pic[t] = omega*pic[t-1] + (1-omega)*pi_obj + phi*100*x[t]
         + psi*(w[t-1] - 100*g_A - pi_obj) + shock_pi[t]
pi_IVA[t] = chi * (z_iva[t]-z_iva[t-1]) * (PIB_nom[t-1]/C_nom[t-1])
pi[t] = pic[t] + pi_IVA[t] + shock_energia[t]
P[t]  = P[t-1]*(1+pi[t]/100)
W[t]  = W[t-1]*(1+w[t]/100)
```

En 2025, `w[t-1]` se toma del crecimiento observado de la remuneración por asalariado. Condición de estabilidad que se debe comprobar: `omega + psi*iota < 1`. Con 2025 como base, un traslado íntegro de 1 pp del PIB en IVA equivale a unos 1,8 puntos de precios de consumo, por la razón PIB/consumo. Como el deflactor es único, esto sobreestima el efecto sobre el deflactor del PIB.

- **Calibración:** IAPC general y subyacente, remuneración por asalariado, paro.
- **Diagnóstico:** salarios sobre paro retardado −0,32 (e.e. 0,08); inflación retardada 0,12 (e.e. 0,17, sin precisión). Subyacente sobre paro retardado −0,11 (e.e. 0,09, sin precisión).
- **No estimable:** `phi`, `psi`, `iota`, `chi`; `u_n` está confundido con la constante.
- **Limitaciones:** no hay serie energética descargada. IAPC y deflactor se igualan por hipótesis, aunque difieren (2023: IAPC 3,4 %, deflactor 6,2 %). `pi_obj` = 2 % representa el objetivo del BCE, cuya fuente oficial falta registrar. No hay efecto directo del salario mínimo.

### 3.7 Tipos, coste de la deuda e inversión

**Mecanismo:** el tipo de mercado combina condiciones externas y una prima que depende de la deuda. El coste medio se ajusta despacio al renovarse la deuda.

```text
r10[t] = r10_2025 + dr_ext[t] + sigma_d*(d[t-1] - d_2025) + shock_spread[t]      (d = deuda/PIB, %)
i[t]   = i[t-1] + mu*(r10[t] - i[t-1])
Int[t] = i[t]/100 * D[t-1]

rr[t]  = r10[t] - pic[t]
dln IP[t] = dln Y*[t] + iota_y*(dln Y[t]-dln Y*[t]) - iota_r*(rr[t]-rr[t-1])/100
            - iota_cit*(z_is[t]-z_is[t-1])/100 + shock_I[t]
```

La prima es **lineal y simétrica**: menos deuda abarata en la misma medida que más deuda encarece.

- **Calibración:** tipo a 10 años, tipo implícito (4,07 % de media 1996–2025; 2,39 % en 2022–2025), FBCF real.
- **Diagnóstico:** FBCF **total** sobre crecimiento 1,46–2,45; sobre cambio del tipo ≈ −1,0 (e.e. 0,54–0,76, imprecisa y con endogeneidad).
- **No estimable:** `sigma_d`, `mu` (falta la vida media de la deuda), `iota_cit`.
- **Limitaciones:** la inversión privada incluye vivienda y no hay deflactor privado. La política del BCE es exógena y no reacciona a España.

### 3.8 Renta, consumo y sector exterior

**Mecanismo:** el consumo responde a la renta disponible real y corrige gradualmente el ahorro. Las importaciones cierran la identidad.

```text
COMP[t] = COMP[t-1] * (W[t]/W[t-1]) * (E[t]/E[t-1])
YD[t]   = COMP + BEN - IRPF - COTIZ + z_hog*PIB_nom
dln C[t] = (1-c_y)*dln Y*[t] + c_y*dln(YD[t]/P[t]) + c_s*(ahorro[t-1] - ahorro_ref)/100
X[t]    = X[t-1] * (1 + g_X[t]/100)
EXIST[t] = s_exist * Y[t]
M[t]    = C + G + IP + IG + EXIST + X - Y
```

- **Calibración:** renta y ahorro (`nasa_10_nf_tr`), consumo real, exportaciones.
- **Diagnóstico:** consumo sobre renta real 0,87 (e.e. 0,20) con toda la muestra y 0,61 (e.e. 0,13) sin 2020–21.
- **No estimable:** `c_s` con fiabilidad; `ahorro_ref` es una elección.
- **Limitaciones:** `M` es **residual** y absorbe errores de las demás ecuaciones. Debe avisarse si `M/Y` sale de la banda observada en 1995–2025 ampliada en 5 pp, o si es ≤ 0. Nunca se recorta. La renta es de S14 y el consumo de S14+S15.

### 3.9 Ingresos fiscales

**Mecanismo:** cada impuesto es un tipo efectivo sobre una base macroeconómica. La política añade recaudación ex ante. La recaudación ex post cambia además porque cambian las bases.

```text
R_k[t] = R_k[t-1] * (1 + elas_k * (B_k[t]/B_k[t-1] - 1))        # parte sin politica (R0_k)
Ingreso_k[t] = R0_k[t] + z_k[t]/100 * PIB_nom[t]
```

`R0_k` se arrastra **sin** la política, para no acumularla dos veces.

| Impuesto | Base | `elas_k`: central [rango] | Diagnóstico (todo / sin 2020–21) |
|---|---|---|---|
| IVA | consumo nominal de hogares | 1,0 [0,9; 1,4] **H** | 1,35 / 1,48 (e.e. 0,42–0,61) |
| IRPF | remuneración + prestaciones | 1,0 [0,8; 1,3] **H** | 0,77 / 0,80, sobre remuneración sola |
| Sociedades | PIB nominal | 1,0 [0,8; 2,0] **H** | 2,09 / 2,21 (e.e. 0,61–0,78) |
| Cotizaciones | remuneración | 0,9 [0,8; 1,0] **D** | 0,81 / 0,88 (e.e. 0,07) |
| Resto | PIB nominal | 1,0 [0,8; 1,2] **H** | — |

- **Limitaciones:** las regresiones mezclan cambios normativos con la respuesta de la base. Por eso el valor central es 1 salvo en cotizaciones. No hay microdatos ni distribución. No se modela fraude. No se asume que ninguna rebaja se autofinancie ni que no pueda tener efectos dinámicos.

### 3.10 Gasto, déficit y deuda

**Mecanismo:** el gasto real discrecional sigue al **potencial**, no al PIB observado, y por tanto no es procíclico por construcción.

```text
G[t]  = (s_G  + z_g[t]/100)  * Y*[t]                 # consumo publico real
IG[t] = (s_IG + z_ig[t]/100) * Y*[t]                 # inversion publica real
PENS[t] = PENS[t-1] * (1 + (pi[t-1] + z_pens[t])/100) * (N65[t]/N65[t-1]) * (1 + g_pens)
OTRAS[t] = s_ob * Y*[t]*P[t] * (1 + theta_u*(u[t]-u_n)/100)
BEN = PENS + OTRAS ;  SUBV = s_sub*Y*P ;  RESTO = s_resto*Y*P
GastoTotal = G*P + IG*P + BEN + SUBV + Int + RESTO
Saldo = IngresoTotal - GastoTotal
SaldoPrimario = Saldo + Int
D[t] = D[t-1] - Saldo[t] + SFA[t]
```

Las pensiones crecen con la población mayor, su revalorización y un efecto composición. En `z_pens`, 0 significa revalorización con la inflación del año anterior. Antes de implementar hay que registrar la norma vigente desde el BOE.

- **Ajuste déficit-deuda (SFA):** central 0 (**H**). La media histórica es +0,42 % del PIB anual (1,11 % en 2008–2013; −1,08 % en 2014–2019). Sensibilidad ±1 % del PIB. Con 0, la deuda puede quedar sistemáticamente infraestimada o sobrestimada.
- **No estimable:** `g_pens`, `theta_u`.
- **Limitaciones:** `GF1002` no es la nómina de pensiones y la separación entre pensiones y otras prestaciones es aproximada. `RESTO` es un puente contable. No hay comunidades autónomas, Seguridad Social separada, reglas fiscales europeas ni **regla de reacción fiscal** por defecto (D-5): la deuda puede divergir y el motor debe mostrarlo, no corregirlo en silencio.

### 3.11 Vivienda

**Mecanismo:** hogares frente a viviendas nuevas determina un déficit relativo, que presiona precios y alquileres. Los precios incentivan licencias, y las licencias se terminan con retardo.

```text
Q[t]   = kappa_q * PERM[t-2] + Q_pub[t]                       # viviendas terminadas (estimadas)
DEF[t] = DEF[t-1] + ((HH[t]-HH[t-1]) + demoliciones - Q[t]) / HH[t]
dln PH[t]   = pi[t]/100 + h_y*(dln(YD/(P*HH))) - h_r*(rr[t]-rr[t-1])/100 + h_d*(DEF[t]-DEF[t-1]) + shock_H[t]
dln PERM[t] = e_p*(dln PH[t-1] - pi[t-1]/100) - e_r*(rr[t]-rr[t-1])/100        ; PERM <= PERM_max
dln RENT[t] = (rho_rent*pi[t-1] + (1-rho_rent)*pi_obj)/100 + h_R*(DEF[t]-DEF[t-1]) + shock_R[t]
esfuerzo[t] = indice(PH / (YD/HH))
```

`HH` y las demoliciones usan miles, igual que las viviendas.

- **Calibración:** precios (2006–2025), alquiler IPVA (2011–2024), alquileres IAPC, licencias (2005–2025), hogares (2010–2025).
- **Diagnóstico:** precio sobre crecimiento y cambio de tipo, muy inestable entre muestras (R² 0,26 frente a 0,75). Alquiler IAPC sobre inflación retardada ≈ 0,50–0,52.
- **No estimable:** todos los parámetros de presión (`h_*`, `e_*`, `kappa_q`), demoliciones y capacidad máxima. Falta stock y viviendas terminadas.
- **Limitaciones:** es **el bloque más débil**. No retroalimenta PIB, empleo ni cuentas públicas, para no propagar su incertidumbre. La construcción solo influye en el agregado por la inversión privada, sin vínculo explícito. El estado inicial no representa el déficit acumulado antes de 2025. Debe presentarse como **experimental**.

## 4. Parámetros iniciales

Además de los de las tablas de §3.9. Todos iguales para A y B.

| Parámetro | Central | Rango | Tipo | Base |
|---|---|---|---|---|
| `g_A` (fracción anual) | 0,006 | 0,002–0,010 | H | Contexto: productividad 1996–2025 |
| `u_n` (%) | 10 | 8–14 | H | No identificado |
| `beta_u` | 0,5 | 0,28–0,70 | D | Okun |
| `kappa` | 0,1 | 0–0,3 | H | |
| `rho_x` | 0,6 | 0,3–0,8 | H | |
| `m` consumo público | 0,8 | 0,3–1,5 | H | |
| `m` inversión pública | 1,0 | 0,4–1,8 | H | |
| `m` pensiones | 0,5 | 0,2–1,0 | H | |
| `m` IVA | 0,5 | 0,2–1,0 | H | |
| `m` IRPF | 0,5 | 0,2–1,0 | H | |
| `m` Sociedades | 0,3 | 0–0,8 | H | |
| `eta_r` | 0,5 | 0–1,2 | H | |
| `m_X` | 0,4 | 0,1–0,8 | H | |
| `alpha_g` | 0,05 | 0–0,12 | H | |
| `alpha_p` | 0,25 | 0,15–0,35 | H | |
| `delta_g`, `delta_p` | 0,04; 0,06 | 0,03–0,06; 0,04–0,08 | H | |
| `eps_L` (por pp PIB de IRPF) | 0,1 | 0–0,5 | H | |
| `iota_cit` (por pp PIB) | 1,5 | 0–4 | H | |
| `iota_y` | 2,0 | 1,5–2,5 | D | FBCF total |
| `iota_r` | 1,0 | 0–2 | D | Imprecisa |
| `c_y` | 0,6 | 0,4–0,9 | D | Consumo |
| `c_s`, `ahorro_ref` (%) | 0,2; 10 | 0–0,5; 8–12 | H | |
| `iota` | 0,8 | 0,5–1,0 | H | |
| `gamma_u` | 0,2 | 0,05–0,35 | D | Salarios |
| `omega` | 0,5 | 0,3–0,7 | H | |
| `phi` | 0,15 | 0,05–0,35 | H | |
| `psi` | 0,2 | 0–0,3 | H | |
| `chi` | 0,7 | 0,3–1,0 | H | |
| `sigma_d` (pp por pp de deuda) | 0,02 | 0–0,05 | H | |
| `mu` | 0,15 | 0,08–0,25 | H | |
| `g_pens` (fracción anual) | 0,005 | 0–0,015 | H | |
| `theta_u` (fracción por pp de paro; fórmula ÷100) | 2 | 1–4 | H | |
| `SFA` (% PIB) | 0 | −1 a +1 | H | Historia §3.10 |
| `kappa_q` | 0,9 | 0,7–1,0 | H | |
| `h_y`, `h_r`, `h_d` | 0,8; 2; 2 | 0,3–1,5; 0–4; 0–5 | H | |
| `e_p`, `e_r` | 1; 3 | 0–3; 0–6 | H | |
| `rho_rent`, `h_R` | 0,5; 1 | 0,3–0,8; 0–3 | D; H | Alquiler |
| demoliciones, `PERM_max` | null | — | N | Hasta tener valor, deben declararse como supuesto explícito en el fichero de parámetros; el motor no los rellena |
| coste por vivienda pública | null | — | N | Bloquea la política 7 |

Ratios **C** fijados con 2025: `s_G`, `s_IG`, `s_IP`, `s_X`, `s_exist`, `s_ob`, `s_sub`, `s_resto`, `z_hog`.

**Constante de crecimiento de referencia:** `g_X_base` es el crecimiento exterior del escenario base (**H**, igual al crecimiento potencial inicial salvo que se declare otro).

**Aviso de calibración:** el estado 2025 no es un equilibrio. Paro, ahorro, inflación y tipos se moverán aun sin políticas ni shocks. La **deriva base** debe publicarse antes de comparar escenarios. No se añaden factores correctores ocultos.

## 5. Políticas modificables

### 5.1 Convenciones

- `z` es la **desviación frente al statu quo de 2025**. En el escenario base `z = 0` para A y B.
- Los impuestos se expresan como **recaudación ex ante en pp del PIB** (positivo = subir impuestos). **No son tipos legales:** no tenemos base para convertir «bajar el IVA general 1 punto» en recaudación (D-4).
- Efecto aplicado: `z_ef[t] = suma_s lambda_s * z_decidido[t-s]`, con `suma lambda = 1`. Las ecuaciones usan `z_ef`.
- **Quién controla:** en cada fila, el gobierno nacional de cada país gemelo, A (PSOE inicial) o B (PP inicial), con el mismo poder. Es una abstracción: en España varias competencias son compartidas o autonómicas.
- **Posiciones de PSOE y PP:** `null`. No se asigna ningún valor por partido hasta tener fichas de programa con fuente.

### 5.2 Instrumentos del MVP

Seis activos y uno bloqueado. **Evidencia «H»** = mecanismo económico habitual con magnitud hipotética, sin revisión de literatura en el repositorio. Rangos permitidos **H**: acotan el uso de un modelo lineal.

| # | Instrumento (id) | Inicial | Rango y unidad | Ecuaciones | Coste fiscal ex ante | Retardo `lambda` (t, t+1, t+2) | Efectos secundarios modelados | Evidencia |
|---|---|---|---|---|---|---|---|---|
| 1 | IVA (`z_iva`) | 0 (recaudado 6,77 % PIB) | −2 a +2 pp PIB | 3.4, 3.6, 3.9 | −z·PIB | 1; 0; 0 | Precios, renta real, consumo | H |
| 2 | IRPF (`z_irpf`) | 0 (9,55 %) | −3 a +3 pp PIB | 3.2, 3.4, 3.8, 3.9 | −z·PIB | 1; 0; 0 | Renta disponible, oferta de trabajo | H |
| 3 | Sociedades (`z_is`) | 0 (3,17 %) | −1,5 a +1,5 pp PIB | 3.4, 3.7, 3.9 | −z·PIB | 0,5; 0,5; 0 | Inversión privada y capital | H |
| 4 | Consumo público (`z_g`) | 0 (19,20 %) | −2 a +2 pp potencial | 3.4, 3.10 | +z·Y* | 0,8; 0,2; 0 | Importaciones. **No** distingue sanidad, educación ni defensa | H |
| 5 | Inversión pública (`z_ig`) | 0 (3,00 %) | −1,5 a +2 pp potencial | 3.3, 3.4, 3.10 | +z·Y* | 0,4; 0,4; 0,2; capital +2 años | Capital público, deuda | H |
| 6 | Revalorización de pensiones (`z_pens`) | 0 = inflación t−1 | −1 a +1 pp anual | 3.4, 3.10 | acumulativo sobre `PENS` | 1; 0; 0 | Renta, consumo, sostenibilidad. No modela incentivos a jubilarse | H |
| 7 | Vivienda pública (`z_viv`) **bloqueado** | 0 | 0 a +1 pp potencial | 3.10, 3.11 | +z·Y* | obra +3 años | Desplazamiento de obra privada | N |

- **Impulso de demanda de pensiones:** su `z` de demanda es la diferencia, en pp del potencial nominal, entre `PENS` con y sin las desviaciones acumuladas. Se calcula arrastrando la referencia sin política con la misma inflación del escenario.
- **Vivienda:** cuando exista coste unitario, `Q_pub = gasto / coste * (1 - desplazamiento)` con retardo de 3 años; el desplazamiento es **H** [0; 0,8]. Hasta entonces, valor distinto de 0 = **error de validación**. Activar solo el gasto, sin viviendas, sesgaría el resultado contra la medida.
- **Aplazados:** salario mínimo (falta distribución salarial y sus efectos son debatidos), jornada (`h` queda exógena), defensa y energía por separado, subsidios específicos, control de alquileres. Es una limitación **no neutral**: omitirlos afecta a qué programas pueden representarse (D-6).

### 5.3 Cambio en un año concreto

Un cambio se registra como `{pais, instrumento, anio_decision, valor, duracion|null}`. Rige desde ese año hasta nuevo cambio o fin de duración. Años admitidos: 2027–2046. No hay efectos antes de la decisión.

## 6. Shocks y acontecimientos

### 6.1 Canales primitivos

| Canal | Variable | Unidad |
|---|---|---|
| Demanda interna | `shock_D` | pp de brecha |
| Demanda exterior | `g_X` | pp de crecimiento |
| Energía | `shock_energia` | pp de inflación |
| Tipo externo / prima | `dr_ext`, `shock_spread` | pp |
| Inversión | `shock_I` | log |
| Vivienda | `shock_H`, `shock_R` | log |
| Productividad y horas | `shock_A`, factor sobre `h` | log |
| Mercado laboral | `shock_u`, `shock_LF` | pp, fracción |
| Hacienda | `SFA` adicional, gasto extraordinario | % PIB |

### 6.2 Formato

```json
{
  "shock_id": "energia_01",
  "tipo": "crisis_energetica",
  "etiqueta": "escenario_hipotetico",
  "analogia_historica": null,
  "anio_inicio": 2031,
  "intensidad": 1.0,
  "perfil": [1.0, 0.5, 0.0],
  "impactos_por_unidad": {"shock_energia": null, "shock_D": null},
  "fraccion_permanente": 0.0,
  "alcance": "comun"
}
```

- La longitud de `perfil` es la duración. Un impacto es `intensidad × impacto_unitario × perfil[k]`.
- `shock_energia`, `shock_u` y `shock_D` entran como impulsos. La persistencia de `x`, `u` o `pic` actúa además del perfil.
- **Recuperación:** los impulsos se disipan según las ecuaciones. `fraccion_permanente` de la caída de demanda se resta una vez a `ln A` como cicatriz; el rango es **H**.
- Un impacto `null` impide ejecutar el shock.
- `alcance: "especifico"` requiere país y justificación, y queda **excluido de la comparación base**. La respuesta distinta a un shock común surge solo de estados endógenos, como la deuda.

### 6.3 Catálogo inicial

Las magnitudes son **N**: se fijarán en la fase de implementación con un procedimiento documentado. Las cifras de la última columna son **resultados observados que ya incluyen la respuesta política**. Sirven para contrastar órdenes de magnitud, **no** para copiarlas como shock.

| Evento | Canales (signo) | Duración y recuperación (H) | Referencia observada en el panel |
|---|---|---|---|
| Pandemia | D−, X−, horas−, gasto+ | 1–2 años; rebote alto | 2020: PIB −10,9 %; horas/ocupado 1.678→1.563; saldo −9,9 % PIB |
| Crisis financiera | D−, I−, prima+, SFA+, A− | 3–6 años; parte permanente | 2008–13; paro 17,9 % (2009) → 26,1 % (2013); deuda 35,7 % (2007) → 100,0 % (2013) |
| Crisis inmobiliaria | H−, I−, D−, u+ | 3–6 años | Licencias 633,4 mil (2007) → 31,2 mil (2013) |
| Crisis energética | energía+, D− | 1–3 años | 2022: IAPC 8,3 %; no se ha aislado la parte energética |
| Subida abrupta de tipos | `dr_ext`+ | 2–4 años | 10 años: 0,35 % (2021) → 3,48 % (2023) |
| Recesión europea | X−, D− | 1–3 años | Sin serie exterior descargada: hipotético |
| Crisis comercial | X−, precios+, A− | 2–5 años | Hipotético |
| Conflicto geopolítico | energía+, X−, prima+ | 1–4 años | Hipotético |

La referencia de 2008–13 solapa crisis financiera e inmobiliaria: no deben sumarse como si fueran independientes.

### 6.4 Incertidumbre

- **Modo determinista:** parámetros centrales y shocks elegidos. Sirve para depurar y no representa probabilidad.
- **Modo de réplicas:** en la réplica `k` se muestrean una vez los parámetros (triangular entre los extremos con moda en el central, **H**; parámetros independientes, **H**) y los errores anuales.
- **Errores anuales:** bloques de residuos del backtest remuestreados **por año completo**, para conservar la correlación entre variables. Variantes con y sin 2020–21.
- **Números aleatorios comunes:** cada flujo se identifica por `(seed, replica, anio, bloque)`. A y B reciben lo mismo, y añadir un evento o una política no desplaza otros sorteos.
- **No se estima** la probabilidad de grandes crisis: no hay base con 30 años de datos. Los eventos se eligen como escenarios.
- Se presentan mediana, p10 y p90, y frecuencia del signo de A − B **por indicador**. Son frecuencias bajo los supuestos del modelo, no probabilidades del mundo real. No hay índice agregado.

## 7. Controles de coherencia y neutralidad

### 7.1 Identidades obligatorias (error y parada)

`Y = C + G + IP + IG + EXIST + X − M`; ingresos y gastos = suma de partidas; `Saldo = ingresos − gastos`; `SaldoPrimario = Saldo + Int`; `D[t] = D[t−1] − Saldo + SFA`; `E = LF(1 − u/100)`; la identidad de YD; `PIB_nom = Y·P`. Tolerancia 0,01 M€.

La identidad de demanda se cumple por construcción de `M`: por eso hacen falta además las bandas de §7.2.

### 7.2 Comportamientos absurdos (aviso visible, sin recortar)

| Control | Umbral (H) |
|---|---|
| Paro | fuera de 3–30 % |
| Crecimiento real sin shock | |g| > 6 % |
| Inflación sin shock | fuera de −2 a 8 % |
| Importaciones / PIB | §3.8 |
| Deuda / PIB | < 20 % o > 180 % |
| Ahorro de hogares | fuera de 0–25 % |
| Productividad observada | variación anual > 4 % sin shock |
| Precio real de vivienda | variación anual > 20 % o acumulada > ×3 |
| Tipo, capital, hogares, niveles | `NaN` o negativos imposibles: **parada** |
| Oscilación | cambios de signo explosivos en `x` o `pi` |

### 7.3 Tests de neutralidad y propiedades

1. **Simetría:** mismas políticas ⇒ trayectorias A y B idénticas bit a bit.
2. **Intercambio:** permutar las políticas de A y B permuta exactamente los resultados.
3. **Base nula:** `z = 0` no genera impulso fiscal.
4. **Transitoriedad:** `x` tiende a 0 tras una medida permanente.
5. **Sin retroactividad:** un cambio en el año `t` no altera años anteriores.
6. **Signo y retardo:** cada instrumento mueve sus variables directas según la tabla, con parámetros centrales.
7. **Reproducibilidad:** misma versión, datos, parámetros y seed ⇒ mismos resultados.
8. **Robustez ideológica obligatoria**, publicada junto a toda comparación:
   - todos los multiplicadores iguales (0,6);
   - canales de oferta apagados (`alpha_g`, `alpha_p`, `eps_L`, `iota_cit` = 0);
   - canales de oferta de gasto altos y fiscales bajos, y la combinación inversa;
   - `sigma_d` en 0 y en su máximo.

Si el signo de A − B cambia entre estas variantes, el resultado se etiqueta **«depende de supuestos»**.

**Advertencia:** el orden de A y B puede depender sobre todo de las diferencias **entre** multiplicadores hipotéticos. Apagar `alpha_g` mientras sigue `alpha_p` favorecería a un tipo de instrumento; los canales se evalúan por parejas y en conjunto.

## 8. Validación histórica

### 8.1 Límite de los datos

Muestra anual corta: 1995–2025 en general, pero paro desde 2009, vivienda desde 2005–2011 y rupturas de definición. Hay dos periodos excepcionales (2008–13 y 2020–21). Son datos revisados hoy, no los disponibles en cada momento. Un backtest **no demostrará** que los efectos de las políticas sean correctos.

### 8.2 Procedimiento

1. **Unidad y contabilidad:** tests de cada ecuación e identidades.
2. **Calibración:** razones con 2025; diagnósticos con datos hasta 2019. Para la prueba 2022–2025 **no se pueden usar los valores centrales de §4 sin reajustarlos hasta 2019**, porque algunos se han elegido mirando datos hasta 2025. Reportar ambas versiones.
3. **Backtest condicional**, inicializado con el año anterior a cada ventana:

| Ventana | Uso |
|---|---|
| 2014–2019 | Desarrollo (dentro de muestra) |
| 2022–2025 | Prueba reservada, imperfecta (inflación, fondos europeos y migración excepcionales) |
| 2008–2013 | Prueba de estrés cualitativa; sin paro observado en 2008 hay que inicializar en 2009 |
| 2020–2021 | Solo escenario de shock; fuera de las métricas |

Se introducen como exógenos observados: activos, horas, exportaciones, tipo a 10 años (con la prima apagada) y razones de gasto e ingresos como `z`. El potencial histórico no es observable: usar un filtro de tendencia documentado y repetir con alternativas. No hay serie energética, así que **no se espera reproducir 2022**.

4. **Variables evaluadas:** crecimiento real, paro, inflación, remuneración, ingresos y saldo/PIB, deuda/PIB, consumo e inversión; precios de vivienda aparte.
5. **Métricas:** MAE, RMSE, sesgo, aciertos de signo del cambio, error acumulado a 4–6 años y razón de RMSE frente a dos referencias ingenuas (último valor; media histórica anterior a la ventana).
6. **Criterio propuesto (D-7):** en 2014–2019 y 2022–2025, RMSE ≤ referencia ingenua en crecimiento y paro; error de deuda/PIB al final de la ventana ≤ 6 pp; sin avisos de §7.2 no explicados. El incumplimiento se publica. **No** se ajustan parámetros mirando repetidamente la ventana reservada.
7. **Sensibilidad:** uno a uno sobre todos los parámetros (gráfico tornado) y después conjunta por réplicas. Informar qué parámetros dominan la deuda 2046, el paro, el PIB per cápita y A − B.
8. **Horizonte largo:** ejecutar 2026–2046 sin shocks y revisar deriva, estabilidad y controles.
9. **Comparación de escenarios:** una política nula debe dar diferencia cero; dosis crecientes, respuestas coherentes.

## 9. Laboratorio de escenarios

### 9.1 Flujo

1. Ejecutar la base. 2. Elegir país. 3. Elegir año. 4. Cambiar políticas. 5. Crear la alternativa. 6. Recalcular desde ese año. 7. Comparar.

### 9.2 Identidad e inmutabilidad

```text
scenarios/<scenario_id>/
  manifest.json      # definicion completa
  results.csv        # replica, anio, pais, variable, valor, unidad, tipo=simulado
  checks.json        # identidades y avisos
```

`manifest.json` contiene: `scenario_id` (hash de la definición), `nombre`, `descripcion`, `parent_id`, `branch_year`, cambios de política respecto al padre, gobiernos como etiqueta, eventos, fichero de parámetros y hash, versión de datos (hashes de los CSV), versión del motor, `seed`, número de réplicas, modo y fecha.

- Un escenario ejecutado es **inmutable**: modificar crea un hijo.
- **Nombre:** libre y editable en un índice aparte; el identificador no cambia. Sugerencia: `base__A_2031_zig+0.5`.
- **Duplicar:** copia la definición con nuevo nombre y `parent_id`; se recalcula al modificar. Dos definiciones idénticas comparten identificador de cálculo.
- **Recalcular desde `t`:** se reutiliza el estado completo `t−1` del padre, **por réplica**, tras verificar hashes. Debe coincidir exactamente con recalcular desde 2025; esto se prueba.
- Si cambian motor, datos o parámetros, no se ramifica: se recalcula todo y se advierte.
- **Comparar:** solo escenarios con iguales datos, motor, parámetros, seed y eventos. Otra comparación requiere modo explícito de «cambio de supuestos». Se muestran niveles, diferencias por réplica, p10/p50/p90, años de divergencia y avisos. Se pueden comparar A frente a B y base frente a alternativa.
- Persistencia inicial en JSON y CSV locales; sin base de datos.

## 10. Orden de implementación propuesto

| Incremento | Contenido | Criterio de salida |
|---|---|---|
| 1 | Esquemas, fichero de parámetros, estado 2025 | Reproduce el cierre contable 2025; `null` produce error |
| 2 | Fiscal y deuda con macroeconomía fija | Identidades |
| 3 | Potencial, brecha y paro | Tests 3 y 4 de §7.3 |
| 4 | Precios, salarios y tipos | Estabilidad |
| 5 | Renta, consumo, inversión y exterior | Identidades y bandas |
| 6 | Seis políticas, retardos, A/B y ramas | Tests 1, 2, 5, 6 y 7 |
| 7 | Backtest y sensibilidad | Informe de errores |
| 8 | Shocks y réplicas | Números aleatorios comunes |
| 9 | Vivienda experimental | Aislada del núcleo |

## 11. Limitaciones generales

- No es una previsión ni identifica efectos causales de partidos.
- Hogar, empresa y gobierno agregados: **sin pobreza, desigualdad ni efectos distributivos**.
- Sin sector financiero, balances privados, comunidades autónomas ni sector exterior financiero.
- Sin expectativas racionales ni reacción de agentes a políticas anunciadas.
- Relaciones lineales con parámetros constantes durante 20 años, expuestas a crítica de Lucas y cambios estructurales.
- La mayoría de parámetros de comportamiento son hipótesis.
- Los gemelos no interactúan: no hay migración, capital ni competencia fiscal entre A y B.
- Sanidad, educación, energía, instituciones, corrupción y elecciones quedan fuera.
- La precisión de 2040 es muy inferior a la de 2027; las cifras se deben redondear y acompañar de rangos.
