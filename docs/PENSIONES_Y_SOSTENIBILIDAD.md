# Bloque 2.8 — Pensiones y sostenibilidad fiscal

> **Motor 0.8.1:** los ingresos legislados posteriores a 2025 (MEI, solidaridad y tope) ya pueden activarse; ver [INGRESOS_LEGISLADOS_PENSIONES.md](INGRESOS_LEGISLADOS_PENSIONES.md). Las cifras de este documento son las de 0.8.0, sin ellos.

**Versión:** `motor` 0.8.0 · parámetros de referencia `motor_parametros_v1` · **Salidas experimentales, no validadas.** No son una previsión ni comparan políticas.

## Uso

```powershell
python -m motor --escenario escenarios/pensiones/pensiones_central_v1.json --salida <carpeta>   # incluye pensiones.csv
python scripts/pensiones_compara.py      # reescribe resultados/motor_0.8.0/pensiones/
python scripts/diagnostico_laboral.py    # reescribe resultados/motor_0.8.0/diagnosticos/
python scripts/pensiones_descarga.py     # no sobrescribe originales existentes
python scripts/pensiones_normaliza.py    # reescribe data/processed/pensiones_v1/ (necesita pdftotext)
```

El módulo solo se activa en escenarios con `pension_block` (exige `labour_block`). Sin él, las trayectorias son las de 0.7.0.

## Datos

26 originales en `data/raw/pensiones/` con SHA-256, URL y fecha de descarga (28-11-2026). Procedencia por serie en `data/processed/pensiones_v1/manifest.json`. En muchos ficheros la única fecha disponible es la de modificación HTTP o la actualización del dataset, no la de primera publicación.

| 2025 | Gasto, M€ | Pensiones | Fuente y definición |
|---|---|---|---|
| Contributivas del Sistema | 191.244 | 10.434.856 (dic.) | Intervención General de la SS: obligaciones en pensiones contributivas (182.526) más complementos a mínimos (8.718) |
| Clases Pasivas | 23.508 | 736.075 (dic.) | INSS: suma de las 12 nóminas mensuales |
| No contributivas | 3.751 | 462.568 (media) | IMSERSO, todo el Estado |
| **Total** | **218.503** (12,9 % del PIB) | | |

- **Pensionistas contributivos:** 9.438.579 (1,1056 pensiones cada uno).
- **Cotizaciones del Sistema de la Seguridad Social:** 176.918 M€, incluidos 4.935 M€ del MEI. No es el D61 de Contabilidad Nacional (223.230 M€ para todas las AAPP; el motor sigue usando este en las cuentas).
- **Perfil por clase, sexo y edad:** INSS, 1-10-2026. Solo se usa su forma; el nivel se ancla en 2025.
- **Referencias, no entradas del modelo:** Ageing Report 2024 (Comisión Europea) y Opinión 2/25 de AIReF (cifras transcritas a mano).
- **Contraste:** ESSPROS y Contabilidad Nacional por subsectores (fuente primaria IGAE). **No se usa COFOG** (GF1002 no es nómina de pensiones).

Control cruzado: el gasto contributivo ejecutado es 0,993 veces la nómina de diciembre × 14.

## Construcción

```
número[bloque,t] = observado 2025 · M[t]/M[2025],   M = Σ cobertura[sexo,edad] · población[sexo,edad,t]
índice[t]  = índice[t−1] · (1 + revalorización[t]) · (1 + efecto composición[t])
gasto[t]   = gasto 2025 · volumen[t] · índice[t]
revalorización[t] = máx(suelo, inflación de consumo[t−1] + extra)
```

- En las contributivas, cada clase pesa por su nómina.
- No contributivas: jubilación sigue a la población de 65+, incapacidad a la de 15–64; sin efecto composición.
- Clases Pasivas: proporción constante de la población de 65+.
- La cobertura se calibra con la población central y se aplica a cualquier escenario.
- El gasto está predeterminado (usa la inflación de t−1): no crea ciclos.

### Sin doble contabilización

Las pensiones ya estaban en las prestaciones (D62: 285.936 M€ en 2025). Se **separan**:

```
prestaciones = pensiones del módulo + resto
resto = fórmula anterior de prestaciones − (pensiones 2025 / Y*2025) · Pd · Y*
```

