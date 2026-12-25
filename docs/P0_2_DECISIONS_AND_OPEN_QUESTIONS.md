# P0.2 — Decisiones y cuestiones abiertas

> **Aviso (24-12-2026): documento histórico.** El estado que recoge está superado: las fases 1 y 2 están hechas y el repositorio tiene commits. El avance está en `REGISTRO_EJECUCION.md`.

**Fecha:** 28-11-2026 (revisado en P0.2.1 y al cerrar la Fase 1) · Referencias: [especificación](P0_2_MVP_MODEL_SPEC.md) · [inventario](P0_2_CORE_DATA_INVENTORY.md) · [resolución de la auditoría](P0_2_1_GEMINI_AUDIT_RESOLUTION.md) · [versión anterior](historico/P0_2_DECISIONS_AND_OPEN_QUESTIONS_v0.1.md)

## 1. Decisiones

### 1.1 Decisiones de producto ya tomadas (encargo P0.2.1)

- Plan en dos fases: núcleo contable y de estado inicial; después, primer motor dinámico.
- Fuera por ahora: vivienda, política específica de pensiones, Monte Carlo, shocks estocásticos y escenarios políticos completos.
- La falta de proyecciones demográficas no bloquea el núcleo contable; sí impide presentar simulaciones futuras como fiables.
- Se contempla retirar `z_pens`; spec-0.2 lo retira.

### 1.2 Aprobadas con la Fase 1

- Autorización formal de la **Fase 1** ([resultado](FASE_1_NUCLEO_CONTABLE.md)).
- **D-9:** `core_v2` como referencia, sellada.
- Correcciones metodológicas de spec-0.2 aplicables al núcleo contable, incluidas las identidades de precios de §1.5.
- El 10,05 % se trata como **indicador operativo provisional**, no comparable. No cierra D-12 para fases posteriores.

### 1.3 Pendientes de aprobación

| ID | Decisión | Recomendación | Alternativa y coste | Necesaria antes de |
|---|---|---|---|---|
| **D-1** | Forma del motor | Brecha de producción; multiplicadores explícitos; importaciones residuales | PIB por ecuaciones de demanda: parámetros no identificables | Fase 2 |
| **D-2** | Calendario | Estado 2025, puente 2026, rondas 2027–2046 | Incluir 2047 (21 años) | Simulación futura |
| **D-3** | Demografía y activos | Proyección oficial 15–74 más supuesto de actividad explícito | Cohortes propias: mezcla mortalidad y migración | Simulación futura |
| **D-4** | Unidad de los impuestos | pp de `PIB_d`, recaudación ex ante | Tipos legales: sin fuente de rendimiento sería inventar | Instrumentos |
| **D-5** | Regla fiscal | Sin reacción automática; avisos | Regla activa: es una política en sí misma | Instrumentos |
| **D-6** | Instrumentos | IVA, IRPF, Sociedades, consumo público, inversión pública | Pensiones, vivienda, SMI y otros quedan fuera: **no es neutral** | Comparaciones |
| **D-7** | Aceptación del backtest | Fijar después de resolver P1-E y antes de ver resultados | — | Backtest |
| **D-8** | Parámetros hipotéticos | Solo versión de desarrollo; literatura antes de publicar | Publicar sin revisión: no recomendado | Publicación |
| **D-10** | Pobreza y desigualdad | Fuera del primer MVP | Requiere datos y módulo distributivo | Publicación |
| **D-11** | Cierre de la Fase 2 sin consumo, inversión, exterior ni tipos | Entradas exógenas de prueba (spec §10) | Ampliar la Fase 2 | Fase 2 |
| **D-12** | Ahorro | `s_op` operativo, `s_ref` = valor 2025 | Descargar la renta de S14+S15 para alinear sectores: mejora pendiente, no eliminaría por sí sola la diferencia con `B8G/B6G` | Fases posteriores (la Fase 1 solo calcula `s_op`) |
| **D-13** | Precios | `Pd` + cuñas `V` y `N`; segunda ronda activa con `psi` central 0,2 y variante 0 | Sin segunda ronda: más simple, pero impide ese canal | `V`, `N`: Fase 1; segunda ronda: Fase 2 |
| **D-14** | Prestaciones con pensiones aplazadas | `BEN` ligado a `Pd·Y*` y paro | Indexar a `Pc`: protege renta real, pero requiere verificar la norma y separar prestaciones | Comparaciones |

