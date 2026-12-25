# Diseño de la Fase 3: gasto por partidas

Fecha: 24-12-2026. Bloque 11. Aprobado por la ejecución continua (sin parada): las decisiones del §9 se tomaron con la recomendación del agente y están pendientes de que el responsable las revise.

Toda salida sigue siendo `experimental_no_validado`.

## 1. Alcance

1. Elegir gasto por partidas y traducirlo a `g` e `ig`.
2. Dividir `ig` en una parte que suma capital productivo y otra sin efecto de oferta modelado (D7).
3. Tres zonas de validez para los cinco instrumentos (D6).

No entran: efectos propios de cada partida, contenido importado por partida, transferencias nuevas ni pensiones.

## 2. De la partida al instrumento

`partida → funciones COFOG → operaciones SEC 2010 → instrumento`

| Partida (`id`) | Funciones COFOG | Nota |
|---|---|---|
| `defensa` | GF02 − GF0204 | No es la definición de la OTAN |
| `sanidad` | GF07 − GF0705 | |
| `educacion` | GF09 − GF0907 | |
| `i_mas_d` | GF0104, GF0105, GF0204, GF0305, GF0408, GF0505, GF0605, GF0705, GF0805, GF0907, GF1008 | Cada euro de I+D está aquí y en ninguna otra partida |
| `otras` | Total − las cuatro anteriores | Incluye el gasto en especie de protección social |
| `proteccion_social_no_contributiva` | Prestaciones en dinero | **No evaluable:** el motor no tiene un canal propio para transferencias. Se rechaza con ese motivo |

Los códigos se comprueban contra la lista de Eurostat en el bloque 12.

| Operación SEC 2010 (`gov_10a_exp`) | Va a |
|---|---|
| Remuneración (D1), consumos intermedios (P2) y compras en especie (D632) | `g` |
| Formación bruta de capital (P5) | `ig` |
| Todo lo demás (transferencias, subvenciones, intereses) | Ningún instrumento |

Para cada partida, `s_g` y `s_ig` son el peso medio de cada bloque en los tres últimos años publicados, **normalizado sobre la suma de ambos** (`s_g + s_ig = 1`). Es una aproximación: no resta las ventas de las administraciones.

**Unidad de una decisión por partida:** pp del PIB potencial de gasto en bienes, servicios e inversión de esa partida, sobre el nivel de partida. Las transferencias no forman parte de la palanca. Una decisión de `v` pp se convierte en dos decisiones del instrumento: `g = v·s_g` e `ig = v·s_ig`.

`data/processed/cofog_v1/composicion.json` guarda, por partida, `s_g`, `s_ig`, los años usados, el nivel observado en % del PIB y las huellas de los originales.

## 3. Ramas

- `Decision` admite un campo opcional `partida`. Solo es un rótulo: **no entra en la huella**, porque la huella usa las cifras ya traducidas.
- `decisiones_partida(id, partida, valor_pp, inicio, fin, financiacion)` devuelve las dos decisiones, `<id>-g` e `<id>-ig` (se omite la que sea 0).
- Una decisión con `partida` puede financiarse con F1. En la parte de consumo, la compensación y el aumento caen en el mismo agregado `g` y **se anulan** (el motor no distingue partidas dentro de `g`); la parte de inversión sí se paga recortando consumo. El resultado lleva ese aviso. Sin `partida`, `g` con F1 sigue prohibido.

## 4. `ig` dividido (D7)

Parámetro nuevo `theta_ig` ∈ [0, 1]: fracción de la inversión pública **decidida** que se acumula como capital productivo. Tipo hipótesis, igual para A y B.

```
I_prod[t] = I_G[t] − (1 − theta_ig) · z_ig_ef[t]/100 · Y*[t]
KG[t]     = (1 − delta_g) · KG[t−1] + I_prod[t]
```

- La demanda, las importaciones, el gasto y la deuda usan `I_G` completo.
- La inversión de partida y el capital de referencia no cambian: con `z_ig = 0` el valor de `theta_ig` no altera ningún resultado.
- Valor por defecto **1** (lo que hace el motor 0.8.3). No hay evidencia en el repositorio para fijar otro, así que toda decisión con `ig` se presenta como rango entre `theta_ig = 1` y `theta_ig = 0`.
- Los ficheros de `parametros/` no se editan: `load_parameters` añade `theta_ig` si falta.
- `motor/checks.py` usa la misma fórmula en la identidad del capital público.

## 5. Tres zonas (D6)

| Zona | Condición | Efecto |
|---|---|---|
| Validada | Dentro de los límites de la especificación §5.2 | Sin marca |
| Extrapolación | Fuera de ellos y dentro de la guarda técnica | Se ejecuta marcada; nombra instrumento, año, nivel, límite y ecuaciones. **Fuera de paquetes y conclusiones** |
| Inviable | Fuera de la guarda, o el motor no puede resolver | `fuera_de_rango`, `no_convergente` o `fuera_de_dominio` |

