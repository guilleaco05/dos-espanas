# Protocolo de comparación política

**Versión:** protocolo-1.0 · **Fecha:** 29-11-2026 · **Motor de referencia:** 0.8.3 (`comparacion/referencia_v1.json`)

Fija las reglas **antes** de extraer medidas y de ver resultados. No contiene medidas, no configura países y no usa resultados electorales. No autoriza la extracción de programas ni la comparación.

Las reglas se aplican igual a los dos partidos. Un cambio posterior exige nueva versión, fecha, motivo e indicación de qué resultados se habían visto; se publican los resultados con la regla anterior y con la nueva.

Complementa [PROTOCOLO_INVESTIGACION_IA.md](../PROTOCOLO_INVESTIGACION_IA.md) y el [catálogo](CATALOGO_POLITICAS.md). Las convenciones marcadas **[S]** son supuestos del experimento, no evidencia.

## 1. Fuentes y corte documental

**Corte:** documentos publicados y normas en vigor a **28-11-2026**. Lo posterior se registra, pero no entra sin una nueva versión.

Cada tipo de fuente sirve para una cosa. No son intercambiables.

| Prioridad | Fuente | Sirve para | No sirve para |
|---|---|---|---|
| 1 | Legislación vigente (BOE) | Definir la base común y la continuidad legal | Atribuir impactos |
| 2 | Presupuestos aprobados y prórrogas | Base común, importes y vigencia | Suponer que lo presupuestado se ejecutó |
| 3 | Programas del 29-N 2026 | Contenido de cada paquete | Probar costes, ejecución o efectos |
| 4 | Medidas ejecutadas | Comprobar estado, vigencia y gasto efectivo | Rellenar silencios de un programa |

- **El historial de gobierno no añade medidas a ningún paquete.** Los partidos no tienen periodos de gobierno equivalentes.
- Un programa que no menciona una materia queda como `not_specified`. En el modelo mantiene la base común, y esto **no** significa que el partido la apoye.
- Ambos programas se archivan con fecha de descarga y huella, y se extraen completos con las mismas áreas y criterios. Si uno no se puede obtener, no se sustituye por prensa o resúmenes: la extracción comparada no empieza.

### Base común legislada

- La norma en vigor al corte se aplica a **las dos economías**, la haya aprobado quien la haya aprobado. Una propuesta de mantenerla vale 0 frente a esta base. Derogarla o modificarla se mide como incremento.
- El motor replica la situación de 2025 más las medidas de cotización ya modeladas. Antes de la extracción se inventarían las demás normas vigentes con efecto posterior a 2025. Las representables se añaden **idénticas a A y B** como capa común; las demás se listan como exclusiones de la base.
- La **base común** es esa capa sobre cada una de las tres variantes `v2`. `referencia_v1` no se modifica. Se informan A − base, B − base y A − B.
- El año puente 2026 no admite cambios: la capa común y los paquetes empiezan en 2027. El efecto de 2026 que quede fuera se declara.
- Los límites de cada instrumento se aplican a la suma de capa común y paquete.
- Parte de la actuación de quien gobernaba está ya en la base. Se declara así y no se cuenta como diferencia entre paquetes.

## 2. Clasificación de las medidas

| Clase | Criterio | Esquema actual | Tratamiento |
|---|---|---|---|
| **C1. Aprobada** | Norma o presupuesto en vigor al corte | `legislacion` o `presupuesto` | Base común |
| **C2. Promesa cuantificable** | Instrumento y magnitud definidos, con coste utilizable (§4) | `programa`, `specific_commitment`, con `cuantificacion` | Entra en el paquete si es representable |
| **C3. Promesa sin cuantificar** | Orientación o instrumento sin magnitud o sin coste utilizable | `programa`, `specific_commitment` o `directional_commitment` | Se registra; sin valor numérico |
| **C4. Declaración general** | Objetivo sin instrumento | `programa`, `aspiration` | Se registra; no entra |

Un anuncio, proyecto de ley o medida sin aprobar no es C1. Un objetivo de resultado («reducir el paro al X %») es C4: nunca se impone como resultado del modelo.

