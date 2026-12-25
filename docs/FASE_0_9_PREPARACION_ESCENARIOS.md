# Fase 0.9 — Preparación de escenarios políticos

> **Aviso (24-12-2026): documento histórico.** Después, las fichas pasaron a `perfil_v2`, con 17 áreas y las medidas extraídas (PSOE 302, PP 168), y ambos PDF se archivaron.

Fecha: 29-11-2026. Motor sin cambios (0.8.3). **No se ha ejecutado ninguna comparación entre partidos** y no hay interfaz. Las políticas usadas en las pruebas son impulsos artificiales y no se publica ningún resultado de ellas.

## 1. Auditoría interna

| Comprobación | Resultado |
|---|---|
| Suite anterior a esta fase | 432 pruebas superadas |
| `scripts/verificar_integridad.py` | 41/41 originales, sello y reconstrucción de `core_v2` y baseline correctos |
| Reproducción de las cuatro salidas de `resultados/motor_0.8.3/` | Idénticas a las guardadas |
| Los 36 escenarios con `v1` y con `v3` | Todos se ejecutan sin error |
| Instrumentos en sus extremos (cada uno y todos a la vez) sobre las tres variantes `v2` | Todos se ejecutan con `v1` y `v3`; identidades superadas |
| Menciones a partidos que afecten al cálculo en `motor/` y `nucleo_contable/` | Ninguna |

«Se ejecuta» significa que la contabilidad cierra. No valida la economía ni revisa los avisos de comportamiento de cada combinación.

No se ha encontrado ningún error que impida continuar. Hay dos comportamientos que condicionan la comparación:

1. **Un cambio con duración vuelve a 0**, no al nivel que estuviera vigente. Con IVA +1 desde 2027, añadir «−1 solo en 2031» deja 0 desde 2032. La capa nueva lo resuelve con `override_years`, sin tocar el motor.
2. **La revalorización de pensiones no tiene año de inicio:** una regla distinta actúa ya en 2026, el año puente.

### Versiones de referencia

Identificadas en [`comparacion/referencia_v1.json`](../comparacion/referencia_v1.json), con huellas que una prueba verifica.

| Elemento | Referencia |
|---|---|
| Motor / especificación | 0.8.3 / spec-0.2 |
| Parámetros | `motor_parametros_v1` (referencia de desarrollo); `v3` experimental |
| Datos del núcleo | `core_v2`, sellado |
| Escenario neutral | **Rango** de `cohortes_moderada_v2`, `cohortes_salarios_v2` y `cohortes_contenida_v2` |
| Sensibilidad | `cohortes_moderada_demanda_coherente_v2` |
| Código | `resultados/codigo_motor_0.8.3.zip`, creado en esta fase antes de añadir ficheros nuevos |

Cualquier comparación debe presentarse sobre las tres variantes; ninguna es la central.

### Limitaciones que se conservan

- Modelo experimental y no validado; parámetros mayoritariamente hipotéticos.
- Elasticidades unitarias del comercio: hipótesis. Si el objetivo interior y la inflación exterior difieren, no hay estado estable.
- Sin reacción fiscal ni envejecimiento en sanidad y cuidados. Déficit y deuda no son una proyección de sostenibilidad.
- Pensiones: gasto de 2026 por debajo de la nómina observada, estado civil constante, viudedad calibrada en un año y retraso de la jubilación como rango.
- Ingresos legislados: bases estimadas, incidencia supuesta, cotas superiores y dos cotizaciones sin cuantificar.

## 2. Catálogo y disponibilidad

Detalle en [CATALOGO_POLITICAS.md](CATALOGO_POLITICAS.md) (fuente: `politicas/catalogo_v1.json`).

