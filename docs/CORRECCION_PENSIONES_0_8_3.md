# Corrección del módulo de pensiones (motor 0.8.3)

Salida **experimental**. No es una previsión ni una proyección de sostenibilidad.

```
python -m motor --escenario escenarios/cohortes/cohortes_moderada_v2.json
python scripts/correccion_compara.py      # tablas en resultados/motor_0.8.3/
```

Los escenarios `v1` siguen reproduciendo la 0.8.2.

## 1. Viudedad

**Causa de la desviación.** La 0.8.2 mantenía fija la proporción de pensiones de viudedad por edad y la aplicaba a una población mayor creciente. Las altas eran el hueco hasta ese perfil: ningún fallecimiento intervenía. El exceso estaba en las mujeres (167.000 altas frente a 113.600 observadas en 2025); en hombres había defecto (17.400 frente a 19.900). La plantilla observada lleva estable en 2,35 millones desde 2022.

**Descartado:** no hay doble contabilización (los traslados de viudedad entran y salen por igual y no están en las altas iniciales; Clases Pasivas va aparte). La 0.8.2 no forzaba bajas en esta clase.

**Mecanismo nuevo** (`motor/widowhood.py`):

| Elemento | Fuente | Naturaleza |
|---|---|---|
| Población y mortalidad por edad y sexo | INE, proyecciones | Previsión oficial |
| Casados o con pareja registrada por edad y sexo | Censo 2021 (Eurostat `cens_21m`) | Observado en 2021; **constante: supuesto** |
| Diferencia de edad: 2,1 años en todas las parejas | Edad media al primer matrimonio, 1990–2024 (Eurostat `demo_nind`) | Aproximación: no es la distribución real de las parejas |
| Altas por cada fallecimiento «potencial»: 0,775 mujeres, 0,332 hombres | Altas de 2025 / fallecidos casados de 2025 | **Calibrado**, un año; constante |
| Bajas | Mortalidad general × 1,082 | Calibrado: bajas de 2025 |

Las pensiones ya concedidas solo salen por fallecimiento u otra baja. La proporción calibrada mezcla el derecho a pensión, las solicitudes, las parejas, los separados con pensión compensatoria y los fallecidos sin pensión en la Seguridad Social.

**Pensiones y pensionistas.** El modelo cuenta pensiones, que es lo que determina el gasto; la de viudedad es compatible con otra. En octubre de 2026 había 2,34 millones de pensiones de viudedad y 1,46 millones de pensionistas con viudedad como clase principal. La cifra de «pensionistas» del modelo sigue usando una ratio fija de pensiones por persona y es solo indicativa.

**Contraste fuera de la calibración** (enero–septiembre, 2026 sobre 2025): las altas de viudedad observadas variaron +0,2 % (hombres +6,2 %, mujeres −0,9 %); el modelo da +2,4 % anual (0.8.2: +38 %). El crecimiento simulado de las altas sigue algo alto.

## 2. Pensión media y arranque de 2026

**Error de medición de la 0.8.2.** El resto no explicado (0,34 %) salía de comparar enero con diciembre y anualizar. Así se perdía la parte de la subida de enero que supera la revalorización general (0,27 puntos en 2024, 0,51 en 2025 y 0,67 en 2026). El modelo avanza de diciembre a diciembre.

Ahora el resto se calcula con la ecuación del propio modelo: `(nómina dic − altas) / ((1 + revalorización) · nómina dic anterior − bajas) − 1`. Resultado: 0,14 % (2023), 0,57 % (2024) y 0,62 % (2025). Se usa la media de 2024–2025, la misma ventana que antes: **0,60 %**, que converge a 0 en 2036. **No entra ningún dato de 2026.** Incluye todo lo que no son altas, bajas ni revalorización general (también suspensiones y rehabilitaciones); los datos usados no permiten separar sus causas.

Crecimiento del gasto contributivo, en % (`descomposicion.csv`):

| Concepto | Obs. oct25–oct26 | Obs. media ene–oct | 0.8.2 (2026) | 0.8.3 (2026) |
|---|---:|---:|---:|---:|
| **Gasto** | **6,32** | **6,17** | **5,98** | **5,87** |
| Número de pensiones | 1,62 | 1,53 | 2,25 | 1,80 |
| Pensión media | 4,62 | 4,56 | 3,64 | 4,00 |
| Revalorización general | 2,70 | 2,70 | 2,70 | 2,70 |
| Altas | +6,71 | — | +6,96 | +6,60 |
| Bajas | −3,97 | — | −4,02 | −4,02 |
| Resto | +0,88 | — | +0,34 | +0,59 |

«Número» y «pensión media» son una descomposición (se componen multiplicando); «revalorización, altas, bajas y resto» es otra (suman). La columna octubre usa altas y bajas de octubre 2025 a septiembre 2026. Los meses de 2025 de la media enero–octubre se deducen de las variaciones interanuales publicadas.