**Representabilidad**, que se evalúa aparte de la clase:

| Estado | Significado |
|---|---|
| `representada` | Cabe en `iva`, `irpf`, `is`, `g` o `ig` |
| `parcial` | Solo se representa un componente separable y documentado; el resto se lista como excluido |
| `excluida_motor` | No hay palanca que pueda diferir por país |
| `excluida_sin_cifra` | Hay palanca, pero no una magnitud utilizable |
| `excluida_rango` | La suma del paquete supera el rango del instrumento |

Toda exclusión se anota como **«efecto no evaluado»**, nunca como cero. El 0 de una trayectoria es una necesidad técnica, no un resultado.

## 3. Ficha obligatoria

Una ficha por medida. Las propuestas compuestas se dividen y conservan un identificador de grupo. Se registran **todas**, también las excluidas. Un dato ausente es `null` con el motivo.

| Campo | Contenido | Clave en `perfil_v1` |
|---|---|---|
| Fuente y página | Documento, URL, página o precepto, fecha | `documento_id`, `url`, `pagina_o_precepto`, `fecha_documento` |
| Contenido exacto | Cita literal breve | `texto` |
| Clase y representabilidad | §2 | `tipo_evidencia`, `concrecion`; representabilidad: **falta** |
| Instrumento afectado | Instrumento del motor o «ninguno» | `instrumento`, `cuantificacion.instrumento_motor` |
| Unidad y magnitud | La original y, aparte, la convertida | `intensidad`, `cuantificacion.trayectoria_pp`, `metodo` |
| Coste o impacto fiscal | Cifra, signo, año, base de comparación, nivel de evidencia | `cuantificacion.fuente_coste`; nivel: **falta** |
| Financiación | Texto, importe y estado (§5) | `coste_financiacion`; estado: **falta** |
| Duración | Tipo, inicio y fin (§6) | `calendario`; tipo y continuidad: **faltan** |
| Mecanismo económico | El del catálogo; si no existe, «no modelado» | **falta** |
| Calidad de la evidencia | De la propuesta, del coste y del mecanismo, por separado | **falta** |
| Limitaciones del motor | `no_modelado` del catálogo más las propias | **falta** |

`perfil_v1` rechaza claves nuevas. **Antes de extraer** hay que ampliarlo a `perfil_v2` con los campos marcados «falta», con pruebas. No se ha cambiado en esta fase. El validador comprueba formato, no veracidad: una segunda revisión coteja cada cita, página y cifra.

## 4. Conversión a variables económicas

### 4.1 Coste utilizable

| Nivel | Origen del coste de la medida | Uso |
|---|---|---|
| **E1** | AIReF u otro organismo independiente competente, sobre esa medida y diseño | Principal |
| **E2** | Memoria de impacto o presupuesto oficial de esa medida | Principal |
| **E3** | Organismo oficial sobre una medida comparable | Solo sensibilidad, justificando la equivalencia |
| **E4** | Cifra declarada por el propio partido, con año e importe | Principal solo si no hay E1–E2, etiquetada «declarada por el partido» |
| **E0** | Ninguno | `null`; no se cuantifica |

- Cuando una medida tiene cifra E4 y además E1 o E2, se ejecutan las dos.
- Si varias estimaciones del mismo nivel difieren, se ejecutan la más baja y la más alta. No se promedian. Un rango publicado se trata igual.
- Una cifra del programa en euros o en % del PIB es una magnitud declarada (E4). Un cambio de tipo, tramo o deducción **sin estimación no se convierte**: no se usan reglas del tipo «un punto de tipo equivale a X».
- No se usan fuentes de prensa, de partidos distintos del proponente ni de entidades vinculadas a partidos.

### 4.2 Reglas de conversión

