# P0.2.1 — Resolución de la auditoría independiente (hallazgos P0)

> **Aviso (24-12-2026): documento histórico.** Las correcciones que da por pendientes y el estado de fases y de Git están superados.

**Fecha:** 28-11-2026 · **Especificación corregida:** [spec-0.2](P0_2_MVP_MODEL_SPEC.md) · **Auditada:** [spec-0.1](historico/P0_2_MVP_MODEL_SPEC_v0.1.md)

## Alcance de esta revisión

**El texto de la auditoría de Gemini no se ha recibido** ni está en el repositorio. Solo se conoce el tema de cada hallazgo, tal como lo resume el encargo P0.2.1.

- Cada veredicto responde a: «¿existe en spec-0.1 un defecto en el tema indicado?».
- **No** evalúa los argumentos, cifras, gravedad ni soluciones de Gemini, incluida su fórmula de ahorro.
- Las soluciones de este documento son propias. Cuando se reciba el texto, habrá que contrastarlo punto por punto.

Las comprobaciones usan la especificación, `core_v2`, los originales y cálculos estáticos sobre 2025. No se ha simulado ningún año futuro.

## Resumen

| ID | Tema | Veredicto sobre el tema | Corrección en spec-0.2 | Estado |
|---|---|---|---|---|
| P0-1 | Unidades de `g_X` y `shock_D` | **Confirmado** | Todo el impulso en pp, una sola división entre 100 | Corregido en la especificación |
| P0-2 | `pi_IVA` en el deflactor del PIB | **Confirmado, con matiz:** el IVA sí afecta al deflactor del PIB, pero no a toda la producción | `pi_cpi` y `pi_gdp`; precio interior y cuñas | Corregido; segunda ronda pendiente de calibrar |
| P0-3 | `ahorro` | **Confirmado** | Definición única `s_op` e inicialización sin salto | Corregido; queda la mezcla de sectores |
| P0-4 | Simultaneidad de `z_pens` | **Confirmado:** hay ciclo, por el impulso nominal; la fórmula de `PENS` por sí sola no era circular | `z_pens` retirado; semántica temporal única | Corregido por retirada; pensiones aplazadas |
| P0-5 | `GF1002` / `D62PAY`, ratios y continuidad | **Confirmado** | Agregado `D62PAY` único; ratios y anclas coherentes | Corregido; efecto del aplazamiento abierto (P1-G) |
| P0-6 | Edades, activos y año puente | **Confirmado** | Edad fuera del núcleo; contrato de exógenos y modos | Especificación corregida; **2026+ sigue bloqueado** |

«Corregido» significa corregido **en el papel**. No hay código del motor que lo haya demostrado.

## P0-1. Unidades de `g_X` y `shock_D`

**Comprobación.** En spec-0.1 §3.4, `x` es una fracción (`Y = Y*(1+x)`; `phi*100*x` en §3.6). Los términos fiscales y de tipos se dividían entre 100. `g_X` está en % (`X[t] = X*(1+g_X/100)`), y §6.1 declaraba `g_X` y `shock_D` en pp. Ambos se sumaban **sin dividir**.

**Problema.** Efecto 100 veces mayor. `shock_D = −1` hundía la brecha un 100 %, es decir, `Y = 0`. Con `m_X` = 0,4 y `g_X` 1 pp bajo su referencia: −0,146 en vez de −0,00146.

**Solución.** Se agrupan todos los sumandos en `impulso_pp` y se divide una vez. Se añade una tabla de unidades (§1.4) y la conversión de cada canal (§6.1). La cicatriz pasa a `fraccion_permanente × max(0, −shock_D)/100`.

**Inconsistencias revisadas.** El mismo barrido encontró otro error de unidades: `D = D − Saldo + SFA` sumaba M€ y un SFA declarado en % del PIB. Corregido con `SFA = sfa_pct/100 × PIB_nom`. El «gasto extraordinario» del catálogo no tenía término en las ecuaciones: ahora es `GEXT`. `shock_h` queda nombrado. `rho_x`, `m` y `eta_r` conservan su significado.

## P0-2. Transmisión de `pi_IVA` al deflactor del PIB

**Comprobación.** `pi = pic + pi_IVA + energía`, y `P = P·(1+pi/100)` multiplicaba el PIB, consumo público, inversión, exportaciones, líneas de gasto y transferencias. Con 1 pp de IVA y `chi` = 0,7: `pi_IVA` = 1,27 pp; el PIB nominal subía **21.430 M€** frente a **16.900 M€** de recaudación ex ante; G e inversión pública, 4.757 M€; exportaciones, 7.817 M€.