De D-13 solo están aprobadas las identidades nominales; la segunda ronda sigue pendiente. `AGENTS.md` ya refleja la autorización y sus límites.

## 2. Hallazgos P1: registrados, no resueltos

La descripción de cada tema se basa en el encargo y en la revisión propia; el texto de la auditoría no se ha recibido.

| ID | Tema | Problema | ¿Antes de comparar políticas? | Otro bloqueo |
|---|---|---|---|---|
| **P1-A** | Competitividad exterior y diferencial de inflación en la eurozona | `X` es exógeno y `M` residual: una inflación superior a la de la eurozona no cuesta competitividad. El ancla `pi_obj` no es un diferencial. Favorece sin coste las medidas que suben precios o salarios | **Sí** | Requiere demanda y precios exteriores |
| **P1-B** | Retorno productivo de algunos gastos | Solo la inversión pública eleva el potencial. Educación, sanidad o I+D dentro del consumo público solo tienen efecto de demanda transitorio, mientras Sociedades e IRPF sí tienen canales de oferta | **Sí:** resolver o excluir esas comparaciones, con variantes | No hay evidencia revisada para cuantificarlo; no se debe inventar |
| **P1-C** | Inicialización del capital físico | Falta capital inicial y deflactor de inversión pública; el nivel cambia el efecto marginal | **Sí** | **También antes de activar capital en la Fase 2**; si no, `alpha_g` = 0 |
| **P1-D** | Crecimiento exterior y potencial | `g_X_base` constante frente a un potencial variable puede desplazar `X/Y` y el residuo `M` durante 20 años | **Sí** | Antes de cualquier ejecución de horizonte largo |
| **P1-E** | Protocolo de backtest | Parámetros elegidos mirando la ventana reservada; ventanas de 4–6 observaciones; paro desde 2009; filtro de potencial que usa datos futuros; exógenos fiscales y exteriores endógenos; datos revisados; criterio ingenuo débil | **Sí:** sin protocolo cerrado no hay validación que citar | Cerrarlo antes de ejecutarlo y de fijar D-7 |
| **P1-F** | Vivienda fuera del MVP | **Decidido:** exclusión completa | El módulo **puede esperar**. La exclusión debe declararse en toda comparación y no pueden compararse políticas de vivienda | — |
| **P1-G** | Pensiones aplazadas e indexación de `BEN` (revisión propia) | Sin envejecimiento no es interpretable la sostenibilidad; sin indexación, IVA y energía recortan prestaciones reales | **Sí** para comparaciones de IVA, deuda o largo plazo | Requiere serie coherente de prestaciones contributivas y norma verificada |
| **P1-H** | Calibración de precios tras separar deflactores (revisión propia) | `pic` mide ahora el deflactor interior; los diagnósticos usaron IAPC subyacente. El deflactor del PIB es un proxy que incluye impuestos | **Sí** | Antes del backtest de precios |

**Orden:** P1-C antes de usar capital en la Fase 2 → P1-D antes del horizonte largo → P1-H y P1-E antes del backtest → P1-A, P1-B y P1-G antes de comparar. P1-F puede esperar.

## 3. Otras dudas metodológicas