1. **Efecto estático e incremental.** La entrada es el cambio ex ante frente a la base común, sin respuestas de comportamiento ni efectos macroeconómicos: el motor ya calcula los suyos. Una estimación que solo dé el total con esas respuestas no sirve como entrada.
2. **Denominador.** Se usa el % del PIB de la fuente. Si solo hay euros, se dividen por el PIB nominal que la fuente use para ese año. Si no lo da, por una única senda oficial, fijada antes de extraer y común a todas las medidas. Fuera de su cobertura, o sin año de precios, queda pendiente.
3. **Unidades del motor.** `iva`, `irpf`, `is`: pp del PIB sin cuña de IVA, positivo = recaudar más. `g`, `ig`: pp del PIB potencial, positivo = gastar más. Usar un % del PIB como % del potencial es una aproximación que se anota.
4. **Naturaleza económica, no nombre.** El gasto va a `ig` solo si es formación bruta de capital según SEC 2010, y a `g` solo si es consumo público. «Invertir en educación» no basta. Esto importa: `ig` eleva el potencial y `g` no.
5. Transferencias, subvenciones, préstamos y participaciones de capital **no se meten en `g` ni en `ig`**. Una deducción o beneficio fiscal solo va al impuesto correspondiente si hay estimación de su recaudación. Un gasto mixto sin desglose documentado queda excluido.
6. **Sin doble retardo.** La trayectoria es el nivel **decidido**; el motor aplica sus retardos.
7. **Persistencia en pp [S].** Un cambio permanente se mantiene constante en pp salvo que la fuente dé otra senda. Se advierte cuando la medida fije euros sin actualización.
8. **Agregación.** Se suman con su signo las medidas de un instrumento y se conservan los componentes. Si se solapan y no hay estimación conjunta, se declara la interacción como no evaluada. No se cuenta dos veces la misma cifra.
9. **Sin recortes al rango.** Si la suma supera el rango, no se trunca ni se eligen medidas para que quepa. El instrumento completo pasa a `excluida_rango` en ese paquete y la comparación queda marcada como no concluyente.
10. **Palancas compartidas.** Cotizaciones, pensiones, transferencias extraordinarias y series laborales no pueden diferir por país. Las propuestas sobre ellas son `excluida_motor`, y no se aproximan con otro instrumento ni con exógenos o parámetros.

### 4.3 Calendario

- Se usa el calendario de la fuente.
- Sin fecha de inicio: nivel completo desde 2027, con sensibilidad desde 2028 **[S]**.
- Objetivo con año final sin senda: rampa lineal desde 2027 **[S]**, con sensibilidad de aplicación completa en el año final.
- Importe total de legislatura sin reparto: partes iguales en 2027–2030 **[S]**, con sensibilidad concentrada en 2029–2030 (mitad cada año). No se prolonga después de 2030.

## 5. Financiación

| Estado | Criterio | Tratamiento |
|---|---|---|
| `identificada_representada` | Fuente de fondos concreta, cuantificada y representable | Se incorpora como medida con su propia ficha y las reglas de §4 |
| `identificada_no_representable` | Concreta y cuantificada, sin palanca | Se registra el importe; no entra |
| `declarada_sin_cuantificar` | Se nombra sin cifra utilizable | `null`; no entra |
| `no_especificada` | No se indica | `null` |

- No se supone autofinanciación por crecimiento. Ingresos por lucha contra el fraude, «eficiencias» o recortes sin partidas solo entran con estimación E1 o E2; con E4 se muestran únicamente en sensibilidad.
- Los ahorros siguen las mismas exigencias que los costes.
- Los fondos europeos o externos se registran aparte y no se suman sin norma que los asigne y mecanismo en el motor.

Para cada paquete se publica un balance anual: coste representado, financiación representada, **saldo representado sin financiación identificada**, importes excluidos y número de medidas con coste `null`. Ese saldo solo describe la parte cuantificada.

Se ejecutan tres escenarios, aplicando el mismo a A y a B. Ninguno es el central:

| Escenario | Saldo representado sin financiación |
|---|---|
| **F0. Tal como consta** | Va a déficit y deuda; el motor no tiene reacción fiscal |
| **F1. Compensación por gasto [S]** | Se compensa ex ante con `g` |
| **F2. Compensación por ingresos [S]** | Se compensa ex ante con `irpf` |

