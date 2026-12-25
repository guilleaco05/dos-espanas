# Resultados de la comparación, v1

**Estado: `experimental_no_validado`.** Ejecutada el 25-12-2026 con el protocolo 1.3 sobre el código congelado `db506e7` (etiqueta `bateria-congelada`): 331 992 diferencias, ninguna ejecución inviable y control B0 correcto en los 212 entornos.

**Advertencia:** la segunda revisión de las fichas de los dos programas **no fue independiente** ([fichas_2026-12-24.md](revisiones/fichas_2026-12-24.md)). El protocolo 1.3 lo admite solo si se declara junto a cada resultado; las tablas `conclusiones*.csv` y `manifiesto.json` no lo llevan escrito.

## Qué dicen

**Nada sobre los programas.** De las 174 conclusiones (indicador, año y modalidad), 168 son **«No concluyente por cobertura»** y 6 **«No evaluable»** (horas por ocupado, que ninguna medida representada mueve). Lo mismo ocurre en las dos lecturas alternativas. No hay ganador, puntuación ni índice.

Solo se ha podido representar una medida de cada programa:

| | Medida representada | Coste, M€ al año | Cobertura |
|---|---|---|---|
| PP (economía A) | IVA de alimentos básicos al 0 % (`pp-180`) | 2 140 a 2 416 en 2027–2030; permanente o no, según la lectura | 1 de 169 fichas |
| PSOE (economía B) | Plan de firmes de carreteras (`psoe-032`) | 185 a 550 en 2027–2031 | 1 de 307 fichas |

Las dos cifras son de sensibilidad (E3); el paquete central no representa ninguna medida de ningún partido. Además, las dos medidas son de distinto tipo (rebaja de impuestos frente a inversión) y de tamaño muy distinto, así que las diferencias de abajo reflejan sobre todo eso.

Las 169 fichas del PP no incluyen ocho puntos que su programa anuncia y no publica (83, 109, 132, 164, 167, 173, 200 y 210). No se ha deducido su contenido, así que no cuentan en la cobertura ni en las exclusiones.

## Diferencia de los subpaquetes representados

**A − B** (PP menos PSOE), modalidad A: mínimo y máximo de todas las ejecuciones, sin valor central. Mezcla las tres formas de financiar. «Positivo» no significa «mejor». Que un rango no cruce el cero no cambia la etiqueta.

| Indicador | 2030 | 2035 | 2046 |
|---|---|---|---|
| PIB real (M€ de 2025) | −1 962 a +947 | −2 109 a +1 802 | −2 037 a +2 114 |
| Consumo de los hogares (M€ de 2025) | −652 a +1 365 | −962 a +1 719 | −1 190 a +1 871 |
| Inversión pública (M€ de 2025) | −605 a −371 | −32 a +8 | −32 a +19 |
| Ocupados (miles) | −6,6 a +10,6 | −9,2 a +9,7 | −14,0 a +3,1 |
| Paro (puntos) | −0,041 a +0,026 | −0,037 a +0,025 | −0,012 a +0,017 |
| Salario real (€ de 2025) | +6,3 a +34,6 | −3,5 a +40,1 | −5,9 a +67,5 |
| Inflación (puntos) | −0,047 a +0,009 | −0,043 a +0,037 | −0,032 a +0,036 |
| Saldo público, % PIB (puntos) | −0,088 a −0,005 | −0,136 a +0,025 | −0,359 a +0,010 |
| Deuda, % PIB (puntos) | +0,155 a +0,433 | −0,124 a +0,783 | −0,094 a +2,939 |

Déficit y deuda son lectura contable de estas dos medidas: faltan reacción fiscal y gasto por envejecimiento en sanidad y cuidados. La modalidad B1 (por mandatos) da rangos casi iguales.

## Lecturas alternativas

Se informan aparte y no se mezclan con la principal. Las etiquetas no cambian.

- `base_sin_deflactar`: la base no actualiza la tarifa del IRPF y deflactarlo pasa a ser una medida del PP. Los rangos se ensanchan mucho (deuda/PIB en 2046: de −0,5 a +9,8 puntos), porque esa tercera medida llega a 10 500 M€ al año, mucho más que las otras dos.
- `psoe-032_como_central`: la medida del PSOE pasa al paquete central.

## Exclusiones y desigualdades

- Cobertura y balance anual: [informe_cobertura.md](../politicas/paquetes_v1/informe_cobertura.md). Cada medida excluida, con su canal: [matriz_canales.csv](../politicas/paquetes_v1/matriz_canales.csv).
- Desigualdades conocidas del motor (protocolo, apartado 8): Se publican junto a cualquier resultado: `ig` tiene efecto de oferta y `g` no; IRPF afecta a la oferta de trabajo, y Sociedades e IVA absorbido por márgenes a la inversión; varias áreas del catálogo no tienen palanca por economía; las palancas de cotizaciones no tienen canal de coste laboral ni cambian pensiones futuras; `ig` se ejecuta suponiendo que todo suma capital (`theta_ig` = 1) salvo en su alternativa; la base supone que el IRPF se deflacta solo en las dos economías, así que en la lectura principal proponer deflactarlo no las puede diferenciar y no proponerlo no penaliza (4.2.10); solo el partido que gobierna puede tener planes ministeriales sobre sus propias propuestas, lo que da a un lado más cifras E3 posibles; E5 amplía la cobertura de los impuestos y no la del gasto, con distinto peso en cada paquete; y no se ven efectos de calidad ni distributivos. Hasta completar la cobertura no se sabe a qué paquete favorece cada omisión.
- Simplificación del código: la regla de cobertura se aplica con un único sí/no para todos los indicadores, no familia por familia. Hoy no cambia nada, porque los dos partidos tienen exclusiones con efecto plausible o desconocido en las cinco familias.
- Los rangos tampoco varían los retardos de la inversión pública (40, 40 y 20 % en tres años; el IVA entra de golpe) ni los parámetros de precios `phi` y `omega`.
- Los retardos desajustan la compensación: el saldo efectivo se aparta del decidido hasta 504 M€ en un año en la lectura principal y hasta 767 M€ en `base_sin_deflactar` (`desfases.csv`).

## Cómo se revisó

- Batería y plantillas: Codex ([auditoria.md](revisiones/codex_2026-12-25/auditoria.md)).
- Motor: un agente Claude, **no independiente** ([auditoria_motor.md](revisiones/codex_2026-12-25/auditoria_motor.md)). Ningún P0 ni P1.
- Antes de ejecutar, el auditor probó medidas inventadas parecidas en forma a estas; nunca los paquetes ni sus importes.

## Ficheros

En `resultados/comparacion_v1/`: `conclusiones*.csv` (etiquetas y rangos), `diferencias.csv` (cada ejecución), `desfases.csv`, `inviables.json` (vacío) y `manifiesto.json`. En GitHub, los dos CSV grandes van comprimidos (`.csv.gz`; se abren con `gunzip -k`).
