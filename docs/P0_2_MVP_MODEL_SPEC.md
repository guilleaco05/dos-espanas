# P0.2 — Especificación del motor económico MVP

> **Aviso (24-12-2026): documento histórico.** Describe el diseño inicial (brecha de producción, modo `prospectivo`), no el motor actual 0.8.3. El código está en `motor/` y los documentos de cada bloque describen sus ecuaciones.

**Fecha:** 28-11-2026 · **Versión:** spec-0.2 · **Implementada solo la Fase 1** ([documentación](FASE_1_NUCLEO_CONTABLE.md)); el modelo económico no está implementado ni validado
**Complementos:** [inventario de datos](P0_2_CORE_DATA_INVENTORY.md) · [decisiones pendientes](P0_2_DECISIONS_AND_OPEN_QUESTIONS.md) · [resolución de la auditoría](P0_2_1_GEMINI_AUDIT_RESOLUTION.md) · [versión 0.1](historico/P0_2_MVP_MODEL_SPEC_v0.1.md)

**Fuera del MVP inicial:** vivienda, política específica de pensiones, Monte Carlo, shocks estocásticos y escenarios políticos completos. El plan por fases está en §10.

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

**Consecuencia:** el consumo no retroalimenta el PIB real dentro del año. Afecta a las bases fiscales y, si hay cuña de IVA, al PIB nominal. La inversión privada afecta al potencial a través del capital, con retardo. Así los multiplicadores no se cuentan dos veces.

### 1.2 Función central

```text
step(estado[t-1], politica[t], exogenos[t], shocks[t], parametros) -> (estado[t], flujos[t], avisos[t])
```

Función pura y única para A y B. No recibe el nombre del partido. La etiqueta del gobierno solo existe en los metadatos del escenario.

Módulos de las Fases 1 y 2: `schema`, `init_state`, `accounts`, `fiscal`, `debt`, `checks` (Fase 1); `supply`, `demand`, `labour`, `prices`, `engine` (Fase 2). El resto se crea cuando llegue su fase.

### 1.3 Calendario

| Año | Papel |
|---|---|
| 2025 | Estado inicial: último año anual completo (cifras de Contabilidad Nacional provisionales) |
| 2026 | **Año puente**, idéntico para A y B; no es dato observado. **No ejecutable** mientras falten sus exógenos (§3.2) |
| 2027–2046 | 20 rondas con políticas modificables |
| cierre de 2046 | Estado final («entrada en 2047»), según el plan maestro (D-2) |

### 1.4 Unidades

Variables reales en **M€ a precios de 2025**, aditivas dentro del modelo: real 2025 = nominal 2025. Los volúmenes encadenados de Eurostat solo se usan como tasas de crecimiento.

| Magnitud | Unidad interna |
|---|---|
| Brecha `x`, `g_A`, `shock_A`, `shock_LF`, `shock_h` | **fracción** (0,01 = 1 %) |
| `u`, `pic`, `pi_cpi`, `pi_gdp`, `w`, `g_X`, `r10`, `i`, tasa de ahorro | **%** |
| Diferencias de las anteriores, `z`, `shock_D`, `shock_u`, `shock_pi`, `shock_energia`, `dr_ext` | **pp** |
| `sfa_pct`, `gext_pct` | % del PIB (se convierten a M€ antes de sumarse) |
| Niveles monetarios | M€ |

Regla: todo término en pp que entre en una ecuación en fracción se divide **una sola vez** entre 100. «pp» = puntos porcentuales; `Δ` = variación respecto a t−1.

### 1.5 Precios: `pi_cpi` y `pi_gdp` separados

Un deflactor único (spec-0.1) hacía que el IVA revalorizase exportaciones y gasto público. Se sustituye por un precio interior y dos cuñas sobre el consumo:

| Símbolo | Significado | Inicial 2025 |
|---|---|---|
| `Pd` | Precio interior **sin** la cuña de IVA de política | 1 |
| `V` | Cuña de IVA de política sobre el consumo de hogares | 1 |
| `N` | Cuña de energía importada sobre el consumo | 1 |
| `Pcx = Pd·V` | Consumo sin la cuña energética | 1 |
| `Pc = Pd·V·N` | Deflactor del consumo; su variación es `pi_cpi` | 1 |
| `Pgdp = PIB_nom/Y` | Deflactor del PIB; su variación es `pi_gdp` | 1 |

| Concepto nominal | Fórmula |
|---|---|
| Consumo de hogares | `Pc·C` |
| Consumo público, inversión (pública y privada), existencias, exportaciones | `Pd` × volumen |
| Importaciones | `Pd·M + (Pc − Pcx)·C` |
| PIB | `PIB_nom = Pd·Y + Pd·(V−1)·C` |
| PIB sin cuña de IVA | `PIB_d = Pd·Y` |

Con estas definiciones `PIB_nom = Cn + Gn + IPn + IGn + EXn + Xn − Mn` se cumple algebraicamente.

- El **IVA** entra en el deflactor del PIB solo por su parte en el consumo: el PIB a precios de mercado incluye los impuestos sobre productos. No cambia `Pd`.
- La **energía** sube el consumo y el valor de las importaciones por el mismo importe: no cambia el deflactor del PIB de forma directa. Supone traslado íntegro del coste importado (**H**).
- La vía de precios del IVA y la energía hacia `Pd` es la **segunda ronda** salarial (§3.6), retardada y desactivable con `psi = 0`. Además existen los efectos de demanda a través de la brecha.
- Con `chi < 1` el impuesto no trasladado reduce márgenes: el PIB nominal sube menos que la recaudación ex ante. No se reparte ese margen entre rentas (limitación).
- Se usa un único `Pd` para G, inversión y exterior (**H**).

## 2. Variables

### 2.1 Estado (se arrastra entre años)