| Instrumento | Validada | Guarda técnica | Ecuaciones fuera de su dominio al extrapolar |
|---|---|---|---|
| `iva` | −2 a +2 | −6,77 a +10 | Cuña de precios y su reparto |
| `irpf` | −3 a +3 | −9,55 a +10 | Renta disponible y oferta de trabajo |
| `is` | −1,5 a +1,5 | −3,17 a +10 | Inversión privada |
| `g` | −2 a +2 | −10 a +10 | Demanda, importaciones y paro |
| `ig` | −1,5 a +2 | −2,99 a +10 | Demanda, importaciones y capital público |

El suelo de la guarda es quitar todo lo que hoy se recauda o se gasta (especificación §5.2), con tope en −10. El techo de +10 es una **guarda técnica sin evidencia**, no un límite económico. Corrección al implementar: el suelo de `ig` era −3, algo mayor que la inversión pública de 2025 (2,996 % del potencial), y habría dado inversión negativa; queda en −2,99 y el motor rechaza además una inversión pública negativa.

- En el motor, los límites validados siguen siendo los de por defecto. `PolicyChange(..., extrapolate=True)` admite hasta la guarda; sin esa marca, todo se comporta como hasta ahora. Los paquetes de programas nunca la usan.
- En el laboratorio, `ResultadoEconomia` añade `extrapolacion`: filas `(instrumento, año, nivel, límite)`. El estado sigue siendo `ejecutable`.
- Nada se recorta en silencio. El recorte intermedio de la iteración de financiación pasa a usar la guarda.

## 6. Doble contabilización

- Las partidas solo mueven `g` e `ig`. No tocan `social_benefits`, que es donde `motor/pensions.py` sustituye el gasto en pensiones.
- Las prestaciones en dinero (D62) quedan fuera de toda partida, así que ninguna pensión entra dos veces.
- I+D se resta de defensa, sanidad y educación.

## 7. Cambio de motor (plan §3.4)

1. Comprobar `resultados/codigo_motor_0.8.3.zip` contra su huella.
2. Versión `0.9.0`.
3. Regresión: con los instrumentos como antes (`theta_ig = 1`, sin extrapolar), los `results.csv` de la referencia salen idénticos byte a byte.
4. Generar `resultados/motor_0.9.0/`, `resultados/codigo_motor_0.9.0.zip` y `comparacion/referencia_v2.json`. `referencia_v1.json` y sus resultados no se tocan.
5. Actualizar `politicas/catalogo_v1.json`, `docs/CATALOGO_POLITICAS.md` y las pruebas que fijan versión o huellas, documentando el motivo.

**Pendiente para antes del bloque 19:** el protocolo 1.2 fija el motor 0.8.3 y trata `ig` como un solo instrumento. Hace falta una versión posterior que recoja este motor, `theta_ig`, las zonas y las cotizaciones por economía (plan §6).

## 8. Ficheros y pruebas

| Acción | Fichero |
|---|---|
| Crear (bloque 12) | `scripts/cofog_descarga.py`, `scripts/cofog_normaliza.py`, `data/raw/cofog_v1/`, `data/processed/cofog_v1/`, `docs/DATOS_COFOG.md` |
| Crear (bloque 13) | `comparacion/partidas.py`, `tests/test_partidas.py`, `resultados/motor_0.9.0/`, `comparacion/referencia_v2.json` |
| Modificar | `motor/{__init__,inputs,engine,supply,checks}.py`, `comparacion/{ramas,laboratorio}.py` |
| No tocar | `core_v2`, `parametros/*.json`, `referencia_v1.json`, `resultados/motor_0.8.3/` |

Línea de comandos: `--partida defensa` como alternativa a `--instrumento`.

Pruebas:
- `s_g + s_ig = 1` en cada partida; ningún código COFOG de I+D en dos partidas.
- Una decisión por partida da los mismos resultados que sus dos decisiones por instrumento, y la misma huella.
- `proteccion_social_no_contributiva` se rechaza con su motivo.
- Con `z_ig = 0`, `theta_ig` no cambia nada; con `z_ig > 0` y `theta_ig = 0`, el capital público y el potencial igualan al neutral.
- Regresión byte a byte de la referencia.
- Las tres zonas en sus bordes; sin `extrapolate` el motor rechaza como antes.
- Intercambio de A y B con decisiones por partida.

## 9. Decisiones tomadas sin consultar

| # | Decisión | Alternativa descartada | Por qué |
|---|---|---|---|
| 1 | La palanca por partida es solo bienes, servicios e inversión | Repartir también las transferencias | No tienen canal; repartirlas a escondidas cambiaría el gasto pedido |
| 2 | Un solo `theta_ig`, por defecto 1 | Un peso por partida, o por defecto 0,5 | Sin evidencia. Con 1 no cambia la referencia y el rango 1–0 queda visible |
| 3 | La extrapolación se activa sola en el laboratorio, con marca | Pedir permiso antes | El plan quiere poder explorar; la marca evita confundirlo |
| 4 | Guarda técnica: suelo natural y techo +10 | Sin guarda | Sin guarda salen recaudaciones negativas sin error |
| 5 | Las partidas pueden usar F1, con aviso | Prohibirlo | «Más defensa recortando otro gasto» es una pregunta legítima, y la respuesta honesta es que el modelo apenas la distingue |
| 6 | Pesos por media de tres años | Último año | Un año puede tener compras excepcionales |