**Matiz.** «El IVA no debe tocar el deflactor del PIB» también sería erróneo: el PIB a precios de mercado incluye los impuestos sobre productos. Debe subir solo por el contenido impositivo del consumo.

**Problemas adicionales.** La energía importada también revalorizaba toda la producción. Y `V` se acumulaba con una razón cambiante, así que revertir la medida no devolvía el precio inicial.

**Solución.** `Pc = Pd·V·N`; `PIB_nom = Pd·Y + Pd·(V−1)·C`; importaciones nominales `Pd·M + (Pc−Pcx)·C`. `V` depende del nivel de la medida con `kappa_C` fija. Separar los deflactores es necesario: `pi_cpi` deflacta renta, consumo y salario real e indexa salarios; `pi_gdp` es un resultado; `Pd` valora G, inversión y exterior. Tabla de usos en §3.6.

**Inconsistencias que habría introducido la corrección, y cómo se evitan:**

| Riesgo | Tratamiento |
|---|---|
| **Ciclo nuevo:** al depender `PIB_nom` de `C`, un impuesto `z·PIB_nom` crea `PIB_nom → C → YD → IRPF → PIB_nom` | Instrumentos, bases y gasto usan `PIB_d = Pd·Y` |
| La cuña inflaría las bases de Sociedades, «resto», `z_hog` e IVA | Bases `PIB_d`; IVA sobre `Pd·N·C`, para no contar dos veces |
| La indexación salarial devuelve el IVA a `Pd` | **Se mantiene a propósito:** retardada (t+2), coeficiente directo 0,16, desactivable; variante `psi` = 0 obligatoria |
| Las prestaciones ligadas a `Pd` no compensan el IVA | Declarado: reduce prestaciones reales (D-14, P1-G) |
| `kappa_C` fija | Si `C/Y` cambia, el contenido en precios no iguala exactamente la recaudación ex ante; documentado en §3.6 |
| `chi` < 1 | El PIB nominal sube menos que la recaudación: reduce márgenes, sin reparto entre rentas |
| `pic` pasa a medir el deflactor | Se inicializa con 3,048 %; los diagnósticos con IAPC ya no sirven para `phi` (P1-H) |

## P0-3. Ahorro de los hogares

**Comprobación.** spec-0.1 usaba `ahorro[t−1]` en el consumo **sin ninguna ecuación que lo definiera**, con `ahorro_ref` = 10. No decía si usar `B8G/B6G` (11,94 % en 2025) o `1 − C/YD` (10,05 %).

| Pregunta | Resultado |
|---|---|
| ¿`C` real o nominal? | En el modelo, **real**; `YD`, **nominal** |
| ¿Qué deflactor? | El de consumo, `Pc`. Con volumen encadenado sin reconvertir, el cociente de 2025 se desviaría más de 10 pp |
| ¿Mismos sectores? | **No.** `B6G` y `B8G` son de S14; el consumo es `P31_S14_S15` |
| ¿Diferencia con `B8G/B6G`? | Entre 1,20 y 2,07 pp en los 31 años; 1,89 pp (19.615 M€) en 2025 |
| ¿Por qué? | `B8G` incluye el ajuste por derechos de pensión (`D8`) y el consumo usado incluye las instituciones sin fines de lucro. **No se han descargado datos que permitan repartir la diferencia** |

Si se hubiese usado `B8G/B6G` con referencia 10, el primer año habría tenido un impulso de consumo de unos 0,39 % (0,2 × 1,94 / 100) debido solo a la definición. Con `1 − C/YD`, la referencia 10 casi coincidía por azar, mientras la media histórica es 7,96 %.

**Solución única.** `s_op = 100·(1 − Pc·C/YD)` y `s_ref = s_op[2025]` calculada. Corrección inicial exactamente 0. No se publica como tasa oficial.

**Inconsistencias revisadas.** El signo corrige hacia la referencia (ahorro alto, más consumo). La banda 0–25 % cubre el rango histórico de `s_op`. `Pc` es también el deflactor de la renta real de la ecuación. Persisten la mezcla de sectores y que 2025 como referencia es una elección (±2 pp). No se asume que descargar S14+S15 elimine la brecha con `B8G/B6G`: `D8` seguiría.

## P0-4. Simultaneidad de `z_pens` y semántica temporal

**Comprobación.** `PENS[t]` usaba `pi[t−1]`, sin ciclo propio. Pero el impulso de demanda (§5.2) era la diferencia de `PENS` **en pp del potencial nominal** de t. Ese impulso entraba en `x[t]` (paso 6), y el potencial nominal necesitaba `P[t]` (paso 8), que dependía de `pic[t]` y por tanto de `x[t]`. Además, `PENS` se calculaba en el paso 9.