1. **PIB potencial y brecha 2025:** no se observan. `x` = 0 con sensibilidad de −1 a +2 %.
2. **EPA y Contabilidad Nacional:** ocupados, horas y productividad usan conceptos distintos.
3. **IPC frente a IAPC y EPA INE frente a LFS:** deben etiquetarse.
4. **Vintage:** PIB 2024–25 provisional; diferencias IGAE/Eurostat. Recomendado: congelar el vintage descargado.
5. **Fechas:** la publicación de las observaciones de `core_v2` sigue sin verificar ([registro](../data/trazabilidad/fechas_publicacion.json)). Recuperarla antes de publicar resultados.
6. **Programas:** sin fichas PSOE/PP, ningún escenario puede llamarse «el programa de X».
7. **Sectores de renta y consumo:** `s_op` mezcla S14 y S14+S15.

## 4. Datos pendientes

| Prioridad | Dato | Para qué |
|---|---|---|
| Antes de simular futuro | Proyección oficial de población 15–74; actividad; horas | `LF_exo`, `h`, año puente |
| Antes de simular futuro | Observaciones 2026 como originales | Contraste del año puente |
| Antes de comparar | Demanda y precios exteriores (P1-A, P1-D); literatura sobre multiplicadores, oferta y capital (P1-B, D-8) | Comparaciones |
| Antes de comparar | Programas y su coste con fuente | Escenarios A y B |
| Antes de usar capital | Capital inicial o su base; deflactor de inversión (P1-C) | Fase 2 con capital |
| Pensiones (aplazado) | Serie de prestaciones contributivas; norma de revalorización (BOE) | Módulo y P1-G |
| Calibración | Paro anterior a 2009; energía; tipo BCE/Euríbor; vida media de la deuda; renta S14+S15 y ajuste D8; objetivo del BCE con fuente | Parámetros |
| Vivienda (aplazado) | Parque, terminadas, demoliciones y costes | Módulo futuro |

No se han verificado códigos ni URL de estos pendientes.

## 5. Riesgos

| Riesgo | Gravedad | Mitigación |
|---|---|---|
| El resultado A frente a B lo deciden hipótesis | Muy alta | Variantes de robustez (spec §7.3) |
| Instrumentos omitidos (pensiones, vivienda, SMI…) | Muy alta | Publicar qué medidas no son representables |
| Asimetrías P1-A, P1-B y P1-G | Muy alta | Resolver antes de comparar |
| Importaciones residuales que ocultan incoherencias | Alta | Bandas y avisos |
| Deuda a largo plazo sin envejecimiento ni regla fiscal | Alta | No presentar sostenibilidad |
| Sobreajuste con muestra corta | Alta | P1-E |
| Falsa precisión; datos ficticios tomados como proyección | Alta | Modo `prueba` sin años naturales y `no_publicable` |

## 6. Estado del repositorio y deuda técnica

- La v1 del panel está incompleta y se conserva; `core_v2` es el reemplazo propuesto. La serie trimestral sigue dependiendo de la v1, sin auditar de nuevo.
- `scripts/p0_2_core_descarga.ps1` reescribe originales si se ejecuta. Debe protegerse antes de usarse.
- Los sidecars IPVA declaran una codificación errónea.
- `data/source_registry.json`, `docs/REGISTRO_FUENTES.md` y `data/raw/README.md` no recogen P0.2.
- P0.1.1, P0.2, P0.2.1 y la Fase 1 siguen **sin commit**.
- **Finales de línea resueltos para `data/raw/**`:** `.gitattributes` los excluye de la conversión ([cierre](FASE_1_CIERRE_ADMINISTRATIVO.md)). Debe incluirse en el **mismo** commit que los originales, o en uno anterior. Opcional y no aplicado: tratar igual `data/processed/**`, `data/validation/**` y el baseline.
- `README.md` actualizado al estado de la Fase 1.
- Las versiones 0.1 se han copiado en `docs/historico/` porque Git no las conserva.

## 7. Siguiente paso (no iniciado)

La Fase 1 está terminada. Antes de pedir la **Fase 2** faltan: D-1, D-11, la segunda ronda de D-13 y una decisión sobre P1-C (resolver el capital inicial o declarar `alpha_g` = 0). La Fase 2 requiere autorización expresa.