| Símbolo | Variable | Inicial 2025 | Origen |
|---|---|---|---|
| `A` | Eficiencia tendencial por hora | se deriva de `Y*` y `H*` | C + H |
| `Y`, `Y*`, `x` | PIB real, potencial, brecha | `Y` = 1.690.012; `x` = 0; `Y*` = `Y/(1+x)` | `x` es **H** [−0,01; +0,02] |
| `u`, `LF` | Paro; activos 15–74 (media anual) | 100 × 2.608 / 24.810,9 = **10,5115 %** (sin redondear); 24.810,9 mil | Derivado |
| `h` | Horas por ocupado | 1.632,6 | Observado (exógena) |
| `pic` | Inflación interior (de `Pd`) | **3,048 %** (variación 2025 del deflactor del PIB) | Observado, provisional |
| `pi_cpi` | Inflación de consumo | 2,7 % (IAPC) | Observado |
| `w`, `W` | Crecimiento y nivel de la remuneración por asalariado | 4,396 %; 41.980,8 € | Derivado; observado |
| `Pd`, `V`, `N` | §1.5 | 1 | Definición |
| `r10`, `i` | Tipo a 10 años; implícito | 3,214 %; 2,495 % | Observado; derivado |
| `D` | Deuda PDE | 1.698.355 (100,49 % PIB) | Observado |
| `KG`, `KGb`, `KP`, `KPb` | Capital y referencias | **pendiente** (P1-C) | C + H |
| `C`, `IP`, `X` | Consumo, inversión privada, exportaciones (reales) | 932.945; 303.705; 616.488 | Observado / derivado |
| `s_op` | Tasa de ahorro operativa (§3.8) | **10,0535 %** | Derivada |
| `z_dec` e historial | Políticas decididas | 0 en todos los años hasta 2026 | Definición |

Ya no forman parte del estado: `PENS`, los grupos de edad, los hogares y las variables de vivienda. La edad solo interviene al construir la trayectoria exógena de activos.

Cierre contable 2025, en M€. Los residuos son **puentes contables sin interpretación económica**:

| Bloque | Componentes |
|---|---|
| Demanda | C 932.945 + G 324.514 + FBC 367.451 (FBCF 354.333 y existencias y otros 13.118) + X 616.488 − M 551.386 = 1.690.012 |
| Ingresos 725.655 | IVA 114.428 + IRPF 161.400 + Sociedades 53.623 + cotizaciones 223.230 + resto 172.974 |
| Gastos 766.296 | consumo público 324.514 + inversión 50.628 + prestaciones `D62PAY` 285.936 + subvenciones 19.903 + intereses 40.432 + resto 44.883 |
| Renta de hogares | YD 1.037.222 = remuneración 817.261 + prestaciones 285.936 − IRPF 161.400 − cotizaciones 223.230 + resto 318.655 |

Las fuentes publican con redondeo. Las identidades del dato fuente admiten el error observado (≤ 0,1 M€ en demanda). El consumo público incluye consumo de capital fijo y otros ajustes: por eso el «resto» de gasto no tiene significado propio.

### 2.2 Resultado (se calcula, no se arrastra)

`PIB_nom`, `Pgdp`, `pi_gdp`, PIB per cápita (solo con población disponible); productividad `Y/(E·h)`; ocupación y horas; remuneración real (`W/Pc`); importaciones; ingresos, gastos, saldo, saldo primario e intereses; ratios sobre PIB nominal.

### 2.3 Otras categorías

- **Parámetros:** §4. Iguales para A y B y constantes dentro de cada réplica.
- **Instrumentos de política:** §5.
- **Shocks y exógenos:** §3.2 y §6. Idénticos para A y B.

## 3. Ecuaciones

### 3.1 Orden de resolución anual

| Paso | Calcula | Usa del pasado (además de pasos previos de t) |
|---|---|---|
| 1 | exógenos, shocks, `z_ef` (con `z_dec` fijado **antes** de resolver t) | `z_dec` anteriores |
| 2 | `LF` | `z_ef` t−1 |
| 3 | `H*`, `A`, `Y*` | capital t−1 y t−2 |
| 4 | `r10`, `i` | deuda/PIB t−1 |
| 5 | `x`, `Y` | `x`, `r10` t−1 |
| 6 | `u`, `E` | `u` t−1 |
| 7 | `w`, `W`, `pic`, `Pd`, `V`, `N`, `Pc`, `PIB_d` | `u`, `pi_cpi`, `pic`, `w` t−1 |
| 8 | `G`, `IG`, `COMP`, `BEN`, `SUBV`, `RESTO`, cotizaciones, IRPF | `COMP`, `W`, `E` t−1 |
| 9 | `YD`, `C`, `s_op`, `IP`, `X`, `M` | `C`, `s_op`, `YD/Pc` t−1 |
| 10 | `PIB_nom`, `pi_gdp`, demás ingresos | — |
| 11 | intereses, saldo, deuda | `D` t−1 |
| 12 | capital | capital t−1 |
| 13 | comprobaciones | — |

`PIB_nom` se conoce en el paso 10. Por eso **nada anterior puede depender de él**: instrumentos, bases y gasto usan `PIB_d`, conocido en el paso 7. Si el importe ex ante del IRPF usase `PIB_nom`, habría un ciclo `PIB_nom → C → YD → IRPF → PIB_nom`.

### 3.2 Población activa, exógenos y año puente

**Mecanismo:** los activos determinan el trabajo disponible. Con la política de pensiones aplazada, el núcleo no necesita la población por edades.

```text
LF[t] = LF_exo[t] * (1 - eps_L * z_irpf_ef[t-1]/100) * (1 + shock_LF[t])
```

`LF_exo` es la **media anual de activos de 15–74** (miles). No es la población de 15–64.

| Exógeno por año | Estado para 2026+ |
|---|---|
| `LF_exo`, `h` | **null** |
| `g_X`, `g_X_base` | **null** (P1-D) |
| `dr_ext` | null; fijarlo en 0 es una decisión de escenario que debe declararse |

Cada serie exógena lleva `tipo`: `observado`, `proyeccion_oficial`, `supuesto` o `ficticio_prueba`.