La compensación es anual y funciona en los dos sentidos: un superávit representado reduce IRPF o aumenta `g`. Se calcula sobre los niveles decididos: los retardos del motor pueden dejar desfases anuales, que se informan. No garantiza equilibrio ex post. Si no cabe en el rango, ese escenario se declara inviable, sin recortarlo. F1 y F2 no son propuestas de ningún partido.

## 6. Duración y modalidades

| Tipo | Criterio |
|---|---|
| `permanente` | Cambio estructural sin fecha final |
| `temporal` | Fecha final, número de años o dotación cerrada |
| `ligada_a_mandato` | El texto la limita a la legislatura |
| `no_determinada` | No se puede saber; se ejecutan las lecturas temporal (hasta 2030) y permanente |

### Modalidad A: experimento de régimen (2027–2046)

Supone **[S]** que cada paquete se aprueba y ejecuta según su calendario y que el régimen se mantiene.

- Lo permanente se mantiene hasta 2046.
- Lo temporal vence cuando dice la fuente y **no se renueva**. Las dotaciones cerradas se agotan.
- Lo `ligada_a_mandato` termina en 2030. No se extiende por tratarse de la modalidad A.

Responde a «qué ocurre si estas reglas se mantienen», no a lo que ocurrirá.

### Modalidad B: experimento por mandatos

Solo hay un periodo de decisión documentado: **2027–2030** **[S]** (ejercicios presupuestarios completos de una legislatura ordinaria). No se inventan elecciones, gobiernos, reelecciones, disoluciones ni paquetes posteriores.

- Desde 2031 no se adoptan decisiones nuevas.
- Continúa lo que se implantaría mediante una norma sin fecha final. Vence lo temporal y lo ligado a mandato.
- El gasto que dependa de cada presupuesto anual y no tenga continuidad legal clara se ejecuta de dos formas: se mantiene o termina en 2030.
- Una rampa se detiene en el nivel alcanzado en 2030. Los tramos prometidos para después no se ejecutan.
- Como al corte ninguna promesa está ejecutada, cada una lleva estado propio:
  - **B1, cumplimiento programado [S]:** se ejecuta dentro del mandato según su calendario.
  - **B0, sin ejecución:** solo base común. Es el contrafactual, igual para ambos.
- No se asignan probabilidades de cumplimiento ni se usa el historial para aplicar descuentos distintos.
- Las promesas fuera de la ventana de B1 se listan en un anexo separado de **promesas no ejecutadas**, con importe si consta.

La continuidad legal en B es una hipótesis sobre la forma que tendría la norma; cada ficha la justifica. Si no puede justificarse, se ejecutan las dos lecturas.

## 7. Ejecución

- A y B comparten estado inicial, parámetros, exógenos y shocks en un mismo `Environment`. `differences` rechaza entornos distintos.
- **El motor solo recibe instrumentos.** Las etiquetas son `A` y `B`; la correspondencia con los partidos queda en un registro externo. Intercambiar paquetes entre etiquetas debe intercambiar exactamente los resultados.
- Esto no es una revisión ciega: la simetría de la extracción depende de la ficha y de la segunda revisión.
- Los paquetes, sus alternativas y la batería se **congelan con huella antes de la primera ejecución**. Una corrección posterior se documenta según la regla inicial.

**Orden:** (1) ampliar el esquema y las pruebas; (2) fijar senda nominal y base común; (3) archivar ambos programas; (4) extraer todas las medidas de ambos; (5) buscar costes con el mismo procedimiento y registrar cada búsqueda sin resultado; (6) segunda revisión; (7) informe de cobertura; (8) congelar; (9) ejecutar. Cada paso requiere que su fase esté autorizada.

### Informe de cobertura, previo a los resultados

Por partido y área: número de medidas por clase y representabilidad; importes documentados representados y excluidos, con costes e ingresos separados y sin compensarlos; y medidas sin coste. Los recuentos no miden importancia, y no se calcula un porcentaje de cobertura monetaria como si los importes desconocidos fueran cero.

Además, una matriz **medida excluida × indicador** marca `canal_plausible`, `sin_canal_identificado` o `desconocido`, con justificación y sin asignar magnitud. En caso de duda se marca `desconocido`.