El resto (67.433 M€ en 2025) conserva la sensibilidad en euros al paro. Cuatro identidades anuales lo comprueban (40 con el módulo, 36 sin él). El gasto entra en déficit, deuda, intereses, renta disponible, consumo y base del IRPF por las ecuaciones existentes.

**Saldo mostrado** = cotizaciones del Sistema (176.918 × evolución del D61 simulado) − pensiones contributivas del Sistema. **No es el saldo oficial de la Seguridad Social**: esas cotizaciones financian también otras prestaciones y no se incluyen transferencias del Estado. En 2025 es −14.326 M€ (−0,85 % del PIB).

## Supuestos y parámetros (`pension_block`)

| Naturaleza | Elemento |
|---|---|
| Observado | Base 2025, perfil por edad, ratio pensiones/pensionista |
| Proyección oficial | Población (INE); Ageing Report y AIReF solo como referencia |
| **Estimado** (descriptivo, no causal) | Efecto composición inicial **1,17 %** anual: variación de la pensión media *dentro* del año, anualizada (2024: 1,16; 2025: 1,08; 2026 hasta octubre: 1,25). Tres datos; excluye las subidas de enero por encima de la revalorización general |
| **Hipótesis** | Todo lo demás |

Caso central: cobertura por sexo y edad constante; revalorización con la inflación de consumo del año anterior (el modelo usa su índice de precios de consumo, no el IPC; el suelo 0 refleja la regla que el proyecto entiende vigente, **no verificada con la norma en este bloque**); efecto composición que pasa linealmente de 1,17 % a **0,6 % en 2036**. El 0,6 % iguala a `g_A` con un argumento de estado estacionario (la pensión media real crece como el salario real). Se declara en el escenario y no sigue solo a `g_A`.

| Parámetro | Claves | Escenarios (`escenarios/pensiones/`) |
|---|---|---|
| Pensión media | `composition.start_pct`, `long_run_pct`, `convergence_year` | `composicion_observada` (1,17 mantenido), `composicion_nula` |
| Revalorización | `revaluation.extra_pp`, `fixed_pct`, `floor_pct` | `revalorizacion_mas/menos` (±0,5 pp) |
| Edad efectiva | `retirement_age.shift_years` (±3 máx.), años, `moves_activity` | `jubilacion_mas1/menos1`, rampa 2027–2035 |
| Cobertura | `coverage.retirement_change_pct` y otras dos | `cobertura_mas/menos` (±0,25 % anual) |

La edad efectiva interpola entre quinquenios (60–74): mueve a la vez cobertura de jubilación, actividad y Clases Pasivas. No cambia la pensión de quien se jubila más tarde. En 2025 la edad media observada de las altas de jubilación fue 65,3 años; el parámetro es un **desplazamiento**, no la edad.

## Resultados (simulados)

### Caso central

| | 2025 | 2030 | 2035 | 2040 | 2046 |
|---|---|---|---|---|---|
| Pensiones contributivas, millones | 10,43 | 11,69 | 12,97 | 14,20 | 15,43 |
| Pensionistas contributivos, millones | 9,44 | 10,58 | 11,73 | 12,84 | 13,96 |
| Clases Pasivas · no contributivas, millones | 0,74 · 0,46 | 0,83 · 0,51 | 0,94 · 0,55 | 1,04 · 0,59 | 1,14 · 0,62 |
| Gasto total, M€ corrientes | 218.503 | 287.990 | 358.084 | 452.997 | 606.532 |
| Gasto, % del PIB | 12,9 | 14,8 | 16,0 | 17,3 | 19,3 |
| Pensión media contributiva real, 2025=1 | 1,000 | 1,071 | 1,112 | 1,140 | 1,181 |
| Cotizaciones del Sistema, M€ | 176.918 | 206.521 | 235.415 | 270.469 | 322.327 |
| Saldo definido arriba, % del PIB | −0,85 | −2,35 | −3,49 | −4,83 | −6,65 |

2046 frente al mismo escenario sin módulo (demanda 0,6 % fija): saldo público **−10,5 %** frente a −3,3 %; deuda **160,2 %** frente a 111,9 %; PIB 1.975 frente a 1.949 miles de M€; IPC 2,90 % frente a 2,45 %. Con demanda coherente, la deuda es 159,9 %. La deuda sigue subiendo en 2046: **la senda no se estabiliza**.