| Modo del motor | Admite | Salida |
|---|---|---|
| `prueba` | `ficticio_prueba`, con periodos abstractos `t0, t1, …`, **sin años naturales** | Marcada `no_publicable`; solo para tests |
| `prospectivo` | Sin `null` ni `ficticio_prueba`; todo `supuesto` visible en el manifiesto | Escenario condicionado |

- **El año puente 2026 no puede ejecutarse hoy.** El motor debe fallar y nombrar la serie que falta.
- Datos disponibles: edades simples hasta **2025** (`demo_pjan`); población total a 1-1-2026. No hay activos, horas ni edades de 2026 en el núcleo.
- Construir `LF_exo` exige una proyección de población 15–74 y un supuesto de actividad. Como referencia, activos medios 2025 / población 15–74 a 1-1-2025 (37.745.287) = 65,7 %. Es una **proxy que mezcla periodos**, no la tasa oficial de actividad.
- `eps_L` es hipótesis. En el MVP las políticas no alteran fecundidad ni migración.
- La Fase 1 solo necesita el estado 2025. La Fase 2 se prueba en modo `prueba`.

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

- **Calibración:** `g_A` con la productividad por hora; `s_IG = IG_2025/Y*_2025` y `s_IP = IP_2025/Y*_2025` (3,0 % y 17,97 % si `x` = 0).
- **Pendiente antes de usar capital en Fase 2 (P1-C):** el inventario permanente desde 1995 necesita un capital en 1995 que no tenemos, y la inversión pública solo está descargada en términos nominales. El nivel inicial cambia el efecto de la inversión porque entra como razón `KG/KGb`. Mientras no se resuelva, solo se admite `alpha_g = alpha_p = 0`, declarado.
- **No estimable:** `alpha_g`, `alpha_p`, `delta_*`, `u_n`.
- **Limitaciones:** la productividad media fue 0,57 % anual en 1996–2025, 0,21 % en 1996–2007 y 1,63 % en 2008–2013 (efecto composición). La media depende mucho de la ventana. No hay capital humano ni tecnología endógena.

### 3.4 Demanda agregada, PIB y política fiscal

**Mecanismo:** el cambio de postura fiscal, los tipos y la demanda exterior mueven el PIB temporalmente respecto al potencial.

```text
impulso_pp[t] = sum_gasto    m_j * (z_j_ef[t] - z_j_ef[t-1])
              - sum_impuesto m_k * (z_k_ef[t] - z_k_ef[t-1])
              - eta_r * (r10[t] - r10[t-1])
              + m_X * s_X * (g_X[t] - g_X_base[t])
              + shock_D[t]
x[t] = rho_x * x[t-1] + impulso_pp[t] / 100          # x en fraccion
Y[t] = Y*[t] * (1 + x[t])
```

Todos los sumandos de `impulso_pp` están en pp y hay **una sola** división entre 100. `s_X = X_2025/Y_2025` = 0,3648 (fracción, constante). Ejemplos: `shock_D = −1` mueve `x` en −0,01; con `m_X` = 0,4, un `g_X` 1 pp por debajo de la referencia lo mueve en −0,00146.

**Propiedad que debe probarse:** una medida permanente tiene efecto de demanda **transitorio**, porque `x` vuelve a 0. Sus efectos permanentes solo llegan por el potencial y por las cuentas públicas.

- **Calibración:** no se calibra por regresión; son parámetros de sensibilidad.
- **No estimable:** todos los multiplicadores. Una regresión de PIB sobre gasto confundiría la causalidad en ambos sentidos.
- **Limitaciones:** multiplicadores constantes, sin dependencia del ciclo, sin expectativas ni anticipación. El `x` inicial no se ha estimado. No hay canal de competitividad: la inflación interior no afecta a `X` ni a `M` (P1-A). Un `g_X` persistentemente distinto de su referencia deja una brecha persistente (P1-D).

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

**Mecanismo:** la inflación interior tiene inercia y ancla, y responde a la brecha y a los costes salariales. El IVA y la energía mueven los precios de consumo. Los salarios siguen precios de consumo, productividad y holgura laboral.

```text
w[t]    = iota*pi_cpi[t-1] + (1-iota)*pi_obj + 100*g_A - gamma_u*(u[t-1]-u_n)
pic[t]  = omega*pic[t-1] + (1-omega)*pi_obj + phi*100*x[t]
          + psi*(w[t-1] - 100*g_A - pi_obj) + shock_pi[t]
Pd[t]   = Pd[t-1] * (1 + pic[t]/100)
V[t]    = 1 + chi * kappa_C * z_iva_ef[t]/100        # kappa_C = Y_2025/C_2025 = 1,81148 (fija)
N[t]    = N[t-1] * (1 + shock_energia[t]/100)
Pc[t]   = Pd[t]*V[t]*N[t]
pi_cpi[t] = 100*(Pc[t]/Pc[t-1] - 1)
pi_gdp[t] = 100*(Pgdp[t]/Pgdp[t-1] - 1)              # se calcula en el paso 10
W[t]    = W[t-1] * (1 + w[t]/100)
```

| Uso | Precio o inflación |
|---|---|
| Renta real, consumo real, remuneración real | `Pc` |
| Indexación salarial | `pi_cpi` retardada |
| Tipo real de la inversión | `pic` |
| G, inversión, exportaciones y gasto ligado al potencial | `Pd` |
| Deuda/PIB, prima de riesgo y ratios publicados | `PIB_nom` |
| Contraste histórico | `pi_cpi` con el IAPC; `pi_gdp` con el deflactor del PIB |