El modelo da un paso anual completo; ninguna de las dos ventanas es el año 2026 cerrado. **La brecha persiste: −0,45 puntos frente a octubre y −0,30 frente a la media.** Frente a octubre: resto −0,29, altas −0,11, bajas −0,05. No se ha ajustado nada para cerrarla.

## 3. Resultados en 2046

Todos incluyen los ingresos legislados y el coste como empleadoras.

| | Gasto en pensiones % PIB | Saldo % PIB | Deuda % PIB |
|---|---:|---:|---:|
| Modelo agregado | 19,34 | −9,96 | 155,5 |
| Moderada 0.8.2 → 0.8.3 | 18,29 → **17,67** | −8,83 → **−8,18** | 148,8 → **145,2** |
| Salarios 0.8.2 → 0.8.3 | 18,77 → **18,12** | −9,31 → **−8,63** | 151,3 → **147,6** |
| Contenida 0.8.2 → 0.8.3 | 17,98 → **17,37** | −8,65 → **−8,01** | 149,3 → **145,7** |

Viudedad en 2046: de 3,60 a **2,54 millones** (2,35 a finales de 2025).

Cada corrección por separado, moderada (`pasos.csv`): solo viudedad, deuda 143,4; solo resto, 150,6; ambas, 145,2. Ninguna variante se elige por su deuda.

## 4. Retraso de la edad efectiva

Un año más tarde (rampa 2027–2035). Mueve cobertura y actividad: los años cotizados adicionales entran en los ingresos a través del empleo. El efecto sobre la pensión **inicial** no se puede estimar sin vidas laborales, así que se acota con parámetros legales: +2,28 % (un año más cotizado, art. 210.1 LGSS: 12 meses × 0,19 puntos de la base reguladora, tratados aproximadamente como % de la pensión) y +4 % (complemento por demora, art. 210.2). La cota superior supone que todas las altas obtienen ambos.

Deuda en 2046, % del PIB:

| Efecto sobre la pensión inicial por año | Moderada | Salarios | Contenida |
|---|---:|---:|---:|
| Sin cambio de edad | 145,2 | 147,6 | 145,7 |
| +1 año, 0 % | 131,1 | 133,2 | 131,5 |
| +1 año, 2,28 % | 131,9 | 134,1 | 132,4 |
| +1 año, 4 % | 132,6 | 134,8 | 133,0 |
| +1 año, 6,28 % (cota) | 133,5 | 135,7 | 133,9 |
| −1 año, 0 % | 157,4 | 160,0 | 158,0 |
| −1 año, 6,28 % (cota) | 154,2 | 156,7 | 154,9 |

Los efectos sobre la pensión inicial devuelven como máximo 2,4 puntos de los 14 que baja la deuda. Sin desplazar la actividad (moderada, 0 %) la deuda sería 134,9. El adelanto usa el mismo porcentaje con signo contrario; **no** reproduce los coeficientes reductores legales (arts. 207 y 208). No se modela el límite de la pensión máxima ni quién elige retrasarse.

## 5. Sensibilidades (moderada 145,2; `sensibilidades.csv`)

| Cambio | Deuda 2046 |
|---|---:|
| Viudedad: diferencia de edad 0 / 5 años | 144,7 / 145,7 |
| Viudedad: altas por fallecido casado −1 / +1 % anual (ilustrativo) | 144,5 / 145,9 |
| Resto: 0 / estimado 2023–2025 / persistente | 141,1 / 144,1 / 150,2 |
| Carreras −0,37 / +0,45 % anual | 143,6 / 147,1 |
| Revalorización −0,5 / +0,5 puntos | 137,6 / 153,0 |
| Migración alta / nula | 142,7 / 175,3 |

## 6. Limitaciones

- Estado civil constante en 2021. La caída de la nupcialidad reduciría las altas futuras; una vida conjunta más larga cambiaría la edad y la proporción de casados. No se ha estimado el efecto neto.
- La proporción de altas se calibra con un solo año. No se modela que más mujeres con carreras propias puedan generar más viudedades de hombres.
- La diferencia de edad es una media y no una distribución; la mortalidad de las personas casadas y viudas es la general.
- No hay contraste histórico del mecanismo antes de 2025: faltan aquí población observada y mortalidad histórica.
- El número de pensiones de las demás clases sigue el perfil de cobertura; en 2026 crece más que el observado.
- El gasto de 2026 queda por debajo de la nómina observada.
- Se mantienen las demás limitaciones de [PENSIONES_POR_COHORTES.md](PENSIONES_POR_COHORTES.md): sin cálculo individual, pensiones mínima y máxima ni reacción fiscal.

## Datos nuevos

Originales en `data/raw/cohortes_v2/` (Eurostat: censo y matrimonios; BOE: RD 1058/2022, RDL 8/2023 y RDL 1/2025). El RDL 3/2026 ya estaba descargado. Las altas y bajas por sexo, la nómina mensual y los pensionistas por clase salen del libro de pensiones ya existente. Derivados en `data/processed/cohortes_v2/` (`scripts/correccion_descarga.py` y `correccion_normaliza.py`).
