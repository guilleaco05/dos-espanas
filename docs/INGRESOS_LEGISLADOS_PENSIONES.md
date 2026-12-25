# Ingresos legislados de pensiones (Bloque 0.8.1)

> **Motor 0.8.2:** el coste de las administraciones como empleadoras y los derechos por el tope ya se tratan en [PENSIONES_POR_COHORTES.md](PENSIONES_POR_COHORTES.md). Las cifras de este documento son las de 0.8.1.

`motor` 0.8.1. Normas consultadas el 28-11-2026. **Resultados experimentales y no validados.** No son una previsión ni una política de ningún partido.

## Qué compara

| Escenario | Fichero | Ingresos |
|---|---|---|
| Actual | `escenarios/pensiones/pensiones_central_v1.json` | Cotizaciones con las reglas de 2025 congeladas: tipos de 2025 y tope fijo respecto del salario medio. Reproduce 0.8.0 byte a byte. |
| Legislado | `escenarios/ingresos/ingresos_legislados_v1.json` | Lo anterior más el incremento legal posterior a 2025. |

```
python -m motor --escenario escenarios/ingresos/ingresos_legislados_v1.json
python scripts/ingresos_compara.py        # resultados/motor_0.8.1/ingresos/
python scripts/ingresos_descarga.py       # no sobrescribe originales
python scripts/ingresos_normaliza.py
```

## Parámetros legales

Se extraen del XML del BOE y se cruzan con las órdenes anuales (`data/processed/ingresos_pensiones_v1/parametros_legales.json`). No se pueden cambiar desde un escenario.