- `V` depende del **nivel** de `z_iva_ef` con una razón fija: al revertir la medida vuelve exactamente a 1. En spec-0.1 se acumulaban variaciones con una razón cambiante.
- Con `chi` = 1, 1 pp de IVA sube `Pc` un 1,81 % y, con el consumo en su cuota de 2025, `Pgdp` un 1 %. `Pd` no cambia.
- Como `kappa_C` es fija y la recaudación ex ante es `z·PIB_d`, el contenido en precios del impuesto, `Pd·(V−1)·C`, solo iguala `chi·z·PIB_d/100` si `C/Y` conserva su valor de 2025. En otro caso difiere en la proporción `(C/Y) / (C_2025/Y_2025)`. Es una aproximación aceptada a cambio de que `V` sea reversible y no dependa del consumo del mismo año.
- **Segunda ronda:** una subida del IVA en t eleva `w` en t+1 y, por tanto, `pic` y `Pd` en t+2, con coeficiente directo `psi·iota` (0,16 central). Es una **hipótesis** simétrica y desactivable. Toda comparación con IVA debe mostrar también `psi` = 0.
- Estabilidad: `omega + psi*iota < 1` es la condición de control propuesta; la estabilidad conjunta con la brecha se comprueba numéricamente en la Fase 2.
- **Calibración:** IAPC, deflactor, remuneración por asalariado, paro.
- **Diagnóstico:** salarios sobre paro retardado −0,32 (e.e. 0,08); inflación retardada 0,12 (e.e. 0,17, sin precisión). Subyacente sobre paro retardado −0,11 (e.e. 0,09). **El diagnóstico de precios se hizo con la inflación subyacente del IAPC, no con el deflactor**, que es lo que ahora mide `pic`; no sirve para calibrar `phi`.
- **No estimable:** `phi`, `psi`, `iota`, `chi`; `u_n` está confundido con la constante.
- **Limitaciones:** sin serie energética. `pi_cpi` supone que el consumo solo se separa del precio interior por las dos cuñas; no es así en la historia (2023: IAPC 3,4 %, deflactor del PIB 6,2 %). `pi_obj` = 2 % representa el objetivo del BCE, cuya fuente oficial falta registrar. No hay efecto directo del salario mínimo.

### 3.7 Tipos, coste de la deuda e inversión

**Mecanismo:** el tipo de mercado combina condiciones externas y una prima que depende de la deuda. El coste medio se ajusta despacio al renovarse la deuda.

```text
r10[t] = r10_2025 + dr_ext[t] + sigma_d*(d[t-1] - d_2025) + shock_spread[t]      (d = deuda/PIB, %)
i[t]   = i[t-1] + mu*(r10[t] - i[t-1])
Int[t] = i[t]/100 * D[t-1]

rr[t]  = r10[t] - pic[t]
dln IP[t] = dln Y*[t] + iota_y*(dln Y[t]-dln Y*[t]) - iota_r*(rr[t]-rr[t-1])/100
            - iota_cit*(z_is_ef[t]-z_is_ef[t-1])/100 + shock_I[t]
```

`d` = 100·`D/PIB_nom`. La prima es **lineal y simétrica**: menos deuda abarata en la misma medida que más deuda encarece.

- **Calibración:** tipo a 10 años, tipo implícito (4,07 % de media 1996–2025; 2,39 % en 2022–2025), FBCF real.
- **Diagnóstico:** FBCF **total** sobre crecimiento 1,46–2,45; sobre cambio del tipo ≈ −1,0 (e.e. 0,54–0,76, imprecisa y con endogeneidad).
- **No estimable:** `sigma_d`, `mu` (falta la vida media de la deuda), `iota_cit`.
- **Limitaciones:** la inversión privada incluye vivienda y no hay deflactor privado. La política del BCE es exógena y no reacciona a España.

### 3.8 Renta, consumo y sector exterior

**Mecanismo:** el consumo responde a la renta disponible real y corrige gradualmente la tasa de ahorro operativa. Las importaciones cierran la identidad.

```text
COMP[t] = COMP[t-1] * (W[t]/W[t-1]) * (E[t]/E[t-1])
YD[t]   = COMP + BEN - IRPF - COTIZ + z_hog*PIB_d          # nominal
dln C[t] = (1-c_y)*dln Y*[t] + c_y*dln(YD[t]/Pc[t]) + c_s*(s_op[t-1] - s_ref)/100
s_op[t] = 100 * (1 - Pc[t]*C[t] / YD[t])
X[t]    = X[t-1] * (1 + g_X[t]/100)
EXIST[t] = s_exist * Y[t]
M[t]    = C + G + IP + IG + EXIST + X - Y                  # volumen
```

#### Definición operativa única del ahorro

`s_op = 100 · (1 − consumo nominal / renta disponible nominal)`. `C` es **real** y `YD` **nominal**, así que el consumo se pasa a euros corrientes con `Pc` (no con el deflactor del PIB).

| | `s_op` (motor) | Tasa `B8G/B6G` |
|---|---|---|
| Cálculo | 1 − `P31_S14_S15` / `B6G` | `B8G` / `B6G` |
| Sectores | **Mezcla:** renta S14; consumo S14+S15 | S14 |
| 2025 | **10,05 %** | **11,94 %** |
| 1995–2025 | media 7,96 %; entre 4,30 % y 16,48 % | supera a `s_op` entre 1,20 y 2,07 pp |

- `YD` y `C` **no representan los mismos sectores**. En 2025 el consumo usado excede en 19.615 M€ al que implica `B6G − B8G`. Intervienen la cobertura sectorial del consumo y el ajuste por derechos de pensión (`D8`) que `B8G` incluye. Con los datos descargados **no se puede separar** cuánto corresponde a cada causa.
- `s_op` es un **indicador operativo provisional**: no se publica como «tasa de ahorro de los hogares» ni se compara con `B8G/B6G`. En el código es `OperationalSavingIndicator`.
- **Inicialización:** `s_ref = s_op[2025]`, calculada desde los niveles y no escrita redondeada. En el primer año el término de corrección es exactamente 0.
- `s_ref` es una **elección**: 2025 está por encima de la media histórica. Sensibilidad ±2 pp; un valor distinto implica un ajuste desde el primer año y así debe mostrarse.

