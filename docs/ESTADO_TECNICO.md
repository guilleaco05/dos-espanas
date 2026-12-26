# Estado técnico y documentos

Detalle interno del proyecto. La presentación general está en el [README](../README.md).

Experimento reproducible de escenarios comparados entre 2027 y 2047: 20 ejercicios anuales completos (2027–2046) y cierre al entrar en 2047.

## Estado

| Componente | Estado |
|---|---|
| Planificación y diseño del modelo | Especificación [spec-0.2](P0_2_MVP_MODEL_SPEC.md), con parámetros mayoritariamente hipotéticos |
| Datos | Panel anual `core_v2` construido desde originales oficiales (INE, Banco de España, Eurostat) |
| **Núcleo contable (Fase 1)** | **Funcional y probado:** estado observado de 2025, PIB y componentes, ingresos, gastos, déficit y deuda |
| **Motor económico (Fases 2 y 2.1)** | **Ejecutable y probado como código**, 2026–2046; salidas y backtest condicional [experimentales](FASE_2_MOTOR_MVP.md) |
| **Demografía y mercado laboral** | Integrado (`motor` 0.7.0): [población oficial; actividad y horas como supuestos](DEMOGRAFIA_Y_MERCADO_LABORAL.md) |
| **Pensiones y envejecimiento** | Integrado (`motor` 0.8.0) en los escenarios que lo activan: [experimental, sin reacción fiscal](PENSIONES_Y_SOSTENIBILIDAD.md) |
| **Ingresos legislados de pensiones** | MEI, solidaridad y tope máximo (`motor` 0.8.1): [experimental](INGRESOS_LEGISLADOS_PENSIONES.md) |
| **Pensiones por cohortes** | Altas, permanencias y bajas (`motor` 0.8.2): [experimental](PENSIONES_POR_COHORTES.md) |
| **Corrección de pensiones** | Viudedad y arranque (`motor` 0.8.3): [experimental](CORRECCION_PENSIONES_0_8_3.md) |
| **Preparación de escenarios** | [Catálogo, perfiles y capa de países gemelos](FASE_0_9_PREPARACION_ESCENARIOS.md) (Fase 0.9); las fichas ya tienen 17 áreas y las medidas extraídas |
| **Protocolo de comparación** | [Protocolo 1.3 vigente](PROTOCOLO_COMPARACION_POLITICA.md); versiones anteriores en `docs/historico/` |
| **Fase 1.1** | [Protocolo 1.1 y extracción](FASE_1_1_PROTOCOLO_Y_EXTRACCION.md): extracción completa, segunda revisión no independiente; [comparación documental](COMPARACION_DOCUMENTAL_29N.md). Sin simulaciones |
| **Preparación de la extracción** | [Fichas, senda de PIB propuesta, legislación común y archivo de programas](PREPARACION_EXTRACCION_PROGRAMAS.md) (previo a la extracción) |
| **Interfaz «Te toca gobernar»** | Presupuesto de una legislatura y comparación de dos Españas, solo en local ([guía](GUIA.md), [diseño](DISENO_JUEGO.md)): experimental |
| **Laboratorio** | Decisiones por economía en modo técnico y por consola ([guía](GUIA.md)): experimental |
| **Comparación de programas (v1)** | Ejecutada: [todo no concluyente por cobertura o no evaluable](RESULTADOS_COMPARACION_V1.md) |
| Proyecciones validadas | No existen |

**No hay un modelo validado.** El motor calcula trayectorias a partir de hipótesis y supuestos explícitos: no son previsiones ni proyecciones de España. La comparación de programas se ejecutó y no permite concluir nada sobre ninguno. Que el núcleo reproduzca 2025 comprueba la contabilidad, no un modelo económico.

```powershell
python -m motor                            # trayectoria experimental; no escribe ficheros
python -m comparacion.laboratorio --economia A --instrumento irpf --valor 1 --desde 2028 --financiacion F0   # laboratorio de decisiones (docs/DISENO_FASE_1.md)
python -m comparacion.laboratorio --economia A --partida defensa --valor 0.5 --desde 2028 --financiacion F0   # por partidas (docs/DISENO_FASE_3.md, motor 0.9.0)
python -m comparacion.laboratorio --economia A --instrumento cot_emp --valor -1 --desde 2028 --financiacion F0   # cotizaciones (docs/DISENO_COTIZACIONES.md, motor 0.10.0)
python -m interfaz                          # la misma herramienta en el navegador, solo en local
python -m motor --escenario escenarios/laboral/laboral_central_v1.json   # con demografía
python -m motor --escenario escenarios/pensiones/pensiones_central_v1.json   # con pensiones
python -m motor --escenario escenarios/ingresos/ingresos_legislados_v1.json   # con ingresos legislados
python -m motor --escenario escenarios/cohortes/cohortes_moderada_v2.json   # pensiones por cohortes (0.8.3)
```

