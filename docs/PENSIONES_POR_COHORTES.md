# Pensiones por cohortes (Bloque 0.8.2)

> **Corregido en 0.8.3** ([CORRECCION_PENSIONES_0_8_3.md](CORRECCION_PENSIONES_0_8_3.md)). Las cifras de este documento son las de 0.8.2. Dos tienen problemas: la viudedad está sobrestimada, y el crecimiento extra «observado» (1,16 / 1,08) y el resto (0,34 %) omiten parte de la subida de enero. De diciembre a diciembre el extra fue 1,41 % (2024) y 1,58 % (2025).

`motor` 0.8.2. **Resultados experimentales y no validados.** No son una previsión ni una política de ningún partido. No es un modelo actuarial.

```
python -m motor --escenario escenarios/cohortes/cohortes_moderada_v1.json
python scripts/cohortes_compara.py      # resultados/motor_0.8.2/cohortes/
python scripts/cohortes_descarga.py     # no sobrescribe originales
python scripts/cohortes_normaliza.py
```

## El 1,17 %: qué explican las altas y las bajas

El modelo anterior hacía crecer la pensión media, además de la revalorización, un 1,17 % que bajaba al 0,6 %. Con las altas y bajas anuales de la Seguridad Social (`descomposicion_observada.csv`):

| Puntos | 2024 | 2025 |
|---|---:|---:|
| Altas que cobran más que la media | 0,19 | 0,20 |
| Bajas que cobran menos que la media | 0,57 | 0,60 |
| Resto: lo que no explican esos flujos | 0,40 | 0,28 |
| Crecimiento extra observado (muestra intranual) | 1,16 | 1,08 |

El relevo en las **salidas** pesa más que las nuevas altas. En todo el sistema, las altas cobran un 3 % más que la media; en jubilación, un 8 %. La separación es contable, no causal, y compara dos mediciones con periodos algo distintos. El resto puede incluir revisiones, traslados, complementos o error de medición; no se ha podido separar.

## Mecanismo

Celdas por clase, sexo y edad (0 a 100 y más). Cada año:

| Grupo | Número | Pensión |
|---|---|---|
| Permanencias | Supervivientes, un año mayores | La suya × revalorización × resto |
| Fallecimientos | Riesgo de muerte INE por edad y sexo × factor de la clase | Media de su celda |
| Traslados | Incapacidad de 65 años o más que sobra del perfil y pasa a jubilación | Conserva la suya |
| Otras bajas | Supervivientes que sobran del perfil | Media de su celda |
| Altas | Las que faltan hasta el perfil | Pensión inicial de 2025 × índice |

**Número de pensiones:**

- En jubilación, el perfil de cobertura por edad solo fija el número **hasta los 70 años**. Después cada cohorte conserva sus pensiones y solo sale por fallecimiento. Aplicar la cobertura transversal de hoy habría dado de baja a personas vivas, sobre todo mujeres, al cumplir años.
- En las demás clases, el número es el del modelo anterior.

La pensión inicial es una media por clase y sexo, igual para todas las edades de entrada. La relación entre sexos sale de un solo mes (septiembre de 2026). Clases Pasivas no tiene cohortes y sigue la pensión media contributiva. Las no contributivas solo se revalorizan.

### Pensión inicial de las nuevas altas

| Variante | Regla (usa solo años anteriores) |
|---|---|
| **Moderada** | Sigue la base reguladora legal (LGSS art. 209): media de 25 años de salarios, con los dos últimos en nominal y el resto actualizado con precios. |
| **Ligada a salarios** | Sigue el salario por ocupado del año anterior. |
| **Contenida** | Como la ligada a salarios, y además la senda de la tasa de sustitución bruta del Ageing Report 2024 (76,3 % en 2025, 66,9 % en 2046). Solo esa ratio. |
| Estrés: precios | Constante en términos reales. No es una estimación. |

La **moderada es la referencia de las sensibilidades**. Se fijó por su mecanismo antes de obtener ningún resultado del modelo por cohortes. Después resultó ser **la de menor deuda en 2046 de las tres principales**. No debe leerse como la estimación más probable: use el rango.

La «contenida» **no es más contenida todos los años**: en 2030 y 2035 gasta más que la moderada, y desde 2040 queda por debajo. Aun así, en 2046 tiene algo más de deuda, por la senda previa.

**Carreras y bases de cotización:**