- **Calibración:** renta (`nasa_10_nf_tr`), consumo real, exportaciones.
- **Diagnóstico:** consumo sobre renta real 0,87 (e.e. 0,20) con toda la muestra y 0,61 (e.e. 0,13) sin 2020–21. La renta real del diagnóstico se deflactó con el deflactor del consumo S14+S15.
- **No estimable:** `c_s` con fiabilidad.
- **Limitaciones:** `M` es **residual** y absorbe errores de las demás ecuaciones. Debe avisarse si `M/Y` sale de la banda observada en 1995–2025 ampliada en 5 pp, o si es ≤ 0. Nunca se recorta. `z_hog` es un residuo constante sobre `PIB_d`.

### 3.9 Ingresos fiscales

**Mecanismo:** cada impuesto es un tipo efectivo sobre una base macroeconómica. La política añade recaudación ex ante. La recaudación ex post cambia además porque cambian las bases.

```text
R0_k[t]      = R_k,2025 * (B_k[t] / B_k,2025) ^ elas_k          # parte sin politica
Ingreso_k[t] = R0_k[t] + z_k_ef[t]/100 * PIB_d[t]               # z_k = 0 en cotizaciones y resto
```

`R0_k` se calcula en niveles desde 2025: no acumula la política y no depende de la senda (si la base vuelve a su valor, el ingreso también). La fórmula recursiva de spec-0.1 no cumplía lo segundo con elasticidad distinta de 1.

| Impuesto | Base | `elas_k`: central [rango] | Diagnóstico (todo / sin 2020–21) |
|---|---|---|---|
| IVA | `Pd·N·C` (consumo nominal **sin** la cuña de política) | 1,0 [0,9; 1,4] **H** | 1,35 / 1,48 (e.e. 0,42–0,61) |
| IRPF | remuneración + prestaciones | 1,0 [0,8; 1,3] **H** | 0,77 / 0,80, sobre remuneración sola |
| Sociedades | `PIB_d` | 1,0 [0,8; 2,0] **H** | 2,09 / 2,21 (e.e. 0,61–0,78) |
| Cotizaciones | remuneración | 0,9 [0,8; 1,0] **D** | 0,81 / 0,88 (e.e. 0,07) |
| Resto | `PIB_d` | 1,0 [0,8; 1,2] **H** | — |

- **Limitaciones:** las regresiones mezclan cambios normativos con la respuesta de la base. Por eso el valor central es 1 salvo en cotizaciones. No hay microdatos ni distribución. No se modela fraude. No se asume que ninguna rebaja se autofinancie ni que no pueda tener efectos dinámicos.

### 3.10 Gasto, déficit y deuda

**Mecanismo:** el gasto sigue al **potencial**, no al PIB observado.

```text
G[t]     = (s_G  + z_g_ef[t]/100)  * Y*[t]                   # volumen
IG[t]    = (s_IG + z_ig_ef[t]/100) * Y*[t]                   # volumen
BEN[t]   = s_ben * Pd*Y* * (1 + theta_ben*(u[t] - u_2025)/100)
SUBV[t]  = s_sub   * Pd*Y*
RESTO[t] = s_resto * Pd*Y*
GEXT[t]  = gext_pct[t]/100 * PIB_d[t]                         # 0 salvo shock declarado
GastoTotal = Pd*G + Pd*IG + BEN + SUBV + Int + RESTO + GEXT
Saldo = IngresoTotal - GastoTotal
SaldoPrimario = Saldo + Int
SFA[t] = sfa_pct[t]/100 * PIB_nom[t]                          # M EUR
D[t]   = D[t-1] - Saldo[t] + SFA[t]
```

**Calibración de ratios.** Cada ratio de gasto se calcula sobre **la misma variable que usa su ecuación**, con `Y*_2025 = Y_2025/(1+x_2025)`. Así 2025 se reproduce con cualquier `x_2025`. El factor cíclico de `BEN` se ancla en `u_2025` observado (no en `u_n`), de modo que vale 1 en 2025.

#### Pensiones: módulo aplazado

No hay `PENS`, `z_pens`, `g_pens` ni multiplicador de pensiones.

| Gasto en el núcleo | Tratamiento |
|---|---|
| Todas las prestaciones `D62PAY`, **pensiones incluidas** | Un solo agregado `BEN` |
| Transferencias sociales en especie | Permanecen en las partidas económicas que ya las recogen; no se separan |
| COFOG (`GF02`, `GF10`, `GF1002`, …) | **Solo informativo.** No entra en ninguna ecuación ni se suma o resta a partidas económicas |

COFOG clasifica el gasto **por función** y `D62PAY` es una partida **económica**. En 2024, `GF10` (297.532) supera a todo `D62PAY` (268.686), así que `D62PAY − GF1002` no descompone nada.

Consecuencias del aplazamiento, que deben acompañar a cualquier resultado:

- `BEN` no responde al envejecimiento. **La sostenibilidad fiscal a largo plazo no es interpretable**; la deriva sería optimista si el gasto en pensiones creciera por encima del potencial.
- `BEN` crece con `Pd`, sin indexación al consumo: una subida del IVA o de la energía **reduce las prestaciones reales** del modelo. La norma de revalorización vigente debe verificarse en el BOE. Esto afecta a las comparaciones sobre IVA (P1-G).
- Las políticas de pensiones de ambos programas no pueden representarse.

- **Ajuste déficit-deuda:** `sfa_pct` central 0 (**H**). Media histórica +0,42 % del PIB (1,11 % en 2008–2013; −1,08 % en 2014–2019). Sensibilidad ±1 % del PIB. En el contraste histórico se usa el ajuste observado en M€.
- **No estimable:** `theta_ben`.
- **Limitaciones:** `RESTO` es un puente contable. No hay comunidades autónomas, Seguridad Social separada, reglas fiscales europeas ni **regla de reacción fiscal** por defecto (D-5): la deuda puede divergir y el motor debe mostrarlo.

### 3.11 Vivienda: excluida del MVP