El mayor PIB e inflación no son un beneficio demostrado: salen de transferencias sin financiación en un modelo movido por la demanda, sin reacción fiscal.

### Sensibilidad en 2046

| Supuesto | Gasto, % PIB | Saldo público, % | Deuda, % |
|---|---|---|---|
| Central | 19,3 | −10,5 | 160 |
| Composición observada · nula | 20,9 · 17,8 | −12,0 · −9,0 | 167 · 153 |
| Revalorización +0,5 · −0,5 pp | 21,3 · 17,5 | −12,6 · −8,6 | 172 · 149 |
| Jubilación +1 · −1 año | 18,2 · 20,4 | −8,9 · −12,0 | 148 · 172 |
| Cobertura +0,25 · −0,25 % anual | 19,9 · 18,7 | −11,2 · −9,9 | 164 · 157 |

Demografía (deuda 2046 con demanda fija · coherente): migración alta 158 · 151; migración baja 163 · 169; Eurostat 168 · 172; **migración nula 193 · 230**, con gasto 23,5–24,4 % del PIB y avisos de deuda; fecundidad, efecto casi nulo en este horizonte. Con `v3`, el central da 19,1 % y deuda 158 %.

**Estabilidad:** los diez escenarios de la carpeta llegan a 2046 sin avisos con `v1` y `v3`. En el central con `v1`, choques de demanda, inflación y energía dejan en 2042–2046 menos del 35 % de su efecto máximo en brecha e IPC. No es una demostración general, y numéricamente estable no significa fiscalmente sostenible.

## Contraste con las proyecciones oficiales

No se ha ajustado nada para acercarse a ellas.

| Gasto en pensiones, % PIB | 2025 | 2030 | 2035 | 2040 | 2046 |
|---|---|---|---|---|---|
| Modelo | 12,9 | 14,8 | 16,0 | 17,3 | 19,3 |
| Ageing Report 2024 | 13,7 | 14,3 | 15,4 | 16,2 | 17,0 |

AIReF: 13,3 % en 2029 y 15,3 % en 2041 (modelo: 14,5 y 17,7). Comparabilidad limitada: son proyecciones con otra base, otra macroeconomía y las reglas de su fecha.

**Por qué difiere** (cambio logarítmico 2025–2046, `descomposicion.csv`):

| | Modelo | Ageing Report |
|---|---|---|
| Gasto/PIB | +0,402 | +0,217 |
| Número (modelo: pensiones; AR: pensionistas) | +0,391 | +0,365 |
| Pensión media frente a salario | +0,051 (remuneración media) | −0,149 (ratio de prestación) |

El volumen se parece; **la diferencia está sobre todo en cuánto crece la pensión media frente al salario**. El Ageing Report la hace caer un 14 %; en el modelo sube un 5 % (con composición nula el gasto 2046 sería 17,8 %). En el modelo, además, el número crece 0,370 frente a los ocupados porque estos apenas crecen. Los dos ratios no tienen idéntica definición. En 2025–2030 el modelo sube mucho más deprisa (+1,9 puntos frente a +0,6): más número (+0,114 frente a +0,071), pensión relativa (+0,039 frente a +0,004) y un arranque macro débil.

**Contraste con 2026** (un solo mes frente a media anual; no es validación): a octubre, la nómina contributiva observada crece un 6,32 % interanual, el número de pensiones un 1,62 % y la media un 4,62 %. El modelo da 6,33 %, 2,28 % y 3,96 %. La coincidencia del gasto **compensa dos errores**: sobran pensiones y falta pensión media. Posibles causas, no contrastadas: cobertura constante pese al retraso de la jubilación (edad de altas 64,8 en 2022 → 65,3 en 2025) y el salto entre la población observada y la proyectada (65+: +2,6 %).

## Diagnóstico 1: paro 10,51 % → 11,4–11,7 %

Tablas en `resultados/motor_0.8.0/diagnosticos/`.

- **No es definición ni fuente del paro:** el modelo arranca con el mismo concepto EPA 15–74 y el valor observado.
- **Aritmética 2026** (laboral central, +0,86 pp): Okun +0,77, coste salarial heredado +0,14, retorno a `u_n` −0,05. El PIB cae 0,11 % (log) y el potencial sube 1,44 %.
- **Con activos constantes el salto ya existe** (+0,68 pp; PIB −0,59 %). La población proyectada añade 0,18 pp.
- **Demanda 2026** (técnico, aportaciones en % del PIB): inversión privada −0,38 y exportaciones −0,30.

