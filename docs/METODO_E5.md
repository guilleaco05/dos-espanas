# Método E5: cálculo propio estático de recaudación (versión 1)

Fecha: 24-12-2026. Desarrolla el apartado «Cálculo propio (E5)» del protocolo 1.2, que manda en caso de duda.

**Estado: reglas fijadas, sin aplicar.** Revisado por Codex ([informe y resolución](revisiones/codex_2026-12-24/metodo_e5.md)). Se escribió sin abrir las fichas de medidas. La tabla de incidencia previa está en el protocolo (§ «Incidencia previa del cálculo propio») y no ha intervenido en ninguna regla.

## 1. Qué calcula

El efecto **estático y anual** sobre la recaudación de un cambio de parámetros de `iva`, `irpf` o `is`: mismas bases, sin respuestas de comportamiento ni efectos macroeconómicos.

- Entrada: impuesto, categoría, parámetros antes y después, ejercicio de datos.
- Salida: euros de ese ejercicio y pp del PIB nominal observado de ese ejercicio. Positivo = recaudar más.
- Conversión al motor: la del protocolo §4.2 para un cambio paramétrico (proporción constante sobre el PIB). No se proyectan las bases hasta 2046.
- Ejercicio de datos: para cada tabla, el último ejercicio publicado **a 24-12-2026** (fecha de corte). Es el mismo para todas las categorías de un impuesto; si las tablas de un impuesto no coinciden, el más reciente que tengan todas. Versión, URL, fecha de descarga y huella de cada tabla van al registro. Sin datos comparables bajo ese corte, la categoría no es calculable.

**Unidades.** Los tipos son siempre **fracciones** entre 0 y 1 (21 % = 0,21), también los de las escalas; un valor fuera de ese rango se rechaza. Los importes van en euros; la conversión desde la unidad de cada tabla se hace al normalizarla y se prueba. `λ` es una fracción y nunca menor que −1. Caso de control: subir un tipo de 0,21 a 0,22 sobre una base `B` da `0,01·B`.

## 2. Categorías calculables

Una categoría solo es calculable si la tabla oficial que exige existe y está archivada. Si falta, pasa a no calculable: no se sustituye por una estimación ni por una proporción.

| Id | Categoría | Datos exigidos | Fórmula |
|---|---|---|---|
| `irpf_escala_general` | Tipos o límites de tramo de la base general | AEAT: por intervalo de base liquidable general, declarantes, base y mínimo personal y familiar | `Σ_i N_i·[ΔT(b_i) − ΔT(min(m_i, b_i))]` |
| `irpf_escala_ahorro` | Tipos o límites de la base del ahorro | AEAT: por intervalo de base del ahorro, declarantes y base | `Σ_i N_i·ΔT(b_i)` |
| `irpf_deduccion` | Supresión de una deducción **existente**, o cambio proporcional de su porcentaje, sin arrastre a ejercicios futuros | AEAT: importe aplicado de esa deducción | `−λ·D`, con `λ` la variación relativa del porcentaje (supresión: `λ = −1`) |
| `iva_tipo` | Cambio de un tipo (general, reducido o superreducido) | Base imponible gravada a ese tipo | `(t₁ − t₀)·B_t` |
| `iva_reclasifica` | Paso de una categoría de bienes o servicios de un tipo a otro | Gasto de los hogares, con IVA, en esa categoría COICOP (INE) | `(t₁ − t₀)/(1 + t₀)·C_c` |
| `is_tipo` | Cambio de un tipo de gravamen para un grupo identificado en la estadística | AEAT: base imponible positiva gravada a ese tipo o de ese grupo | `(t₁ − t₀)·B` |

Con `b_i = base_i / N_i` y `m_i = mínimo_i / N_i`; `T(·)` es la cuota de la escala.

**No calculables:** las deducciones de Sociedades (tienen límites sobre la cuota y saldos que se arrastran años, así que el importe aplicado no dice cuánto cambiaría); los cambios de topes o límites de una deducción del IRPF, y las deducciones con arrastre; deducciones, exenciones, mínimos o regímenes nuevos; cambios de requisitos o de quién tiene derecho; tipo mínimo de Sociedades; impuestos nuevos; cotizaciones y gasto.

