# Gasto por partidas: datos COFOG

Bloque 12, 24-12-2026. Desarrolla `DISENO_FASE_3.md` §2.

## Origen

Eurostat, `gov_10a_exp` (gasto de las administraciones por función), España, sector S.13, millones de euros, desde 2015. Operaciones: total (`TE`), remuneración (`D1`), consumos intermedios (`P2`), compras en especie (`D632`) y formación bruta de capital (`P5`). Los originales, con su URL y huella, están en `data/raw/cofog_v1/`. `core_v2` no se toca.

El diseño citaba `D1PAY` y `D632PAY`; en este conjunto de Eurostat los códigos son `D1` y `D632`.

## Derivado

`data/processed/cofog_v1/composicion.json`, con `scripts/cofog_normaliza.py`. Para cada partida: `s_g` y `s_ig` (cociente de las medias 2022–2024), gasto en bienes, servicios e inversión y gasto total en % del PIB de 2024, y las cifras por año. Un dato que falte detiene la construcción: nunca se toma como 0.

| Partida | `s_g` | `s_ig` | Bienes, servicios e inversión, % PIB 2024 | Gasto total, % PIB 2024 |
|---|---|---|---|---|
| Defensa | 0,756 | 0,244 | 0,80 | 0,85 |
| Sanidad | 0,970 | 0,030 | 6,01 | 6,14 |
| Educación | 0,959 | 0,041 | 3,80 | 4,03 |
| I+D | 0,458 | 0,542 | 1,30 | 1,39 |
| Otras | 0,845 | 0,155 | 9,85 | 32,94 |

## Contraste con `core_v2`

- El total por funciones de 2022–2024 coincide exactamente.
- `P5` difiere de la inversión pública de `core_v2` en menos del 2,2 %.
- `D1 + P2 + D632` queda entre un 1,1 % y un 1,5 % por debajo del consumo público, que además incluye el consumo de capital fijo y resta las ventas.

## Limitaciones

- Reparto aproximado: no resta las ventas de las administraciones ni asigna el consumo de capital fijo.
- No hay dato de 2025 por funciones.
- `I+D` es la suma de las funciones de I+D de COFOG, no la estadística de I+D del INE.
- Defensa no es la definición de la OTAN.
