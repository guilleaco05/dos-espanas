# Informe de cobertura de paquetes_v1

Generado por `scripts/paquetes_cobertura.py`. **No editar a mano.** Sin simulaciones. Los recuentos no
miden importancia. «Parcial» solo cuenta en el paquete de sensibilidad: **el paquete central no representa
ninguna medida de ninguno de los dos**.

## 1. Fichas por estado

| Estado | PSOE | PP |
|---|---|---|
| declaracion | 6 | 2 |
| excluida_motor | 157 | 68 |
| excluida_sin_cifra | 143 | 98 |
| parcial | 1 | 1 |

## 2. Por área: fichas (de ellas, sin coste registrado)

| Área | PSOE | PP |
|---|---|---|
| cotizaciones | 3 (3) | 6 (6) |
| defensa | 9 (9) | 6 (6) |
| demografia_familia | 6 (6) | 4 (4) |
| educacion | 36 (36) | 14 (14) |
| empleo | 26 (26) | 6 (6) |
| energia | 10 (10) | 6 (6) |
| gasto_publico | 49 (47) | 36 (36) |
| inversion_publica | 13 (11) | 16 (16) |
| irpf | 7 (7) | 15 (15) |
| iva | 0 (0) | 4 (3) |
| otros_impuestos | 15 (15) | 16 (16) |
| pensiones | 9 (9) | 4 (4) |
| proteccion_social | 45 (44) | 12 (12) |
| salario_minimo | 3 (3) | 0 (0) |
| sanidad | 29 (28) | 11 (11) |
| sociedades | 2 (2) | 2 (2) |
| vivienda | 45 (44) | 11 (11) |

## 3. Balance anual de financiación (paquete de sensibilidad)

Millones de euros. La financiación representada es 0 en los dos, así que el saldo sin financiación
identificada es el coste entero. **No es** el saldo de ningún programa: el paquete central no tiene coste ni
financiación representados, y nada se ha calculado con E5.

| Paquete | 2027 | 2028 | 2029 | 2030 | 2031 |
|---|---|---|---|---|---|
| PSOE, `psoe-032` | 185 | 336 | 550 | 353 | 205 |
| PP, `pp-180` | 2140 | 2233 | 2325 | 2416 | 0 o 2505 |

El coste de `pp-180` es su proporción del PIB de 2023 aplicada a la senda común; «0 o …» son las lecturas
temporal y permanente.

| | PSOE | PP |
|---|---|---|
| Medidas no representadas y sin ninguna cifra | 300 | 168 |
| De ellas, de gasto (`g` o `ig`) | 62 | 33 |

Importes declarados por el propio partido (E4) y excluidos. No se suman: mezclan niveles, totales y
transferencias entre administraciones.

| Ficha | Importe | Unidad |
|---|---|---|
| `psoe-023` | 19000 | millones_eur |
| `psoe-008a` | 1.25 | pct_pib |
| `psoe-008a` | 1.5 | pct_pib |
| `psoe-229` | 21000 | millones_eur |
| `psoe-056` | 4700 | millones_eur |
| `psoe-136` | 7 | pct_pib |
| `psoe-388` | 500 | millones_eur |

## 4. Anexo de promesas fuera de la ventana de B1

Ninguna promesa representada queda fuera: `psoe-032` promete 1.629 millones en cuatro años. El calendario del
plan ministerial, que es el que se ejecuta, pone 205 de ellos en 2031, y B1 no los ejecuta; la batería repite
con los 1.629 repartidos en 2027-2030.

`pp-180` no tiene fecha final: en B1 se ejecuta hasta 2030 (lectura temporal) o sigue (permanente).

## 5. Matriz de canales

Detalle por medida en `matriz_canales.csv`. Toda ficha no representada, y la parte excluida de las parciales,
tiene canal `canal_plausible` o `desconocido` hacia algún indicador. Ninguna se marca `sin_canal_identificado`:
en caso de duda el protocolo manda `desconocido`. **Consecuencia:** ningún indicador puede pasar de
«No concluyente por cobertura».