## Uso del núcleo contable

Solo usa la biblioteca estándar de Python. Probado con Python 3.14. Las pruebas de citas necesitan `pdftotext` (poppler) y los PDF, que no se versionan. Desde la raíz:

```powershell
python -m nucleo_contable                  # cierre contable de 2025; no escribe ficheros
python -m unittest discover -s tests -v    # pruebas
python scripts/verificar_integridad.py     # originales, core_v2 y baseline; solo lectura (usa git)
```

Para regenerar productos derivados:

```powershell
python scripts/p0_2_core_build_v2.py       # reescribe data/processed/core_v2/
python scripts/trazabilidad_fechas.py      # reescribe data/trazabilidad/
```

El núcleo rechaza un `core_v2` cuyo contenido difiera de la versión sellada. **No ejecutes `scripts/p0_2_core_descarga.ps1`:** reescribiría datos originales.

## Estructura

| Ruta | Contenido |
|---|---|
| `nucleo_contable/` | Código de la Fase 1 y sello de `core_v2` |
| `motor/` | Motor de las Fases 2 y 2.1 |
| `comparacion/`, `politicas/` | Países gemelos sobre un entorno compartido; catálogo, perfiles y fuentes documentales |
| `parametros/`, `escenarios/` | Parámetros del modelo y supuestos exógenos |
| `resultados/` | Salidas simuladas |
| `data/raw/` | Respuestas originales y sus metadatos; no se modifican. `.gitattributes` impide que Git cambie sus finales de línea |
| `data/processed/core_v2/` | Panel de referencia |
| `data/processed/core/` | Versión anterior del panel, desactualizada y conservada. Su CSV trimestral no tiene sustituto |
| `data/trazabilidad/` | Fechas de publicación verificadas y desconocidas |
| `data/baseline_2026-11-27.json` | Observaciones iniciales; no es la referencia del núcleo |
| `scripts/` | Adquisición, transformación y verificación |
| `tests/` | Pruebas automáticas |
| `docs/` | Documentación; `docs/historico/` guarda versiones auditadas |

## Documentos principales

- [AGENTS.md](../AGENTS.md): reglas de trabajo y alcance autorizado.
- [PLAN_MAESTRO.md](../PLAN_MAESTRO.md): objetivo, metodología, neutralidad y fases del plan general. La numeración de fases autorizada es la de la especificación (§10).
- [FUENTES_OFICIALES.md](../FUENTES_OFICIALES.md): registro inicial de fuentes.
- [PROTOCOLO_INVESTIGACION_IA.md](../PROTOCOLO_INVESTIGACION_IA.md): extracción de programas y evidencia sin inventar impactos.
- [PROMPT_CODEX_PRIMERA_REVISION.md](historico/PROMPT_CODEX_PRIMERA_REVISION.md): primer encargo, de interés histórico.
- [Núcleo contable](FASE_1_NUCLEO_CONTABLE.md) · [Inventario de datos](P0_2_CORE_DATA_INVENTORY.md) · [Decisiones pendientes](P0_2_DECISIONS_AND_OPEN_QUESTIONS.md) · [Cierre administrativo](FASE_1_CIERRE_ADMINISTRATIVO.md)

## Limitaciones principales

- La fecha de publicación es desconocida para las observaciones de `core_v2`.
- El PIB de 2024–2025 y otras series figuran como provisionales; la ausencia de marca no significa «definitivo».
- Vivienda está fuera del alcance actual. Las medidas de pensiones de los programas están fichadas, pero ninguna entra en el motor.
- `data/source_registry.json` y `docs/REGISTRO_FUENTES.md` no recogen todavía las fuentes del núcleo; usa el inventario de datos. Las demográficas y laborales constan en `data/processed/demografia_v1/manifest.json`.