### Batería de robustez mínima

| Dimensión | Ejecuciones |
|---|---|
| Pensiones | Las tres variantes `v2`, todas; demanda coherente como sensibilidad |
| Financiación | F0, F1, F2 |
| Modalidad | A; B1 y B0 |
| Paquetes | Costes alternativos, duración y calendario (§4–§6) |
| Parámetros | `v1` (referencia de desarrollo) y `v3` (experimental) |
| Mecanismos asimétricos | `alpha_g`, `iota_cit`, `eps_l` y `chi`, de uno en uno: extremos de su rango declarado, y 0 en los tres primeros |
| Otros | Variantes estructurales de `motor/sensitivity.py` que apliquen; entornos con tipos externos y demanda exterior alternativos |

Las tres primeras dimensiones y los parámetros `v1`/`v3` se cruzan por completo. Las alternativas de paquetes, mecanismos y otros se ejecutan de una en una sobre ese cruce, además de un caso conjunto con todos los extremos bajos de coste y otro con todos los altos, cada uno aplicado a ambos. Esto no explora todas las interacciones, y se declara. Cada A − B usa el mismo entorno para los dos. No es un intervalo de probabilidad ni un Monte Carlo.

## 8. Reglas de conclusión

**No hay ganador global, puntuación ni índice.** Los indicadores y años se presentan desglosados; B0 es el control y no cuenta para los signos.

Para cada indicador, horizonte (2030, 2035, 2046) y modalidad se asigna la **primera** etiqueta que corresponda:

| Etiqueta | Condición | Qué puede decirse |
|---|---|---|
| **No evaluable** | El indicador depende de un bloque ausente (vivienda, distribución, calidad de servicios, emisiones…) o ningún paquete tiene un canal representado hacia él | Nada comparativo |
| **No concluyente por cobertura** | Una exclusión de cualquiera de los dos tiene canal `canal_plausible` o `desconocido`, o hay un instrumento `excluida_rango` | Solo la diferencia de los **subpaquetes representados** |
| **No concluyente por sensibilidad** | El signo cambia, la diferencia es cero en parte de las ejecuciones o falta una ejecución requerida | El rango completo y qué supuesto lo cambia |
| **Condicional** | El signo se mantiene en toda la batería | «En este modelo experimental y con estos supuestos, A − B es positivo/negativo en …» |

- No se descarta una exclusión alegando que es pequeña sin una estimación documentada.
- Si la diferencia depende de un mecanismo hipotético, aunque mantenga el signo, se nombra junto al resultado. Que sobreviva a la batería no lo valida.
- Déficit, deuda y sostenibilidad nunca pasan de lectura contable de los subpaquetes: faltan reacción fiscal y gasto por envejecimiento en sanidad y cuidados.
- «Positivo» no significa «mejor». «Condicional» no demuestra causalidad.
- Se presenta siempre el mínimo y el máximo de las ejecuciones, sin elegir una central, junto con la cobertura, las exclusiones y el estado `experimental_no_validado`.

### Desigualdades conocidas del motor

Se publican junto a cualquier resultado: `ig` tiene efecto de oferta y `g` no; IRPF afecta a la oferta de trabajo, y Sociedades e IVA absorbido por márgenes a la inversión; las cotizaciones y siete áreas del catálogo no tienen palanca por país; y no se ven efectos de calidad ni distributivos. Hasta completar la cobertura no se sabe a qué paquete favorece cada omisión.

## 9. Lista de control antes de ejecutar

- [ ] Autorización expresa de la comparación y de su etiquetado.
- [ ] `perfil_v2` probado; senda nominal y base común fijadas.
- [ ] Ambos programas archivados con huella; las 12 áreas revisadas y el resto del texto inventariado.
- [ ] Todas las medidas con ficha; ninguna cifra sin fuente; segunda revisión hecha.
- [ ] Balances de financiación, anexo de no ejecutadas, informe de cobertura y matriz de canales.
- [ ] Paquetes y batería congelados con huella.
- [ ] Pruebas de integridad, simetría e intercambio de etiquetas superadas.