**Problema.** Ciclo `x → pic → P → impulso → x`, contrario a «ningún paso necesita un valor posterior». Además, `z_pens` era una **tasa acumulativa**, mientras los demás instrumentos eran **niveles**: volver a 0 no deshacía la medida, en contradicción con las reglas de §5.

**Solución.** Retirar `z_pens`, `PENS`, `g_pens` y su multiplicador. Definir `z_dec[t]` como nivel fijado antes de resolver t, y `z_ef` como su retardo. Una regla futura solo podrá usar t−1.

**Inconsistencias revisadas.** Se reescribe la tabla de orden anual (§3.1) y se comprueba el ciclo nuevo descrito en P0-2. Los tests de aciclicidad verifican el grafo **declarado**; en Fase 2 habrá que probarlo en el código. Retirar pensiones crea limitaciones, no incoherencia contable (P1-G).

## P0-5. `GF1002`, `D62PAY`, ratios y continuidad 2025–2026

**Comprobación.**

1. `PENS` = cuota `GF1002` 2024 (10,32 %) × PIB 2025 = 174.489 M€; `OTRAS` = `D62PAY` − `PENS` = 111.447 M€.
2. `GF1002` es gasto **total** de una función; `D62PAY`, una partida **económica**. En 2024, `GF10` (297.532) supera a `D62PAY` (268.686).
3. `OTRAS` multiplicaba `(1 + 2·(u − 10)/100)`. Con `u` = 10,51 % valía 1,0102: **salto de 1.140 M€** sin que cambiase nada.

**Revisión del resto de ratios.**

| Elemento | Defecto en spec-0.1 | Corrección |
|---|---|---|
| `s_G`, `s_IG` | Se aplicaban a `Y*`; con `x_2025` ≠ 0 (rango admitido) no reproducían 2025 si se calibraban sobre `Y` | Calibrar sobre `Y*_2025` |
| `s_sub`, `s_resto` | Ligados a `Y`, procíclicos pese al texto de §3.10 | Ligados a `Pd·Y*` |
| Ingresos | Recursión `R·(1+elas·Δbase)`: con `elas` = 2, subir la base 10 % y revertirla no devolvía el ingreso | Función en niveles desde 2025 |
| `u` inicial | 10,5 redondeado: ocupados 2,9 mil por encima del dato | 10,5115 derivado |
| Prestaciones | Mezcla y salto | `BEN = s_ben·Pd·Y*·(1+theta_ben·(u−u_2025)/100)` |

**Qué queda en el núcleo.** Todo `D62PAY` (285.936 M€ en 2025), pensiones incluidas, en `BEN`. Con consumo público, inversión, subvenciones, intereses y resto suma el gasto total de 766.296 M€. COFOG es solo informativo.

**Inconsistencias revisadas.** Como el factor cíclico se aplica ahora a 285.936 y no a 111.447, mantener 2 habría multiplicado por 2,6 el estabilizador. `theta_ben` pasa a 0,8 % por pp, equivalente aproximado en M€ (sigue siendo **H**). `BEN` pierde envejecimiento e indexación: la sostenibilidad no es interpretable.

**Matiz sobre «continuidad».** Reproducir 2025 con entradas de 2025 es una condición contable. Que 2026 cambie respecto a 2025 por la dinámica (tipo implícito, salarios, paro) es esperable y no se ha forzado.

## P0-6. Edades, población activa y año puente

**Comprobación.**

- El estado listaba `N15_64` y activos 15–74, pero **ninguna ecuación convertía una cosa en otra**; `LF_exo` no tenía definición ni valores.
- Los grupos de edad se fechaban a 1-1-2025; los activos son media anual.
- `demo_pjan` termina en **2025**. Hay población total a 1-1-2026, no por edad.
- No hay `LF`, `h` ni PIB real anual de 2026. `g_X`, `LF_exo` y `h` para 2026 son nulos. Con la regla «`null` se rechaza», **el año puente no podía ejecutarse**, aunque la especificación lo daba por simulado.
- Las edades simples permiten construir 15–74 para 2025: 37.745.287 personas.

**Solución.** La edad sale del estado del núcleo (solo servía a pensiones y a construir activos). `LF_exo` se define como media anual 15–74. Cada exógeno lleva `tipo`. Modo `prueba`: datos ficticios, periodos abstractos, salida `no_publicable`. Modo `prospectivo`: rechaza nulos y ficticios.

**Inconsistencias revisadas.** El núcleo contable no necesita demografía. La Fase 2 puede probarse sin presentar futuro. El PIB per cápita queda condicionado a tener población. Que un `supuesto` explícito permita ejecutar en modo prospectivo **no** hace fiable el resultado.