| Área | Disponibilidad hoy |
|---|---|
| IVA, IRPF, Sociedades | **Simulable**, como recaudación ex ante en pp del PIB. No admite tipos legales |
| Inversión pública | **Simulable**, como agregado |
| Gasto público | **Simulable** solo el consumo público. Transferencia extraordinaria: parcial |
| Cotizaciones | **Parcial**: activar o desactivar las tres medidas legisladas. Tipos generales: sin desarrollar |
| Pensiones | **Parcial**: revalorización y edad efectiva. Cálculo y cuantías: sin desarrollar |
| Salario mínimo, empleo, vivienda, energía | **Requiere desarrollo** |
| Defensa | **Requiere desarrollo** como instrumento propio |

Solo cinco palancas pueden diferir por país y año. Las «parciales» viven en el entorno compartido: un escenario puede cambiarlas para todos, pero la capa A/B no permite asignarlas a un solo país.

### Canales desiguales entre instrumentos

Esto afecta a la neutralidad antes de conocer ninguna propuesta:

- El consumo público solo mueve la demanda; la inversión pública eleva además el potencial. Un gasto en sanidad o educación no tiene efecto de oferta.
- El IRPF afecta a la oferta de trabajo; Sociedades y el IVA absorbido por márgenes, a la inversión; las cotizaciones no tienen instrumento.
- El IVA eleva las pensiones del año siguiente por la revalorización, pero reduce el valor real del resto de prestaciones.
- Los costes y beneficios de calidad, distribución o largo plazo de casi cualquier gasto no se ven.

La batería de robustez de la spec (§7.3.8) es anterior a la Fase 2.1: habla de multiplicadores que el motor ya no tiene. `motor/sensitivity.py` ofrece variantes estructurales, pero **no existe todavía una batería para diferencias A − B**.

## 3. Perfiles políticos y fuentes

- `politicas/perfiles/psoe.json` y `pp.json`: estructura idéntica, 12 áreas, **todas `pendiente_de_revision` y sin medidas**.
- `politicas/fuentes_documentales.json`: documentos registrados, estado de acceso y tipos de fuente pendientes.

Reglas que aplica `comparacion/perfiles.py`:

- Cada medida exige texto, documento registrado, URL, página o precepto, fecha, tipo de evidencia (`programa`, `presupuesto`, `legislacion`, `ejecucion`) y grado de concreción.
- Lo que no es programa exige además gobierno responsable y vigencia.
- Solo un compromiso operativo se cuantifica, con método, fuente de coste, año y rango del instrumento.
- Se rechazan claves no previstas, como etiquetas ideológicas o multiplicadores.
- «Revisada sin medidas» (no especificado) se distingue de «sin revisar».
- No hay conversión de perfil a política del motor.

El validador comprueba que los campos existen, **no que la evidencia sea cierta**: eso requiere revisión humana.

El esquema sigue los apartados B y C de `PROTOCOLO_INVESTIGACION_IA.md`, en JSON en lugar de los CSV de su apartado E. La categoría `not_specified` se registra como área revisada sin medidas.

### Fuentes (comprobadas el 29-11-2026)