| Medida | Norma y fecha | Calendario | Quién cotiza y sobre qué |
|---|---|---|---|
| MEI | [LGSS](https://www.boe.es/buscar/act.php?id=BOE-A-2015-11724) art. 127 bis y DT 43.ª, añadidos por [RDL 2/2023](https://www.boe.es/buscar/act.php?id=BOE-A-2023-6967) (BOE 17-3-2023; efectos 1-1-2023) | 0,6 (2023), 0,7, 0,8 (2025), 0,9, 1,0, 1,1 y 1,2 puntos desde 2029 hasta 2050 | Todos los regímenes y supuestos con cotización por jubilación. Base de contingencias comunes. En asalariados, 1,0 empresa y 0,2 trabajador desde 2029. Va al Fondo de Reserva. |
| Cuota de solidaridad | LGSS art. 19 bis y DT 42.ª, añadidos por RDL 2/2023 (en vigor 1-1-2025) | Tres tramos: 0,92 / 1,00 / 1,17 % en 2025; 1,15 / 1,25 / 1,46 % en 2026; sube cada año hasta 5,5 / 6 / 7 % en 2045 | Asalariados: retribución sobre el tope (hasta +10 %, de +10 % a +50 %, y más de +50 %). |
| Tope máximo | LGSS art. 19.3 y DT 38.ª (RDL 2/2023); art. 58.2-3 | Cada año: revalorización de las pensiones (inflación media, mínimo 0) **más 1,2 puntos**, de 2024 a 2050 | Eleva la base de quienes cobran por encima del tope. |
| Cuantías 2025 y 2026 | [Orden PJC/178/2025](https://www.boe.es/buscar/act.php?id=BOE-A-2025-3780) (25-2-2025); [RDL 3/2026](https://www.boe.es/buscar/act.php?id=BOE-A-2026-2548) (BOE 4-2-2026, convalidado); [Orden PJC/297/2026](https://www.boe.es/buscar/act.php?id=BOE-A-2026-7296) (BOE 31-3-2026) | Tope: 4.909,50 y 5.101,20 € al mes. MEI y solidaridad de 2026 coinciden con la LGSS | |
| Tipos aplicados a la base adicional | Orden PJC/297/2026 | Contingencias comunes 28,30; desempleo (contrato indefinido) 7,05; FOGASA 0,20; formación profesional 0,70 | |

El RDL 16/2025, que regulaba esto para 2026, fue derogado (resolución de 27-1-2026) y no se usa.

## Cálculo y ausencia de doble contabilización

El motor ya contiene los ingresos de 2025, incluidos el MEI al 0,8 % y la solidaridad de 2025, y los hace crecer con las bases. Solo se suma la **diferencia** con esas reglas:

| Componente | Fórmula |
|---|---|
| MEI | (tipo del año − 0,8 %) × base 2025 × g |
| Tope | base adicional × (28,3 % + MEI del año + 7,05 + 0,20 + 0,70) |
| Solidaridad | cuota con tipos y tope del año − cuota con tipos y tope de 2025 |

- g = remuneración de asalariados simulada / la de 2025.
- Tope relativo = (tope / tope 2025) ÷ (salario por ocupado / salario 2025).
- La subida del MEI sobre la base adicional se cuenta una sola vez, en la línea del tope.
- Un tope más alto **reduce** la base de la solidaridad. Está restado.
- Cinco identidades nuevas, 46 en total. Una compara por dos caminos las cotizaciones que reducen la renta de los hogares y las que ingresan las administraciones.
- Con ninguna medida, o con recaudación 0 %, el resultado es idéntico al escenario actual.

En el saldo de pensiones entran MEI, solidaridad y la parte del tope de contingencias comunes y MEI. Desempleo, FOGASA y formación profesional solo entran en las cuentas públicas generales.

## Bases: estimaciones, no parámetros legales

| Base | Método | Contraste |
|---|---|---|
| MEI | Recaudación 2025 de la IGSS (4.934,81 M€) entre el tipo medio devengado, 0,792 % (la nómina de diciembre de 2024 se liquida en enero, al 0,7 %). Base: 623.346 M€, el 76 % de la remuneración de asalariados. | Con tipo 0,80 % la deuda de 2046 cambia 0,03 puntos. La recaudación de 2024 (3.712 M€) implicaría una base un 14 % menor que la de 2025, incoherente con una remuneración que crece un 7 %. **No lo he podido explicar.** |
| Sobre el tope | [AEAT, Mercado de trabajo y pensiones 2024](https://sede.agenciatributaria.gob.es/AEAT/Contenidos_Comunes/La_Agencia_Tributaria/Estadisticas/Publicaciones/sites/mercado/2024/jrubikfd3ba377d194f23eb16b78f119e126b7f66239a7.html): exacta en los límites de tramo, interpolada entre ellos. Se actualiza con la remuneración de 2025. | Cuota de solidaridad 2025 estimada: **523 M€**. La prensa publica 418–422 M€ cobrados en 11 meses (unos 461 anualizados): sobrestimación del 13 % al 24 %. No se ajusta el caso central a una cifra de prensa. |

Límites de la fuente AEAT:

- Excluye País Vasco y Navarra (sesga a la baja).
- Incluye funcionarios que pueden no cotizar a la Seguridad Social (sesga al alza).
- Es salario **anual** por persona, y la cuota es mensual: una paga concentrada puede superar el tope un mes (sesga a la baja).
- No equivale a la base de cotización.

### Contraste con AIReF

[AIReF, Estudio 1/2026](https://www.airef.es/wp-content/uploads/2026/05/Pensiones/Estudio_Regla_Gasto_Pensiones-2026.pdf) (29-5-2026) usa microdatos de la Seguridad Social. Aquí se calcula cada medida **como la define AIReF**, no como incremento sobre 2025. No se ha ajustado nada.

| % del PIB | Modelo, media 2026–2046 | AIReF, media 2022–2050 |
|---|---:|---:|
| MEI completo (1,2 puntos) | 0,44 | 0,4 |
| Solidaridad completa | 0,10 | 0,1 |
| Tope frente a un tope que subiera solo con la inflación | 0,22 | 0,3 |

Los periodos y los supuestos macroeconómicos son distintos: es un contraste de orden de magnitud, no una validación.

El efecto del tope en el escenario legislado es **menor que el de AIReF por definición**. AIReF lo compara con un tope que sube solo con precios. El escenario actual de este motor ya mantiene el tope al ritmo del salario medio.

## Hipótesis de comportamiento

| Hipótesis | Central | Efecto de cambiarla (deuda 2046; central 154,5) |
|---|---|---|
| Parte del incremento que se recauda | 100 % | 50 %: 157,3 |
| Masa sobre el tope | AEAT | ×0,882 (cifra de prensa): 154,8; ×1,25: 153,7 |
| Forma de la distribución salarial | Constante respecto del salario medio | No probada |
| Incidencia | Toda la cuota, también la patronal, reduce la renta disponible; la remuneración total la fija la ecuación salarial | Ver efecto directo |

No hay efecto directo sobre salarios, coste laboral, empleo ni precios. Tampoco se resta del IRPF la menor base por cotizaciones, lo que sesga al alza la recaudación neta.

## Resultados

Escenario actual → legislado. En porcentaje del PIB.

| | 2026 | 2030 | 2035 | 2040 | 2046 |
|---|---:|---:|---:|---:|---:|
| Incremento de cuotas, M€ corrientes | 1.016 | 5.011 | 7.406 | 10.176 | 14.460 |
| Incremento de cuotas | 0,06 | 0,26 | 0,33 | 0,39 | 0,46 |
| Ingresos públicos, actual | 43,18 | 43,76 | 43,66 | 43,62 | 43,97 |
| Ingresos públicos, legislado | 43,24 | 44,04 | 44,00 | 44,00 | 44,41 |
| Saldo público, actual | −3,30 | −4,75 | −5,60 | −7,22 | −10,53 |
| Saldo público, legislado | −3,26 | −4,56 | −5,27 | −6,74 | −9,83 |
| Deuda, actual | 101,1 | 107,1 | 117,7 | 131,4 | **160,2** |
| Deuda, legislado | 101,1 | 106,8 | 116,4 | 128,4 | **154,5** |
| Cotizaciones del sistema − pensiones contributivas, actual | −1,20 | −2,35 | −3,49 | −4,83 | −6,65 |
| Ídem, legislado | −1,15 | −2,12 | −3,19 | −4,47 | −6,23 |

Composición del incremento en 2046 (M€): MEI 4.514; tope, Seguridad Social 4.964; tope, otras cotizaciones 1.338; solidaridad (neta de 2025 y del efecto del tope) 3.645. Tope legal en 2046: 9.881 € al mes **nominales y simulados**; un 14 % más alto respecto del salario medio que en 2025.

| Deuda 2046, puntos de PIB frente al actual | Aislada | Acumulada |
|---|---:|---:|
| MEI | −2,65 | −2,65 |
| Tope máximo | −1,89 | −4,57 |
| Solidaridad | −1,31 | −5,73 |

### Efecto directo y efecto con realimentación

| Reducción de deuda en 2046 | Puntos de PIB |
|---|---:|
| Efecto contable directo (misma economía que el escenario actual, con ahorro de intereses) | 7,1 |
| Con la realimentación del modelo | 5,7 |

Con realimentación, la renta disponible y el consumo caen. El PIB real es un 0,18 % menor en 2030 y un 0,06 % en 2046, y baja la inflación. En euros corrientes, en 2046 los ingresos suben solo 3.500 M€ frente a 14.460 M€ de cuotas, porque el PIB nominal es menor; el gasto también baja. Por eso se comparan porcentajes del PIB. Esta realimentación depende de la hipótesis de incidencia.

**Reglas de gasto:** no cambian. El gasto nominal en pensiones de 2046 es 4.150 M€ menor solo porque la misma regla de revalorización aplica una inflación simulada menor. En porcentaje del PIB sube 0,01 puntos.

En los diez escenarios de pensiones, la deuda de 2046 baja entre 5,6 y 5,8 puntos. Con `motor_parametros_v3`: 158,1 → 152,4. Ningún caso genera avisos. Detalle en `sensibilidades.csv`.

## Qué no está incluido

| Elemento | Estado | Motivo |
|---|---|---|
| Base mínima de autónomos societarios y familiares (LGSS art. 308.1.c; Orden PJC/297/2026, art. 18.4) | **Aplicable y sin cuantificar** | No hay datos del colectivo ni de sus bases en las fuentes usadas. AIReF estima casi 0,1 % del PIB por la subida de 2026. |
| Cotización adicional del 10,60 % de bomberos forestales y agentes forestales y medioambientales (RDL 3/2026, d.a. 3.ª) | **Aplicable y sin cuantificar** | No hay datos de bases de esos colectivos. |
| Resto de la reforma de autónomos (RDL 13/2022) | No integrado | Las tablas de 2026 prorrogan las de 2025. AIReF supone el despliegue completo hasta 2032, que requiere normas posteriores. |
| Subida condicional del MEI (RDL 2/2023, d.a. 2.ª) | **No activada** | AIReF concluyó en marzo de 2025 y ratificó en mayo de 2026 que no se supera el límite. La evaluación legal es trianual: la siguiente puede cambiarlo. |
| Accidentes de trabajo y enfermedades profesionales sobre la base adicional | Excluido | Tarifa distinta por actividad. |
| Efecto del tope en autónomos | Excluido | Depende de la base que elija cada uno. |
| Normas posteriores o futuras | Excluidas | Solo derecho aprobado a 28-11-2026. El MEI termina en 2050. |

## Limitaciones principales

1. **No es el efecto neto de la reforma sobre las pensiones.** Un tope mayor puede elevar pensiones futuras, y la ley también sube la pensión máxima inicial (0,115 puntos anuales adicionales, DT 39.ª). Las reglas de gasto no se han tocado.
2. **Cuota patronal de las propias administraciones.** El modelo cuenta el ingreso, pero no el mayor gasto de personal público. Cota superior aproximada: 0,09 % del PIB en 2046, aplicando el peso público de la remuneración de 2025 (22 %) y el reparto patronal a todo el incremento (`efecto_directo.csv`).
3. El tope depende de la inflación **de consumo simulada**, no del IPC. Si el salario por ocupado crece de forma distinta, cambia mucho su efecto.
4. Siguen las limitaciones de [PENSIONES_Y_SOSTENIBILIDAD.md](PENSIONES_Y_SOSTENIBILIDAD.md): sin reacción fiscal y sin envejecimiento en sanidad ni cuidados. La deuda sigue creciendo en 2046.

Nota sobre 0.8.0: el suelo 0 de revalorización, que entonces no se había verificado, figura en el art. 58.3 de la LGSS.

## Fuentes y trazabilidad

- Originales: `data/raw/ingresos_pensiones/` (10 ficheros, con sidecar y SHA-256). La recaudación del MEI viene del informe de la IGSS de diciembre de 2025, ya en `data/raw/pensiones/`.
- BOE: LGSS consolidada, RDL 2/2023, RDL 13/2022, Orden PJC/178/2025, RDL 3/2026 y Orden PJC/297/2026.
- AEAT: tabla por tramos de salario y metodología (ejercicio 2024).
- AIReF: [informe de la regla de gasto](https://www.airef.es/wp-content/uploads/2025/03/Informe_regla_de_gasto_de_pensiones/Resumen-Ejecutivo-Informe.pdf) (31-3-2025) y Estudio 1/2026. Las tres cifras por medida del Estudio 1/2026 están transcritas a mano en `scripts/ingresos_compara.py`.
- Prensa, **solo como contraste**: las direcciones figuran en `calibracion_2025.json`.