No se implementan estado, ecuaciones, parámetros, instrumento, shocks, controles ni validación de vivienda. No hay stock actual ni viviendas terminadas, y los diagnósticos son inestables. Las ecuaciones exploratorias se conservan solo en la [versión 0.1](historico/P0_2_MVP_MODEL_SPEC_v0.1.md) y **no están aprobadas**. Las series de vivienda siguen en el inventario. La inversión privada agregada incluye la residencial sin separarla.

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
| `c_s` (por pp de ahorro) | 0,2 | 0–0,5 | H | |
| `s_ref` (%) | `s_op[2025]` | ±2 pp | C + H | §3.8 |
| `iota` | 0,8 | 0,5–1,0 | H | |
| `gamma_u` | 0,2 | 0,05–0,35 | D | Salarios |
| `omega` | 0,5 | 0,3–0,7 | H | |
| `phi` | 0,15 | 0,05–0,35 | H | |
| `psi` | 0,2 | 0–0,3 | H | |
| `chi` | 0,7 | 0,3–1,0 | H | |
| `sigma_d` (pp por pp de deuda) | 0,02 | 0–0,05 | H | |
| `mu` | 0,15 | 0,08–0,25 | H | |
| `sfa_pct` (% PIB) | 0 | −1 a +1 | H | Historia §3.10 |
| `theta_ben` (% de `BEN` por pp de paro) | 0,8 | 0,4–1,6 | H | Reescala el 2 de spec-0.1, que se aplicaba a 111.447 M€, a todo `D62PAY` |

| Ratio **C** (2025) | Definición |
|---|---|
| `s_G`, `s_IG`, `s_IP` | volumen / `Y*_2025` |
| `s_ben`, `s_sub`, `s_resto` | nivel / (`Pd·Y*`) de 2025 |
| `s_exist`, `s_X` | volumen / `Y_2025` |
| `z_hog` | resto de `YD` / `PIB_d` de 2025 |
| `kappa_C` | `Y_2025 / C_2025` |

Se calculan desde los niveles del panel; no se escriben redondeados. `u_2025` y `s_ref`, igual.

**Crecimiento exterior de referencia:** `g_X_base` queda **null** hasta resolver P1-D. La regla de spec-0.1 («igual al potencial inicial») no garantiza que `X/Y` se mantenga estable cuando el potencial cambia.

**Aviso de calibración:** el estado 2025 no es un equilibrio. Paro, ahorro, inflación y tipos se moverán aun sin políticas ni shocks. La **deriva base** debe publicarse antes de comparar escenarios. No se añaden factores correctores ocultos.

## 5. Políticas modificables

### 5.1 Convenciones

- `z` es la **desviación frente al statu quo de 2025**. En el escenario base `z = 0` para A y B.
- Los impuestos se expresan como **recaudación ex ante en pp de `PIB_d`**, el PIB sin la cuña de IVA de política (positivo = subir impuestos). **No son tipos legales:** no tenemos base para convertir «bajar el IVA general 1 punto» en recaudación (D-4).
- **Semántica temporal única:** `z_dec[t]` es el **nivel** de desviación decidido para el año t. Se fija antes de resolver t y no depende de resultados de t. `z_ef[t] = suma_s lambda_s * z_dec[t-s]`, con `suma lambda = 1` y `z_dec = 0` antes de 2027. Todas las ecuaciones usan `z_ef`. Si una decisión vuelve a 0, `z_ef` vuelve a 0 según el retardo. Ningún instrumento es una tasa acumulativa.
- Una futura regla de gobierno que reaccione a resultados solo podrá usar datos de t−1 o anteriores.
- **Quién controla:** en cada fila, el gobierno nacional de cada país gemelo, A (PSOE inicial) o B (PP inicial), con el mismo poder. Es una abstracción: en España varias competencias son compartidas o autonómicas.
- **Posiciones de PSOE y PP:** `null`. No se asigna ningún valor por partido hasta tener fichas de programa con fuente.

### 5.2 Instrumentos del MVP

Cinco instrumentos. **No se programan como escenarios en las Fases 1 y 2**; las ecuaciones aceptan `z_ef` como entrada para probarlas. **Evidencia «H»** = mecanismo económico habitual con magnitud hipotética, sin revisión de literatura en el repositorio. Rangos permitidos **H**: acotan el uso de un modelo lineal.

| # | Instrumento (id) | Inicial | Rango y unidad | Ecuaciones | Coste fiscal ex ante | Retardo `lambda` (t, t+1, t+2) | Efectos secundarios modelados | Evidencia |
|---|---|---|---|---|---|---|---|---|
| 1 | IVA (`z_iva`) | 0 (recaudado 6,77 % PIB) | −2 a +2 pp PIB | 3.4, 3.6, 3.9 | −z·PIB_d | 1; 0; 0 | Precios de consumo, renta real, consumo; segunda ronda | H |
| 2 | IRPF (`z_irpf`) | 0 (9,55 %) | −3 a +3 pp PIB | 3.2, 3.4, 3.8, 3.9 | −z·PIB_d | 1; 0; 0 | Renta disponible, oferta de trabajo | H |
| 3 | Sociedades (`z_is`) | 0 (3,17 %) | −1,5 a +1,5 pp PIB | 3.4, 3.7, 3.9 | −z·PIB_d | 0,5; 0,5; 0 | Inversión privada y capital | H |
| 4 | Consumo público (`z_g`) | 0 (19,20 %) | −2 a +2 pp potencial | 3.4, 3.10 | +z·Y* | 0,8; 0,2; 0 | Importaciones. **No** distingue sanidad, educación ni defensa | H |
| 5 | Inversión pública (`z_ig`) | 0 (3,00 %) | −1,5 a +2 pp potencial | 3.3, 3.4, 3.10 | +z·Y* | 0,4; 0,4; 0,2; capital +2 años | Capital público, deuda | H |

- **Aplazados:** pensiones, vivienda, salario mínimo (falta distribución salarial y sus efectos son debatidos), jornada (`h` queda exógena), defensa y energía por separado, subsidios específicos, control de alquileres. Es una limitación **no neutral**: omitirlos afecta a qué programas pueden representarse (D-6).