| Fuente | Acceso |
|---|---|
| [PSOE: página de programas](https://www.psoe.es/transparencia/informacion-politica-organizativa/programa/) | **Bloqueado** al acceso automatizado |
| [PSOE: PDF 29N 2026](https://www.psoe.es/media-content/2026/11/PROGRAMAPSOE29N26.pdf) | **Bloqueado** (página anti-bots en lugar del PDF) |
| [PP: página del programa](https://www.pp.es/programa-electoral-pp-2026/) | Responde y enlaza al micrositio |
| [PP: PDF](https://programaelectoralpp.com/programa-electoral.pdf) | Responde; no guardado ni leído |
| [BOE: RD 806/2026](https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-20742) | Responde; título comprobado |

Presupuestos, legislación por área, ejecución y estimaciones de coste están pendientes, sin URL asignada. Las normas ya descargadas para el motor son fuentes de parámetros y no se atribuyen a ningún partido. No se ha ampliado la búsqueda estadística.

## 4. Arquitectura de escenarios

Capa nueva en `comparacion/`, fuera de `motor/`. `Environment` contiene estado inicial, parámetros y exógenos con shocks; cada país solo aporta su `PolicyInputs`.

| Requisito | Estado | Prueba en `tests/test_preparacion_escenarios.py` |
|---|---|---|
| Escenario neutral de referencia | Cumple | Reproduce las salidas y huellas 0.8.3 |
| A y B desde el mismo estado inicial | Cumple | Mismo estado, calibración y año 2026 |
| Políticas distintas | Cumple **solo con los cinco instrumentos** | Trayectorias distintas |
| Shocks externos compartidos | Cumple para shocks deterministas | Mismo shock en todos; sin efecto anterior |
| Trayectorias independientes | Cumple | Solo o acompañado da lo mismo; simetría e intercambio |
| Alternativa que cambia una política un año | Cumple | Solo cambia ese nivel decidido; sin retroactividad |
| Comparar sin modificar el original | Cumple | La salida original no cambia |

- `differences` devuelve filas por año e indicador, sin índice ni ganador, y **rechaza entornos distintos** (parámetros, exógenos, shocks o estado inicial). Comparar con y sin shock queda fuera de esta función.
- Un cambio de un año puede tener efectos posteriores por retardos, deuda y capital.
- Las ramas se rehacen desde 2025; el motor es determinista y el tramo anterior al cambio coincide exactamente.
- No hay guardado de mundos ni de ramas en disco, ni shocks estocásticos o Monte Carlo.

```python
from comparacion.escenarios import NEUTRAL, Environment, differences, override_years, run_world

env = Environment(load_initial_state(), load_parameters(), load_exogenous(ruta_escenario))
world = run_world(env, {"A": politica_a, "B": politica_b})
rama = run_world(env, {"A_alt": override_years(politica_a, "iva", 2031, -1.0)})
filas = differences(world, "A", rama, "A_alt", ["debt_gdp_pct"])
```

## 5. Bloqueos para empezar la comparación

| # | Bloqueo | Qué hace falta |
|---|---|---|
| 1 | La comparación PSOE–PP no está autorizada y el motor no está validado | Un encargo expreso que fije cómo se etiquetarán los resultados |
| 2 | Perfiles vacíos; el programa del PSOE no se puede obtener automáticamente | Descarga manual del PDF del PSOE (y conviene archivar ambos igual, con fecha y huella) y extracción simétrica con página |
| 3 | Los programas hablan de tipos y medidas; el motor, de pp del PIB. No hay conversión | Decidir qué fuentes de coste se admiten y qué pasa con lo que no tenga estimación |
| 4 | Siete de las doce áreas no tienen ninguna palanca simulable por país: cotizaciones, pensiones, salario mínimo, empleo, vivienda, energía y defensa | Medir, para cada partido, qué parte de sus medidas es representable y decidir qué se desarrolla. Hasta leer ambos programas no se sabe a quién perjudica la omisión |
| 5 | Canales desiguales entre instrumentos (apartado 2) | Aceptarlos por escrito o completarlos, y definir la batería de robustez para A − B |
| 6 | Pensiones y cotizaciones no pueden diferir por país; la revalorización no admite año de inicio | Desarrollo del motor si los programas lo requieren |
| 7 | Faltan reglas fijadas **antes de ver resultados**: medidas incluidas, financiación sin concretar, duración tras la legislatura, topes por rango y peso del historial (periodos de gobierno distintos) | Protocolo de comparación aprobado |

Riesgo de reproducibilidad, aparte de los bloqueos: el repositorio tiene un solo commit y casi todo el proyecto está sin versionar. La referencia se identifica hoy con huellas y un zip local. No se ha hecho ningún commit.

**Orden propuesto:** 7 → 2 → 3 → inventario de cobertura (4) → decidir desarrollos (5 y 6). El protocolo va primero para que no se escriba sabiendo qué favorece a quién.