- No se dispone de microdatos de vidas laborales (MCVL).
- La base reguladora se aproxima con la remuneración por ocupado, no con bases de cotización.
- La pensión media de las altas de jubilación dividida por esa base fue estable en 2021–2025 (entre 0,0418 y 0,0430).
- Su variación anual media es +0,45 % desde 2021 y −0,37 % desde 2022. Como cambia de signo, el efecto adicional central es **cero**, con ambos valores como sensibilidad.
- El periodo cotizado proyectado por el Ageing Report (38,0 → 40,0 años) se ha descargado, pero no entra en el cálculo.

## Parámetros estimados e hipótesis

| Elemento | Naturaleza | Valor |
|---|---|---|
| Mortalidad | Proyección oficial: [INE, tabla 36774](https://www.ine.es/jaxiT3/Tabla.htm?t=36774) | 2026–2046 |
| Factor sobre la mortalidad | Calibrado: reproduce las bajas de 2025; constante después | Jubilación 1,04; incapacidad 1,37; viudedad 1,08 |
| Pensión inicial 2025 | Calibrada: relación entre la media de las altas y la de la plantilla | Por clase y sexo |
| Resto no explicado | Estimado (media 2024–2025); **supuesto** que llegue a 0 en 2036 | 0,34 % |
| Altas de jubilación | Supuesto | Hasta los 70 años (por encima, el 1,3 % de las de septiembre de 2026) |

## Comprobación del primer año

Simulación de 2026 frente a 2025 observado (`validacion.csv`). Las bajas por clase y la pensión de las altas se **calibran**: no validan nada.

| Sin calibrar | Modelo | Observado |
|---|---:|---:|
| Altas de jubilación | 387.700 | 375.300 |
| Edad media de las altas de jubilación | 65,2 | 65,3 |
| Pensión de las bajas / media (todo el sistema) | 0,87 | 0,86 |
| Altas totales | 689.000 | 629.000 |
| **Altas de viudedad** | **184.300** | **133.500** |
| Crecimiento del número de pensiones | 2,25 % | 1,53 % |
| Crecimiento extra de la pensión media | 0,92 % | 1,08 % (2025); 1,25 % (2026, hasta octubre) |

**El arranque empeora en gasto.** La nómina contributiva observada creció un 6,32 % interanual a octubre de 2026. El modelo agregado da 6,33 % y el de cohortes 5,98 %. La coincidencia del agregado compensaba errores: demasiado número y poca pensión media. En cohortes sigue sobrando número, sobre todo en viudedad. La pensión media se queda corta: no recoge la subida adicional de las pensiones mínimas en enero, y las altas de viudedad de más la reducen. **Parte del menor gasto del modelo nuevo puede ser un sesgo.** Igualar el 1,17 % en 2026, con el mismo descenso posterior, eleva la deuda de 2046 de 148,8 a 150,5.

## Efectos pendientes de las cotizaciones

| Elemento | Tratamiento | Efecto en 2046 (moderada) |
|---|---|---|
| Administraciones como empleadoras | Incremento × peso público de la remuneración (22 %) × parte patronal. Es gasto público y no reduce la renta de los hogares. **Cota superior**: parte de los funcionarios no cotiza a la Seguridad Social. El reparto patronal del MEI se aplica a todas las cuotas. | Gasto +0,09 % del PIB; deuda +1,06 puntos |
| Derechos por la base adicional del tope | La base adicional entra en la base reguladora de los años siguientes y sube las **nuevas** pensiones contributivas. Central: 100 %, sin recorte por la pensión máxima (**cota superior**). | Pensión inicial +0,69 %; deuda +0,13 puntos |
| MEI y solidaridad | No generan derechos: no entran en la base reguladora. Hay una prueba. El MEI es no computable por ley (art. 127 bis). La solidaridad grava la retribución por encima de la base de cotización. | Ninguno directo |
| Desempleo, FOGASA y formación profesional sobre la base adicional | Sin prestaciones adicionales | Ninguno |

La pensión máxima y su subida adicional de 0,115 puntos (DT 39.ª) no se modelan. Como el recorte por pensión máxima afecta mucho a las carreras completas por encima del tope, el 100 % probablemente exagera los derechos. El efecto del 0 % al 100 % es pequeño. Cada ingreso y cada gasto entra una sola vez; las pensiones se separan de D62, como antes.

## Resultados

Todos incluyen los ingresos legislados y el coste como empleadoras. El modelo agregado sin ese coste reproduce 0.8.1 (deuda 154,5 en 2046).

| Gasto en pensiones, % del PIB | 2026 | 2030 | 2035 | 2040 | 2046 |
|---|---:|---:|---:|---:|---:|
| Agregado (anterior) | 13,39 | 14,87 | 16,02 | 17,35 | 19,34 |
| Cohortes, moderada | 13,35 | 14,67 | 15,61 | 16,68 | 18,29 |
| Cohortes, salarios | 13,36 | 14,73 | 15,75 | 16,96 | 18,77 |
| Cohortes, contenida | 13,36 | 14,74 | 15,67 | 16,66 | 17,98 |

| Deuda, % del PIB | 2030 | 2035 | 2040 | 2046 |
|---|---:|---:|---:|---:|
| Agregado (anterior) | 106,9 | 116,6 | 129,0 | 155,5 |
| Cohortes, moderada | 106,7 | 115,6 | 126,2 | 148,8 |
| Cohortes, salarios | 106,7 | 115,9 | 127,1 | 151,3 |
| Cohortes, contenida | 106,8 | 115,9 | 126,8 | 149,3 |

| 2046 | Agregado | Moderada | Salarios | Contenida |
|---|---:|---:|---:|---:|
| Déficit, % del PIB | 9,96 | 8,83 | 9,31 | 8,65 |
| Cotizaciones del sistema − pensiones contributivas, % del PIB | −6,23 | −5,25 | −5,69 | −4,95 |
| Pensión media contributiva / remuneración media, % | 45,9 | 42,9 | 44,1 | 42,1 |

La deuda sigue creciendo en 2046 en todos los casos. En la moderada, frente al agregado, las pensiones son un 0,6 % más y la pensión media un 7,9 % menor (diferencias logarítmicas). Casi toda la diferencia es **pensión media**.

Moderada, todo el sistema contributivo:

| | 2026 | 2030 | 2035 | 2046 |
|---|---:|---:|---:|---:|
| Existentes, millones | 9,98 | 10,95 | 12,21 | 14,71 |
| Altas, miles | 689 | 749 | 787 | 825 |
| Fallecimientos, miles | 398 | 420 | 463 | 586 |
| Otras bajas, miles | 56 | 63 | 68 | 65 |
| Pensión media existentes, € al año nominales | 18.973 | 21.176 | 23.289 | 31.614 |
| Pensión media altas | 19.324 | 21.462 | 23.390 | 31.854 |
| Pensión media bajas (euros del año anterior) | 16.484 | 18.757 | 20.950 | 28.947 |

### Sensibilidades: deuda en 2046 (moderada 148,8)

| Cambio | Deuda |
|---|---:|
| Resto no explicado: cero / persistente | 146,4 / 151,6 |
| Efecto de carreras: −0,37 / +0,45 % anual | 147,1 / 150,8 |
| Pensión inicial constante en términos reales | 145,7 |
| Mortalidad INE sin calibrar | 149,6 |
| Revalorización: −0,5 / +0,5 puntos | 141,2 / 156,6 |
| Jubilación: un año más tarde / antes | 134,7 / 160,9 |
| Cobertura en las altas: −0,25 / +0,25 % anual | 146,9 / 150,7 |
| Migración: alta / baja / nula | 146,3 / 151,4 / 179,2 |
| Población de Eurostat | 155,9 |
| Demanda exterior coherente | 148,0 |

Con los parámetros experimentales v3, la moderada queda en 147,0. Los escenarios principales no generan avisos. Con migración nula, el modelo agregado sí genera uno. Las demás cifras están en `sensibilidades.csv`.

## Limitaciones

1. **Viudedad.** El número pasa de 2,35 a 3,60 millones porque sigue la cobertura transversal. La plantilla observada ha estado casi estable. Las altas no se derivan de las muertes de cotizantes y pensionistas ni de los cambios entre generaciones.
2. La mortalidad no varía con la cuantía de la pensión; la media de las bajas sale de la edad y el sexo. Las medias iniciales por edad vienen en grupos de cinco años.
3. El perfil de cobertura hasta los 70 años no cambia entre generaciones.
4. Retrasar la jubilación reduce las altas, pero **no** sube la pensión inicial por incentivos o más años cotizados.
5. No se modelan la fórmula individual de cálculo, la opción de cómputo vigente desde 2026, los porcentajes por años cotizados ni las pensiones mínima y máxima.
6. Siguen sin reacción fiscal, sin IRPF ajustado por cotizaciones y sin envejecimiento en sanidad ni cuidados. El modelo agregado y su documentación se conservan.

## Datos

- Nuevo: `data/raw/cohortes/` (un fichero, tabla INE 36774).
- Reutilizados: libro de pensiones de octubre de 2026 y Ageing Report 2024; salarios e IAPC de `core_v2`.
- Derivados: `data/processed/cohortes_v1/`.
- Código anterior: `resultados/codigo_motor_0.8.1.zip`.