### 5.3 Cambio en un año concreto

Función de una fase posterior. Un cambio se registra como `{pais, instrumento, anio_decision, valor, duracion|null}`. Rige desde ese año hasta nuevo cambio o fin de duración. Años admitidos: 2027–2046. No hay efectos antes de la decisión.

## 6. Shocks y acontecimientos

**Diseño posterior a la Fase 2.** Ni shocks estocásticos, ni catálogo de eventos, ni réplicas forman parte de las Fases 1 y 2. En la Fase 2 los canales solo se usan como impulsos deterministas en tests.

### 6.1 Canales primitivos

| Canal | Variable | Unidad | Conversión en la ecuación |
|---|---|---|---|
| Demanda interna | `shock_D` | pp de brecha | /100 dentro de `impulso_pp` (§3.4) |
| Demanda exterior | `g_X − g_X_base` | pp de crecimiento | × `m_X` × `s_X` y /100 |
| Energía | `shock_energia` | pp sobre el precio de consumo | /100 en `N` |
| Inflación interior | `shock_pi` | pp | ninguna (`pic` en %) |
| Tipo externo / prima | `dr_ext`, `shock_spread` | pp | ninguna (`r10` en %) |
| Inversión | `shock_I` | log (fracción) | ninguna |
| Productividad | `shock_A` | log (fracción) | ninguna |
| Horas | `shock_h` | fracción | `h·(1+shock_h)` |
| Mercado laboral | `shock_u`; `shock_LF` | pp; fracción | ninguna |
| Hacienda | `sfa_pct`; `gext_pct` | % del PIB | /100 × PIB (§3.10) |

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
- **Recuperación:** los impulsos se disipan según las ecuaciones. La cicatriz es `cicatriz[t] = fraccion_permanente * max(0, -shock_D[t]) / 100`, en fracción, y se resta una vez a `ln A`; el rango es **H**.
- Un impacto `null` impide ejecutar el shock.
- `alcance: "especifico"` requiere país y justificación, y queda **excluido de la comparación base**. La respuesta distinta a un shock común surge solo de estados endógenos, como la deuda.

### 6.3 Catálogo inicial

Las magnitudes son **N**: se fijarán en la fase de implementación con un procedimiento documentado. Las cifras de la última columna son **resultados observados que ya incluyen la respuesta política**. Sirven para contrastar órdenes de magnitud, **no** para copiarlas como shock.

| Evento | Canales (signo) | Duración y recuperación (H) | Referencia observada en el panel |
|---|---|---|---|
| Pandemia | D−, X−, horas−, gasto+ | 1–2 años; rebote alto | 2020: PIB −10,9 %; horas/ocupado 1.678→1.563; saldo −9,9 % PIB |
| Crisis financiera | D−, I−, prima+, SFA+, A− | 3–6 años; parte permanente | 2008–13; paro 17,9 % (2009) → 26,1 % (2013); deuda 35,7 % (2007) → 100,0 % (2013) |
| Crisis inmobiliaria (sin bloque de vivienda: solo agregados) | I−, D−, u+ | 3–6 años | Licencias 633,4 mil (2007) → 31,2 mil (2013) |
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

- `Y = C + G + IP + IG + EXIST + X − M` en volumen.
- `PIB_nom = Pc·C + Pd·(G + IP + IG + EXIST + X) − [Pd·M + (Pc − Pcx)·C]` y `PIB_nom = Pd·Y + Pd·(V−1)·C`.
- Ingresos y gastos = suma de partidas; `Saldo = ingresos − gastos`; `SaldoPrimario = Saldo + Int`.
- `D[t] = D[t−1] − Saldo + SFA`, con todo en M€.
- Identidad de `YD`; `E = LF·(1 − u/100)`.

Tolerancia 0,01 M€ en cifras calculadas por el motor. Las cifras fuente usan la tolerancia de redondeo de §2.1.

La identidad de demanda se cumple por construcción de `M`: por eso hacen falta además las bandas de §7.2.

### 7.2 Comportamientos absurdos (aviso visible, sin recortar)

| Control | Umbral (H) |
|---|---|
| Paro | fuera de 3–30 % |
| Crecimiento real sin shock | |g| > 6 % |
| `pic` o `pi_cpi` sin shock | fuera de −2 a 8 % |
| Importaciones / PIB | §3.8 |
| Deuda / PIB | < 20 % o > 180 % |
| `s_op` | fuera de 0–25 % |
| Productividad observada | variación anual > 4 % sin shock |
| Capital, precios, niveles | `NaN` o negativos imposibles: **parada** |
| Oscilación | cambios de signo explosivos en `x` o `pi` |

### 7.3 Tests de neutralidad y propiedades

1. **Simetría:** mismas políticas ⇒ trayectorias A y B idénticas bit a bit.
2. **Intercambio:** permutar las políticas de A y B permuta exactamente los resultados.
3. **Base nula:** `z = 0` no genera impulso fiscal.
   - **Réplica estática (Fase 1):** con bases, precios y `u` iguales a 2025, las funciones de ingresos, gasto, ahorro y precios devuelven los niveles de 2025, con `x_2025` = −0,01, 0 y +0,02.
   - **Aislamiento del IVA:** un cambio de `z_iva` con todo lo demás fijo no altera `Pd` ni los valores nominales de G, inversión, exportaciones y gasto; al revertirlo, `V` vuelve a 1. Con `psi` = 0 tampoco hay segunda ronda.
4. **Transitoriedad:** `x` tiende a 0 tras una medida permanente.
5. **Sin retroactividad:** un cambio en el año `t` no altera años anteriores.
6. **Signo y retardo:** cada instrumento mueve sus variables directas según la tabla, con parámetros centrales.
7. **Reproducibilidad:** misma versión, datos, parámetros y seed ⇒ mismos resultados.
8. **Robustez ideológica obligatoria**, publicada junto a toda comparación:
   - todos los multiplicadores iguales (0,6);
   - segunda ronda activa y apagada (`psi` = 0);
   - canales de oferta apagados (`alpha_g`, `alpha_p`, `eps_L`, `iota_cit` = 0);
   - canales de oferta de gasto altos y fiscales bajos, y la combinación inversa;
   - `sigma_d` en 0 y en su máximo.