**Reglas de asignación:**
- El texto de la medida tiene que fijar **todos** los parámetros que la fórmula usa. Si falta uno, no hay E5. No se supone ninguno.
- En el IRPF, si no dice si el cambio es de la escala estatal, de la autonómica o de ambas, no hay E5.
- Una medida que mezcla una parte calculable y otra no, solo recibe E5 si el texto permite separarlas.
- Varias medidas sobre el mismo parámetro se calculan juntas, no sumando efectos sueltos.
- `iva_reclasifica` exige que **toda** la categoría COICOP tribute al mismo tipo `t₀` según la Ley 37/1992, sin partes exentas ni a otro tipo, y que la medida abarque la categoría entera. La tabla de correspondencia (categoría → artículo → tipo) se archiva antes de asignar. Si hay mezcla, no es calculable.

## 3. Aproximaciones declaradas

- La escala se evalúa en la base media del intervalo; como la cuota es convexa, se infraestima ligeramente el efecto en los intervalos que cruzan un límite.
- `iva_reclasifica` supone traslado completo al precio y cantidades fijas, y solo cuenta el consumo de los hogares.
- `is_tipo` no recalcula las deducciones limitadas por la cuota.
- `irpf_deduccion` no recoge que, al suprimir una deducción, otras puedan pasar a aplicarse por el margen de cuota que liberan.

## 4. Banda baja y alta

**Regla de selección de reformas, fijada antes de calcular ningún error.** Entran **todas** las reformas estatales del IRPF, el IVA y el Impuesto sobre Sociedades que cumplan a la vez:

1. primer efecto entre 2012 y 2025;
2. se expresan por completo con las categorías del §2;
3. tienen una estimación oficial E1 o E2 **estática** de su efecto en un año completo (memoria de análisis de impacto normativo, memoria económico-financiera, AIReF), publicada antes de su entrada en vigor o con ella;
4. existen las tablas del ejercicio anterior a su entrada en vigor.

**Inventario cerrado de candidatas.** Todas las normas que el análisis jurídico del BOE recoge como modificaciones de la Ley 35/2006, la Ley 37/1992 y la Ley 27/2014 con primer efecto entre 2012 y 2025. La lista se obtiene de forma automática, se archiva con su huella **antes de calcular ningún error** y no admite añadidos ni bajas a mano.

Para cada candidata se busca la estimación en este orden: memoria de análisis de impacto normativo, memoria económico-financiera del expediente en las Cortes e informes de la AIReF, con fecha de corte 24-12-2026. Se registra cada una: si entra, y si no, cuál de las cuatro condiciones incumple y la URL consultada. El procedimiento es el mismo para los tres impuestos; no se mira ni se anota qué gobierno la aprobó.

Error de la reforma `r`: `e_r = oficial_r / calculado_r − 1`.

Para una medida del impuesto `T` con cálculo `E`. **Baja y alta se refieren al tamaño del efecto,** no al orden numérico: `baja` es el extremo de menor valor absoluto, tanto si la medida recauda como si cuesta. Con `E = −100` y errores de −0,2 y +0,2, `baja = −80` y `alta = −120`.

```
baja = E · (1 + min(0, min_r e_r))
alta = E · (1 + max(0, max_r e_r))
```

Se ejecutan los dos extremos, sin promediar. La calculadora se prueba con `E` positivo y negativo. Sin ninguna reforma que cumpla la regla para un impuesto, **no hay E5 para ese impuesto**. Si algún `e_r ≤ −1` (signo contrario), tampoco.

## 5. Separación y asignación

- La calculadora vive en `calculadora/`. No importa `comparacion/` ni lee `politicas/perfiles/` ni `politicas/extraccion_v1/`; una prueba lo comprueba.
- Cada medida se asigna a categoría y parámetros en **dos pasadas independientes**, sin ver la otra ni ningún resultado. Las diferencias y su resolución se registran; si el texto literal no decide, no hay E5.
- Si existe una cifra E1 o E2 de la misma medida, prevalece y la E5 pasa a sensibilidad.

## 6. Registro y versiones

`politicas/metodo_e5_registro.json` anota versión, huellas del método, del código y de los datos, revisión independiente, aprobación y estado. Dos hitos, ambos anteriores a cualquier asignación:

| Hito | Cuándo | Qué queda fijado | Etiqueta |
|---|---|---|---|
| `reglas_fijadas` | Bloque 14 | Este texto, incluida la regla de selección de reformas | `metodo-e5-reglas` |
| `registrado` | Bloque 15 | Código, datos, reformas y bandas | `metodo-e5` |

Entre uno y otro solo se admite **retirar** categorías por falta de datos, anotándolo. Cualquier otro cambio, y todo cambio posterior a `registrado`, exige versión nueva.