## Fase 2: huecos detectados

La lista de la Fase 2 no incluye consumo, inversión privada, exterior ni tipos, pero precios (`PIB_nom` necesita `C`), capital (`KP` necesita `IP`) y brecha (`r10`, `g_X`) dependen de ellos. spec §10 propone cierres exógenos (D-11). El capital requiere además P1-C.

## Ecuaciones que cambian

| Bloque | spec-0.1 | spec-0.2 |
|---|---|---|
| Brecha | `g_X` y `shock_D` sin /100 | `x = rho_x·x₋₁ + impulso_pp/100` |
| Precios | Un `P`; `pi = pic + pi_IVA + energía` | `Pd`, `V`, `N`, `Pc`; `pi_cpi`, `pi_gdp` |
| PIB nominal | `Y·P` | `Pd·Y + Pd·(V−1)·C` |
| Salarios | Indexados a `pi` | Indexados a `pi_cpi` retardada |
| Ahorro | Sin definir; ref. 10 | `s_op`; `s_ref = s_op[2025]` |
| Consumo | Deflactor único | `YD/Pc` |
| Ingresos | Recursivos; `z·PIB_nom` | En niveles; `z·PIB_d`; bases sin cuña |
| Prestaciones | `PENS` + `OTRAS` | `BEN` único anclado en `u_2025` |
| Subvenciones y resto | `s·Y·P` | `s·Pd·Y*` |
| Deuda | SFA con unidades mezcladas | `SFA = sfa_pct/100·PIB_nom`; `GEXT` explícito |
| Políticas | Niveles y una tasa acumulativa | Cinco niveles `z_dec` → `z_ef` |
| Estado inicial | `u` 10,5; `pic` 2,4 | `u` 10,5115; `pic` 3,048 |
| Vivienda | Bloque experimental | Excluido |

## Pruebas

`tests/test_p0_2_1_spec_checks.py`: **24 pruebas nuevas**. Con las 10 anteriores, **34 de 34 superadas** (`python -m unittest discover -s tests -v`).

| Grupo | Qué comprueba | Naturaleza |
|---|---|---|
| P0-1 (2) | Conversión de unidades y factor 100 | Álgebra de referencia |
| P0-2 (6) | Dos identidades nominales; aislamiento y reversibilidad del IVA; recaudación con traslado íntegro; defecto anterior; energía | Álgebra de referencia sobre 2025 |
| P0-3 (4) | Brecha 1995–2025; valores 2025; real/nominal; corrección inicial nula | Datos y álgebra |
| P0-4 (3) | Ciclo antiguo, ciclo evitado y orden nuevo acíclico | **Solo el grafo declarado** |
| P0-5 (5) | COFOG ≠ partición; salto antiguo; réplica con tres valores de `x_2025`; cierre de partidas; dependencia de la senda | Datos y álgebra |
| P0-6 (3) | Réplica de ocupados; ausencia de 2026; edades 15–74 | Datos |
| Texto (1) | Símbolos retirados ausentes de las ecuaciones | Guarda documental |

**Límite:** las fórmulas de referencia están escritas dentro del propio test. Demuestran coherencia algebraica, **no** que una implementación futura sea correcta ni que el modelo sea económicamente válido. No se ha probado estabilidad dinámica.

## Qué queda bloqueado

| Bloqueado | Causa |
|---|---|
| Ejecutar 2026 o posteriores | `LF_exo`, `h`, `g_X` nulos |
| Capital en la Fase 2 con `alpha_g` > 0 | P1-C |
| Horizonte largo | P1-D |
| Backtest | P1-E, P1-H |
| Comparaciones políticas | P1-A a P1-E, P1-G, P1-H; literatura; programas |
| Sostenibilidad fiscal y pensiones | Módulo aplazado |
| Vivienda | Excluida |
| Cierre de la revisión frente a Gemini | Texto de la auditoría no recibido |

## ¿Puede autorizarse la programación del núcleo contable?

**Sí, la Fase 1 puede autorizarse**, limitada a spec §10. No depende de demografía, multiplicadores ni de los P1.

Condiciones:

1. Aprobación explícita y, preferiblemente, actualizar `AGENTS.md`, que hoy dice que el motor no está aprobado.
2. Aprobar `core_v2` como panel de referencia (D-9) y las identidades de precios de §1.5.
3. Aceptar que la revisión **no está contrastada con el texto de Gemini**. Si contiene otro defecto contable, habrá que corregirlo. Conviene aportarlo antes.

**No** se recomienda autorizar todavía la Fase 2: faltan D-1, D-11, D-13 y una decisión sobre P1-C.