Si el signo de A − B cambia entre estas variantes, el resultado se etiqueta **«depende de supuestos»**.

**Advertencia:** el orden de A y B puede depender sobre todo de las diferencias **entre** multiplicadores hipotéticos. Apagar `alpha_g` mientras sigue `alpha_p` favorecería a un tipo de instrumento; los canales se evalúan por parejas y en conjunto.

## 8. Validación histórica

### 8.1 Límite de los datos

**Protocolo provisional: tiene problemas abiertos (P1-E) y debe cerrarse antes de ejecutarlo.** Muestra anual corta: 1995–2025 en general, pero paro desde 2009 y rupturas de definición. Hay dos periodos excepcionales (2008–13 y 2020–21). Son datos revisados hoy, no los disponibles en cada momento. Un backtest **no demostrará** que los efectos de las políticas sean correctos.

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

4. **Variables evaluadas:** crecimiento real, paro, `pi_cpi`, `pi_gdp`, remuneración, ingresos y saldo/PIB, deuda/PIB, consumo e inversión.
5. **Métricas:** MAE, RMSE, sesgo, aciertos de signo del cambio, error acumulado a 4–6 años y razón de RMSE frente a dos referencias ingenuas (último valor; media histórica anterior a la ventana).
6. **Criterio propuesto (D-7):** en 2014–2019 y 2022–2025, RMSE ≤ referencia ingenua en crecimiento y paro; error de deuda/PIB al final de la ventana ≤ 6 pp; sin avisos de §7.2 no explicados. El incumplimiento se publica. **No** se ajustan parámetros mirando repetidamente la ventana reservada.
7. **Sensibilidad:** uno a uno sobre todos los parámetros (gráfico tornado) y después conjunta por réplicas. Informar qué parámetros dominan la deuda 2046, el paro, el PIB per cápita y A − B.
8. **Horizonte largo:** ejecutar 2026–2046 sin shocks y revisar deriva, estabilidad y controles.
9. **Comparación de escenarios:** una política nula debe dar diferencia cero; dosis crecientes, respuestas coherentes.

## 9. Laboratorio de escenarios

**Diseño de fases posteriores; no se implementa en las Fases 1 y 2.**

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

## 10. Plan de implementación

Cada fase requiere aprobación explícita.

### Fase 1 — Núcleo contable y estado inicial (sin dinámica) · autorizada e implementada

Alcance ajustado en la autorización: sin políticas (sin términos `z`) y estado limitado a las variables contables.

| Incluye | Detalle |
|---|---|
| Esquemas | Observación y parámetro con unidad, tipo de origen y procedencia; `null` produce error |
| Estado 2025 | Cargado desde `core_v2`, sin cifras redondeadas a mano. Sin capital (P1-C) |
| PIB y componentes | Identidades en volumen y nominal, con `Pd`, `V` y `N` como entradas (§1.5) |
| Ingresos y gastos | Composición por partidas y funciones estáticas de §3.9–§3.10, con bases y variables macro **como entradas** |
| Déficit y deuda | Saldo, saldo primario, `D[t]` con SFA; intereses con `i` como entrada |
| Hogares | Identidad de `YD` y cálculo de `s_op` |
| Tests | Identidades 1995–2025 donde hay datos, réplica estática 2025, unidades, rechazo de `null` |

**No incluye** ecuaciones de comportamiento, capital, ejecución de 2026 ni multiplicadores. No necesita demografía. Las elasticidades y `theta_ben` pueden figurar como entradas, pero la réplica estática no depende de su valor. **Salida:** reproduce 2025 y todas las identidades.

### Fase 2 — Primer motor dinámico (solo modo `prueba`)

Actividad y brecha (§3.4), capital y productividad (§3.3), mercado laboral (§3.2, §3.5), salarios y precios (§3.6).

La lista de la Fase 2 no incluye consumo, inversión privada, sector exterior ni tipos dinámicos. **Cierre provisional (D-11):**

| Necesidad | Cierre en la Fase 2 |
|---|---|
| `r10`, `i` | Exógenos; sin prima |
| Consumo (para `PIB_nom`) | `C/Y` exógeno; sin retroalimentación de `s_op` |
| Inversión privada | `IP = s_IP·Y*`, de modo que `KP = KPb` |
| Exportaciones | `g_X − g_X_base` como entrada de prueba |
| Capital público | P1-C resuelto, o `alpha_g` = 0 declarado |

**Salida:** tests de unidades, estabilidad, transitoriedad, aislamiento del IVA y reproducibilidad con series ficticias. **Ninguna simulación de años futuros.**

### Fases posteriores (orden por decidir)

Consumo, inversión, exterior y tipos; instrumentos y ramas A/B; demografía oficial y año puente; backtest y sensibilidad; shocks y réplicas; pensiones; vivienda.

## 11. Limitaciones generales

- No es una previsión ni identifica efectos causales de partidos.
- Hogar, empresa y gobierno agregados: **sin pobreza, desigualdad ni efectos distributivos**.
- Sin sector financiero, balances privados, comunidades autónomas ni sector exterior financiero.
- Sin expectativas racionales ni reacción de agentes a políticas anunciadas.
- Sin vivienda ni política de pensiones; sin competitividad exterior.
- Relaciones lineales con parámetros constantes durante 20 años, expuestas a crítica de Lucas y cambios estructurales.
- La mayoría de parámetros de comportamiento son hipótesis.
- Los gemelos no interactúan: no hay migración, capital ni competencia fiscal entre A y B.
- Sanidad, educación, energía, instituciones, corrupción y elecciones quedan fuera.
- La precisión de 2040 es muy inferior a la de 2027; las cifras se deben redondear y acompañar de rangos.