| Contrafactual (uno cada vez; no se suman) | Paro 2026 | 2028 |
|---|---|---|
| Base | 11,37 | 11,72 |
| **Sin la pérdida de competitividad heredada de 2025** | **10,82** | 11,34 |
| Demanda exterior que acompaña a la oferta | 11,19 | 11,28 |
| Okun bajo (0,28) | 11,03 | 11,19 |
| Sin coste salarial sobre el empleo | 11,23 | 11,61 |
| `u_n` = paro 2025 | 11,42 | 11,89 |
| Sin retorno a `u_n` | 11,43 | 12,08 |
| Brecha inicial ±1 % | 11,37–11,38 | 11,67–11,78 |

**Conclusión:** son condiciones iniciales combinadas con la estructura del modelo. Lo que más pesa en 2026 es el precio relativo: el índice 2024/2025 es 0,982 y el retardo de un año lo traslada a las exportaciones de 2026; la caída de la inversión se amplifica por el acelerador. Para 2027–2029 pesa que la demanda exterior fija (0,6 %) no absorbe el crecimiento de la oferta. Además, el modelo no hereda el impulso de la demanda de 2025: el estado inicial son niveles, y el PIB había crecido un 2,6 % con los ocupados un 2,6 %. Esto último es una lectura de la estructura, sin contrafactual propio. No se ha descargado la EPA de 2026 y no se ha corregido nada.

## Diagnóstico 2: horas totales −2,2 %

El modelo multiplica **ocupados EPA** por **horas por ocupado de Contabilidad Nacional** (horas CN / ocupados CN interiores). La diferencia es exactamente el cociente entre ambos recuentos de ocupados.

| 2025, 100 × log | |
|---|---|
| EPA 15–74 frente a EPA 16 y más (edad) | −0,08 |
| EPA frente a Contabilidad Nacional, **mismo concepto de residentes** (22,22 frente a 22,79 millones) | **−2,53** |
| Concepto nacional frente a interior | +0,38 |
| Total (≈ −2,20 %) | −2,23 |

- Es **de definición y fuente**, no de cálculo. El grueso es la distancia entre encuesta y cuentas nacionales; con estos datos no se puede separar cuánto se debe a cobertura (EPA: hogares), población de referencia o métodos de estimación.
- No es constante: va de −1,4 % (2022–2023) a −4,6 % (2010).
- **No afecta a la economía simulada.** Usar 1.669 horas por ocupado EPA en lugar de 1.633 no cambia PIB, paro, inflación ni deuda (hay prueba); solo los niveles de horas y de productividad por hora. No se ha cambiado.

## Limitaciones

1. **No es una proyección de sostenibilidad.** No hay reacción fiscal ni regla de gasto; gasto sanitario y de cuidados siguen ligados al potencial, así que **el envejecimiento solo está recogido en pensiones**.
2. **Ingresos posteriores a 2025 sin modelar:** la senda del MEI y la cotización de solidaridad no están. Las cotizaciones siguen solo a la remuneración (D61 ≈ 13 % del PIB). Esto sube el déficit simulado; no se ha cuantificado cuánto con fuente propia.
3. La pensión media no depende de salarios, carreras de cotización, bases máximas ni reformas: el efecto composición es una senda impuesta y es el supuesto decisivo.
4. Cobertura por edad constante: sin efecto de cohortes (carreras femeninas), altas, bajas ni mortalidad propia. Interpolación gruesa de la edad de jubilación.
5. Clases Pasivas está cerrado a nuevos funcionarios desde 2011 según AIReF, que prevé que su peso baje a partir de 2035; la proporción constante sobre 65+ probablemente lo sobrestima a largo plazo.
6. La ratio pensiones/pensionista es constante y no hay solapamientos entre los tres bloques.
7. Obligaciones presupuestarias, nóminas y D62 de Contabilidad Nacional se tratan como el mismo concepto.
8. Bucle indexación–demanda: con inflación sobre el objetivo, sube la revalorización. Hereda las limitaciones de anclas del [bloque exterior](CIERRE_BLOQUE_EXTERIOR.md).
9. El perfil por edad es de 2026 y el arranque sobrestima el crecimiento del número de pensiones (véase el contraste).
