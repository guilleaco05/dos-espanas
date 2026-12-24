# Protocolo de comparación política

**Versión:** protocolo-1.3 · **Fecha:** 24-12-2026 · **Motor de referencia:** 0.10.0 (`comparacion/referencia_v3.json`)

Fija las reglas para comparar paquetes de programa. La 1.1 se registró antes de leer los programas; **la 1.2 y la 1.3 cambian reglas después de haberlos leído, y la 1.3 además después de saber qué cifras de coste existen**. No contiene medidas, no configura países, no usa resultados electorales y no autoriza ejecutar la comparación.

La huella y el estado de cada versión se anotan en [`politicas/protocolo_registro.json`](../politicas/protocolo_registro.json). La [1.2](historico/PROTOCOLO_COMPARACION_POLITICA_1.2.md), la [1.1](historico/PROTOCOLO_COMPARACION_POLITICA_1.1.md) y la [1.0](historico/PROTOCOLO_COMPARACION_POLITICA_1.0.md) se conservan en `historico/`.

### Cambios respecto de la 1.2

Motivo: el motor pasa a 0.10.0 (gasto por partidas, `theta_ig`, zonas de validez y cotizaciones por economía) y la búsqueda de costes está hecha.

**Visto al redactarlos:** todas las fichas; el resultado de la búsqueda de costes, incluido **a qué partido corresponde cada cifra** (ninguna E1, E2 ni E5; una E3 de cada uno: firmes del PSOE e IVA de alimentos del PP); y que los paquetes centrales quedan vacíos. **No visto:** ninguna simulación de los paquetes reales ni ningún resultado electoral. Sí se han simulado paquetes inventados con los mismos instrumentos y signos (rebaja de IVA e inversión pública), al escribir las pruebas y en la revisión independiente de este texto: las pruebas solo miran ceros, simetría y límites, pero quien revisó pudo ver la salida numérica, que no se abrió al corregir. No son reglas ciegas.

| Apartado | 1.2 | 1.3 | Efecto conocido |
|---|---|---|---|
| Cabecera, 1 | Motor 0.8.3, `referencia_v1` | Motor 0.10.0, `referencia_v3`; base común: las tres variantes, sin capa legislada cuantificada | Las referencias neutrales son idénticas byte a byte |
| 1, 2 | Cinco instrumentos | Siete: se añaden `cot_trab` y `cot_emp`, con las reglas de [DISENO_COTIZACIONES.md](DISENO_COTIZACIONES.md) §6 | Las fichas de cotizaciones pasan de `excluida_motor` a `excluida_sin_cifra`, salvo `psoe-116` y `pp-114c`, que no cambian ni tipo ni base |
| 2 | — | Las partidas de gasto no convierten: un importe sin naturaleza económica documentada no se reparte con los pesos de COFOG | Ninguno en los paquetes |
| 4.1 | E2: «memoria de impacto o presupuesto oficial» | Un plan o presentación ministerial sin presupuesto aprobado **no es E2**; como mucho E3. La batería ejecuta además la lectura contraria | **Aclaración hecha sabiendo que afecta a una medida del PSOE** (`psoe-032`) |
| 4.2.3 | `iva`, `irpf`, `is` sobre PIB sin cuña | Igual para `cot_trab` y `cot_emp`; positivo = recaudar más | Ninguno en los paquetes |
| 4.2.13 | «Supera el rango» | Rango es la **zona validada**; los paquetes nunca extrapolan | Ninguno |
| 7, batería | Sin `theta_ig` ni `rho_emp` | `theta_ig` = 0 como alternativa; `rho_emp` 1 y 0 solo si un paquete mueve `cot_emp`; alternativas enumeradas en `politicas/bateria_v1.json` | — |
| 7, batería | F0, F1, F2 | Un escenario de financiación que anule por construcción el instrumento del paquete (F2 con solo `irpf` o `cot_trab`; F1 con solo `g`) no cuenta como cambio de signo ni como cero | Ninguno en los paquetes actuales |
| 4.1 | E3: «medida comparable», sin definir | Misma acción y objeto, intensidad fijada por el programa, sin escalado propio, incremental | **Escrito conociendo las cifras**; no cambia las dos que entran |
| 4.2.10, 7 | La base supone el IRPF deflactado | Además, lectura alternativa `base_sin_deflactar`, informada aparte | **Escrita sabiendo que afecta a una medida del PP** |
| 4.2 | Conversión de importes fijos por implementar | Implementada en `comparacion/paquetes.py` | — |
| 7, batería | Sin `iota_cf` ni variantes estructurales enumeradas; un solo calendario | Se enumeran; dos calendarios más para `psoe-032` | — |
| 8 | «Exploratorio» antes de mirar si faltan ejecuciones; sin umbral de cero | Lo que falta se mira antes; cero es ≤ 0,000001 | — |
| 8, desigualdades | — | Se añaden la deflactación y la asimetría de fuentes | **La primera, escrita sabiendo que afecta a `pp-178`** |
| 9 | «Segunda revisión hecha» | Se admite la segunda revisión **no independiente**, declarada junto a cada resultado | Debilita la garantía sobre las fichas |

### Cambios respecto de la 1.1

Motivo: decisiones del responsable del 05-12-2026 (el proyecto pasa a ser un laboratorio económico, se admite el cálculo propio de costes y se prepara la diferenciación por economía de cotizaciones y pensiones) y la revisión EGM de esa fecha.

| Elemento | Estado al redactar la 1.2 |
|---|---|
| Programas del PSOE y del PP | Leídos completos (extracción v1, 29-11-2026) |
| Informe de cobertura documental | Visto, con recuentos por partido, área y palanca: 302 fichas del PSOE y 168 del PP; ninguna representada; ningún coste E1 ni E2; 7 fichas con coste E4, todas del PSOE |
| Simulaciones con paquetes de partidos | No ejecutadas |
| Programas de Vox y Frente Amplio | Descargados el 05-12-2026; no leídos |
| Resultados electorales del 29-11-2026 | El responsable declara que ninguna decisión del proyecto se ha tomado en función de ellos y el agente declara no haberlos consultado |

#### Incidencia previa del cálculo propio (E5)

Recuentos de fichas de la extracción v1, hechos antes de definir el método. No miden importancia ni importes.

| Situación de la ficha | PSOE | PP |
|---|---|---|
| Palanca `iva`, `irpf` o `is` sin cifra utilizable: **máximo** que E5 podría cuantificar | 9 | 21 |
| De ellas, con alguna cuantía en el texto | 3 | 8 |
| Palanca `g` o `ig` sin cifra utilizable: E5 no la cubre | 65 | 32 |
| Palanca sin determinar | 66 | 40 |
| Sin palanca por economía | 156 | 73 |
| De ellas, cotizaciones | 3 | 6 |
| De ellas, reglas de pensiones | 8 | 4 |
| Declaraciones sin instrumento | 6 | 2 |
| Total | 302 | 168 |

**La asimetría es conocida:** E5 puede cuantificar como máximo 9 fichas del PSOE y 21 del PP, y ninguna de gasto. No se corrige con ponderaciones ni cupos. La recoge la etiqueta «No concluyente por cobertura» (apartado 8). No se sabe a qué paquete favorece en el resultado.

### Cambios respecto de la 1.0

Motivo: decisiones del responsable del proyecto en el encargo de la Fase 1.1. **Al redactarlos no se había leído ningún programa ni consultado ningún resultado electoral o de partidos.** Se conocían la referencia neutral y la diferencia entre su PIB nominal y la senda común.

| Apartado | Cambio |
|---|---|
| 1 | Documentos fijados a los programas del 29-11-2026; inventario legislativo limitado a lo relevante para el modelo |
| 3 | Reglas de extracción y áreas temáticas |
| 4.1 | Solo E1 y E2 estáticos son centrales. E3, E4 y costes de naturaleza no declarada pasan a sensibilidad (en la 1.0, E4 podía ser principal) |
| 4.2 | Senda común admitida hasta 2046; los euros fijos se conservan y se dividen por el PIB de cada economía; sensibilidad con las sendas neutrales; reglas contra la doble contabilización |
| 7 y 8 | Batería y etiquetas ajustadas a lo anterior |

Las reglas se aplican igual a los dos partidos. Un cambio posterior exige nueva versión, fecha, motivo e indicación de qué resultados se habían visto; se publican los resultados con la regla anterior y con la nueva.

Complementa [PROTOCOLO_INVESTIGACION_IA.md](../PROTOCOLO_INVESTIGACION_IA.md) y el [catálogo](CATALOGO_POLITICAS.md). Las convenciones marcadas **[S]** son supuestos del experimento, no evidencia.

## 0. Ámbito

### Tipos de escenario

| Tipo | Contenido | Reglas |
|---|---|---|
| **Neutral** | Base común legislada | Referencia; inmutable |
| **Paquete de programa** | Medidas de un programa oficial, congeladas con huella | Se aplica este protocolo completo. No se edita |
| **Escenario de usuario** | Cualquier otro, incluida cualquier secuencia de gobiernos por legislatura | No puede presentarse como resultado de un programa ni recibe etiquetas del apartado 8 |

La **procedencia** es un campo de cada escenario que registra los paquetes de los que deriva o que usa; no es un rótulo editable. Toda rama derivada de un paquete, y todo escenario que use un programa como plantilla de gobierno, es por construcción un escenario de usuario y conserva esa procedencia, igual que sus derivados.

### Plantillas de programa

Un escenario con un paquete en su procedencia se rotula **«escenario de usuario con plantilla de programa (cobertura X %: n de N fichas)»**, una vez por plantilla. `n` son las fichas representadas o parciales y `N`, todas las del paquete. Es un recuento, no una cobertura monetaria.

Hereda además esta divulgación, en pantalla y en cualquier exportación:

1. el informe de cobertura y la matriz de canales (apartado 7);
2. la lista de exclusiones, cada una como «efecto no evaluado»;
3. el mínimo y el máximo, sin valor central, de las tres variantes de pensiones cruzadas con F0, F1 y F2 y con los parámetros `v1` y `v3`, calculados sobre el propio escenario;
4. las desigualdades conocidas del motor (apartado 8);
5. el estado `experimental_no_validado`;
6. para un indicador hacia el que ninguna plantilla usada tenga un canal representado, el texto «efecto no evaluado» en lugar de la diferencia. Nunca se presenta como cero ni como equivalencia.

**Si una pantalla o una salida no puede mostrar todo lo anterior, la plantilla no se puede seleccionar en ella.**

Ningún programa ocupa A o B por defecto: la asignación se elige y se puede invertir, e invertirla intercambia exactamente los resultados. Las listas de programas van en orden alfabético. Aplicar una plantilla a una legislatura posterior a 2027–2030 es un supuesto del usuario sobre el que el programa no dice nada, y se declara. La modalidad B del apartado 6 no cambia: el protocolo no inventa elecciones ni gobiernos posteriores a 2030.

### Partidos

La versión actual compara solo los programas del PSOE y del PP. Los de Vox y Frente Amplio quedan archivados fuera de ámbito. Incorporarlos, o incorporar coaliciones, exige una versión nueva con: un criterio escrito de selección y emparejamiento de partidos; una regla de combinación de programas idéntica para ambos bloques; y la comprobación de que cada documento estaba publicado antes del corte del 28-11-2026. El PDF de Frente Amplio lleva fecha de servidor del 01-12-2026.

## 1. Fuentes y corte documental

**Corte:** documentos publicados y normas publicadas a **28-11-2026**. Lo posterior se registra, pero no entra sin una nueva versión.

**Programas:** únicamente los oficiales de las elecciones generales del 29-11-2026, obtenidos de [PSOE](https://www.psoe.es/media-content/2026/11/PROGRAMAPSOE29N26.pdf) y [PP](https://programaelectoralpp.com/programa-electoral.pdf). No valen programas de 2023, resúmenes ni copias de terceros. Si una descarga falla, no se sortea la restricción: se pide el fichero obtenido a mano. **No se consultan resultados electorales** ni influyen en ninguna regla, ficha o escenario.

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

**Alcance del inventario:** normas que afectan a un instrumento (`iva`, `irpf`, `is`, `g`, `ig`, `cot_trab`, `cot_emp`) o a un mecanismo modelado (pensiones, cotizaciones, gasto público y sus precios, transferencias a hogares, salarios y empleo). El resto se anota como fuera de alcance, con motivo. Que una norma sea relevante no significa que sea representable.

- Los RDL 42, 43, 44 y 45/2026 se registran siempre, con fecha de publicación, entrada en vigor, efectos y situación parlamentaria, sean o no relevantes.
- Un RDL publicado y sin convalidar al corte forma parte de la base, marcado como pendiente; si llega a cuantificarse, se ejecuta además una sensibilidad sin él. Una norma publicada con entrada en vigor posterior se registra con su fecha.

- La norma en vigor al corte se aplica a **las dos economías**, la haya aprobado quien la haya aprobado. Una propuesta de mantenerla vale 0 frente a esta base. Derogarla o modificarla se mide como incremento.
- El motor replica la situación de 2025 más las medidas de cotización ya modeladas. Antes de la extracción se inventarían las demás normas vigentes con efecto posterior a 2025. Las representables se añaden **idénticas a A y B** como capa común; las demás se listan como exclusiones de la base.
- La **base común** es esa capa sobre cada una de las tres variantes `v2`. Ninguna norma del inventario está cuantificada, así que hoy la base son las tres variantes de `referencia_v3` y todo el inventario se declara como exclusión de la base, igual para A y B. Se informan A − base, B − base y A − B.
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
| `representada` | Cabe en `iva`, `irpf`, `is`, `g`, `ig`, `cot_trab` o `cot_emp` |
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
| Coste o impacto fiscal | Cifra, signo, año, base de comparación, nivel de evidencia. En E5, además, huella del método, parámetro asignado y resultado de las dos pasadas | `cuantificacion.fuente_coste`; nivel: **falta**; E5: **falta** |
| Financiación | Texto, importe y estado (§5) | `coste_financiacion`; estado: **falta** |
| Duración | Tipo, inicio y fin (§6) | `calendario`; tipo y continuidad: **faltan** |
| Mecanismo económico | El del catálogo; si no existe, «no modelado» | **falta** |
| Calidad de la evidencia | De la propuesta, del coste y del mecanismo, por separado | **falta** |
| Limitaciones del motor | `no_modelado` del catálogo más las propias | **falta** |

`perfil_v1` rechaza claves nuevas. **Antes de extraer** hay que ampliarlo a `perfil_v2` con los campos marcados «falta», con pruebas. No se ha cambiado en esta fase. El validador comprueba formato, no veracidad: una segunda revisión coteja cada cita, página y cifra.

### Reglas de extracción

- Los dos programas se leen completos, con los mismos criterios. Las áreas son las 17 de las fichas `perfil_v2` ([catálogo](CATALOGO_POLITICAS.md)). Desglosan los doce temas de la 1.1 y no añaden temas:
  - Si la unidad es tributaria, manda el impuesto, porque cada uno entra en el modelo por una vía distinta: `iva`, `irpf`, `sociedades`, `cotizaciones` y `otros_impuestos`. Sustituyen al tema de fiscalidad.
  - `sanidad` y `educacion` separan un tema en dos funciones distintas del gasto público (COFOG 07 y 09).
  - El resto se corresponde uno a uno: `gasto_publico`, `inversion_publica`, `pensiones`, `empleo`, `salario_minimo` (salarios), `vivienda`, `energia`, `defensa`, `proteccion_social` y `demografia_familia`.
- Una unidad entra si trata de uno de esos temas o propone expresamente un impuesto, un beneficio fiscal o un gasto (dinero, fondos, dotación, inversión, financiación, plantillas o medios). El resto se inventaría como fuera de las áreas, con motivo y sin ficha. El criterio es temático y no usa recuentos por partido.
- El desglose no amplía la cobertura de la extracción v1: los puntos inventariados fuera de las áreas (197 del PSOE y 102 del PP) siguen sin ficha.
- **Unidad:** cada compromiso que el texto presenta por separado. Un punto con varias acciones independientes puede dividirse y comparte grupo. La repetición de la misma propuesta no crea otra medida: se anota como referencia adicional.
- Los diagnósticos, las críticas y el balance de lo ya hecho no son medidas. De lo ya aprobado que se propone ampliar o mantener, solo es propuesta lo que se anuncia.
- `specific_commitment`: acción verificable con instrumento identificable (crear, suprimir, fijar o cambiar algo concreto). `directional_commitment`: acción u orientación sin concretar el qué o el cómo («impulsar», «reforzar», «estudiar»). `aspiration`: objetivo o principio sin instrumento, incluidos los objetivos de resultado.
- La descripción es el **texto literal** del programa. No se parafrasea para hacer una propuesta más precisa, ni se añaden costes, fechas, porcentajes o mecanismos.
- «Medida común» exige la misma acción sobre el mismo objeto. Coincidir en el tema no basta. La equivalencia es un juicio documental, se justifica y no implica igual magnitud ni efecto.

## 4. Conversión a variables económicas

### 4.1 Coste utilizable

| Nivel | Origen del coste de la medida | Uso |
|---|---|---|
| **E1** | AIReF u otro organismo independiente competente, sobre esa medida y diseño | Central |
| **E2** | Memoria de impacto o presupuesto oficial de esa medida | Central |
| **E3** | Organismo oficial sobre una medida comparable | Solo sensibilidad, justificando la equivalencia |
| **E4** | Cifra declarada por el propio partido | Solo sensibilidad, etiquetada «declarada por el partido» |
| **E5** | Cálculo propio estático sobre datos oficiales, con método registrado | Central, con las condiciones de «Cálculo propio» |
| **E0** | Ninguno | `null`; no se cuantifica |

- Solo pueden ser centrales las cifras E1 o E2 de naturaleza **estática declarada** y las E5, estáticas por construcción.
- Naturaleza **no declarada o ambigua** respecto de los efectos dinámicos: solo sensibilidad, marcada como posible doble contabilización.
- Coste que **incluye respuestas** de comportamiento o macroeconómicas y no separa el efecto estático: no es entrada del motor, tampoco en sensibilidad.
- Una magnitud escrita en el programa (euros o % del PIB) es E4.
- Si varias estimaciones del mismo uso difieren, se ejecutan la más baja y la más alta. No se promedian. Un rango publicado se trata igual.
- Un plan, anuncio o presentación ministerial sin presupuesto aprobado ni memoria de impacto no es E2; como mucho E3. La batería ejecuta también la lectura contraria.
- **E3 exige** la misma acción sobre el mismo objeto (o sobre una parte, declarando lo que falta), con la intensidad que fija el programa (tipo, euros o unidades), sin escalado propio, e incremental sobre la base. Las cifras descartadas se anotan con su motivo en `politicas/costes_v1/busquedas.json`.
- Un cambio de tipo, tramo o deducción **solo se convierte con una estimación o mediante E5**. Sigue prohibida cualquier regla del tipo «un punto de tipo equivale a X» que no salga del método registrado.
- No se usan fuentes de prensa, de partidos distintos del proponente ni de entidades vinculadas a partidos.
- El **paquete central** contiene solo cifras centrales. El **paquete de sensibilidad** añade las demás. Ambos se construyen igual para los dos partidos. Un paquete central vacío significa que no hay cifras admisibles, no que el programa no tenga coste.

#### Cálculo propio (E5)

**Alcance:** solo cambios de `iva`, `irpf` e `is`. No cubre gasto (`g`, `ig`, transferencias) ni cotizaciones. Ampliarlo exige una versión nueva.

**Condiciones, todas obligatorias:**

- Datos de partida oficiales y trazables, como las estadísticas de la AEAT por tramos o las del IVA por tipos.
- Efecto estático: sin respuestas de comportamiento ni efectos macroeconómicos; estos últimos los calcula el motor.
- Método publicado, con huella y pruebas, idéntico para todas las medidas comparables.
- Si el programa no fija el parámetro que cambia, no se supone ninguno: no hay E5.
- Si existe una cifra E1 o E2 para la misma medida, prevalece, y la E5 pasa a sensibilidad.

**Calculadora y asignación separadas.** La calculadora recibe un cambio de parámetros y no lee fichas ni identifica partidos. Asignar cada medida a esos parámetros se hace en dos pasadas independientes, sin ver el resultado de la otra. Las diferencias y su resolución se registran; si el texto literal no permite decidir, la medida no recibe E5.

**Banda baja y alta.** Sale del error observado al retrocalcular reformas pasadas del mismo impuesto con cifra E1 o E2 estática. La regla de selección de reformas se fija en el método antes de calcular errores e incluye todas las que la cumplan. Se ejecutan los dos extremos, sin promediarlos. Sin reformas con las que medir el error de un impuesto, no hay E5 para él.

**Registro previo.** Antes de asignar cualquier medida: revisión independiente de quien escribió el método, con hallazgos y resolución anotados; registro en `politicas/metodo_e5_registro.json` (versión, huellas del método, del código y de los datos, revisión, fecha y estado); aprobación del responsable; y commit local con la etiqueta `metodo-e5`. Cada cifra E5 anota la huella y ese commit. Un cambio posterior exige versión nueva y publicar los resultados con ambos métodos.

### 4.2 Reglas de conversión

1. **Efecto estático e incremental** frente a la base común.
2. **Forma de la propuesta.** Cada cifra se asigna a una de tres formas:

| Forma | Qué es | Entrada principal del motor | Sensibilidad de conversión |
|---|---|---|---|
| **Importe fijo** | La propuesta fija euros (dotación, fondo, cuantía total) | Los mismos euros nominales en ambas economías, divididos cada año por el denominador **propio** | Pp fijos calculados con cada una de las tres sendas neutrales del motor y con la senda común y sus variantes |
| **Intensidad en % del PIB** | La propuesta se expresa en % del PIB | Se conserva la proporción | No requiere conversión |
| **Cambio paramétrico con coste estimado [S]** | Tipo, tramo, deducción o regla cuyo coste en euros se estima para un año | Proporción sobre el PIB de ese año (el de la fuente; si no lo da, la senda común), constante en pp | La misma proporción con las sendas neutrales del motor para el año de la estimación; y el importe tratado como euros fijos |

La forma no cambia el nivel de evidencia: una cifra de sensibilidad sigue siéndolo.

3. **Denominador propio.** `iva`, `irpf`, `is`, `cot_trab`, `cot_emp`: PIB sin cuña de IVA de esa economía. `g`, `ig`: PIB potencial nominal de esa economía (potencial por deflactor), porque así está definido el instrumento. Con ambos se conservan los euros ex ante. Un % del PIB usado en `g` o `ig` es una aproximación al % del potencial, que se anota.
4. **Circularidad.** El PIB propio depende de la política. Se resuelve fuera del motor por iteración: se parte de la senda común, se simula, se recalculan los pp con el denominador obtenido y se repite hasta que ningún pp cambie más de 0,000001, con un máximo de 50 iteraciones. Sin convergencia, la ejecución es inviable. Los retardos del motor pueden desplazar euros entre años; se informa la diferencia.
5. **Senda común** (`pib_nominal_v1`): referencia para expresar y comparar cifras fuera del motor y punto de partida de la iteración. 2025 es **observado**; 2026–2028, **cálculo propio sobre previsiones oficiales**; 2029–2046, **extensión propia**. No sustituye al PIB propio ni se presenta como proyección oficial. Su diferencia con las sendas neutrales del motor se publica.
6. **Importe fijo recurrente [S].** Una cuantía anual sin regla de actualización se mantiene en los mismos euros nominales; sensibilidad actualizada con el deflactor de la senda común. Sin año o base de precios declarados, solo sensibilidad, leyendo la cifra como euros corrientes de cada año.
7. **Unidades del motor.** `iva`, `irpf`, `is`, `cot_trab`, `cot_emp`: positivo = recaudar más. `g`, `ig`: positivo = gastar más.
8. **Naturaleza económica, no nombre.** El gasto va a `ig` solo si es formación bruta de capital según SEC 2010, y a `g` solo si es consumo público. «Invertir en educación» no basta. `ig` eleva el potencial y `g` no. Las partidas de gasto del motor (COFOG) no convierten: un importe sin naturaleza económica documentada no se reparte con sus pesos.
9. Transferencias, subvenciones, préstamos y participaciones de capital **no se meten en `g` ni en `ig`**. Una deducción o beneficio fiscal solo va al impuesto correspondiente si hay estimación de su recaudación. Un gasto mixto sin desglose documentado queda excluido.
10. **Sin doble contabilización.** No son entrada: recaudación atribuida a más actividad, empleo o consumo; ahorros por menores prestaciones debidos a esos efectos; intereses y efectos de segunda ronda, que calcula el motor; ni cifras ya incluidas en la base común. No se suman estimaciones alternativas de una medida, ni un total y sus componentes. Cada euro va a un solo instrumento.

    **Deflactación del IRPF.** La base supone que la tarifa se actualiza sola en las dos economías. Sumar a eso la cifra de deflactar contaría dos veces; no representarla deja sin efecto la propuesta. Con la base principal no se ve, por tanto, lo siguiente: frente a una base sin deflactar, quien propone deflactar tendría menos ingresos de IRPF y, sin compensación, más déficit que quien no lo propone, en unos 8.300 millones al año en 2030. La lectura `base_sin_deflactar` lo ejecuta: en las dos economías el IRPF recauda además la suma acumulada de los incrementos anuales de la AIReF (1.900, 4.000, 6.100, 8.300 y 10.500 millones en 2027–2031, de 0,10 a 0,48 puntos del PIB de la senda común, y la última proporción después), y el paquete del PP, que la propone, la quita. En B1 lo que quita se queda en la proporción de 2030. La capa común no se compensa en F1 ni F2; la medida del PP, sí. Trata como E1 la cifra de la AIReF y se informa aparte.
11. **Sin doble retardo.** La trayectoria es el nivel **decidido**; el motor aplica sus retardos.
12. **Agregación.** Se suman con su signo las medidas de un instrumento y se conservan los componentes. Si se solapan y no hay estimación conjunta, la interacción se declara no evaluada.
13. **Sin recortes al rango.** El rango es la zona validada del motor; un paquete nunca usa la de extrapolación. Si la suma supera el rango, no se trunca ni se eligen medidas para que quepa. El instrumento completo pasa a `excluida_rango` en ese paquete y la comparación queda marcada como no concluyente. En la batería aparece como ejecución inviable.
14. **Palancas compartidas.** Transferencias extraordinarias y series laborales no pueden diferir por economía. Las cotizaciones, la revalorización de las pensiones y la edad efectiva de jubilación tampoco, **salvo que exista para ellas un instrumento por economía** que cumpla todo esto:
    - su diseño (unidad, límites, ecuaciones, incidencia y pruebas) se sella con huella, aprobación del responsable, commit local y etiqueta **antes de asignarle ninguna medida**; para las cotizaciones, `instrumento-cotizaciones`;
    - es una capa de cada economía sobre el exógeno común, que sigue siendo el mismo para las dos; con la capa a cero se reproducen exactamente los resultados anteriores;
    - supera las pruebas de simetría, de intercambio de etiquetas y de ausencia de doble contabilización con `motor/contributions.py` y `motor/cohorts.py`.

    Una vez probado, cuenta como instrumento a efectos del apartado 2. Mientras no lo esté, las propuestas sobre estas materias son `excluida_motor`. Ninguna se aproxima con otro instrumento ni con exógenos o parámetros.

La conversión de importes fijos (puntos 3 y 4) está implementada en `comparacion/paquetes.py`.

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

- No se supone autofinanciación por crecimiento. Ingresos por lucha contra el fraude, «eficiencias» o recortes sin partidas solo entran con estimación E1 o E2; con E4 se muestran únicamente en sensibilidad. E5 no sirve para ellos.
- Los ahorros siguen las mismas exigencias que los costes.
- Los fondos europeos o externos se registran aparte y no se suman sin norma que los asigne y mecanismo en el motor.

Para cada paquete se publica un balance anual: coste representado, financiación representada, **saldo representado sin financiación identificada**, importes excluidos y número de medidas con coste `null`. Separa lo calculado con E5 y cuenta aparte las medidas de gasto sin coste. Ese saldo solo describe la parte cuantificada; como E5 solo cubre impuestos, no se lee como el saldo del programa.

Se ejecutan tres escenarios, aplicando el mismo a A y a B. Ninguno es el central:

| Escenario | Saldo representado sin financiación |
|---|---|
| **F0. Tal como consta** | Va a déficit y deuda; el motor no tiene reacción fiscal |
| **F1. Compensación por gasto [S]** | Se compensa ex ante con `g` |
| **F2. Compensación por ingresos [S]** | Se compensa ex ante con `irpf` |

La compensación es anual y funciona en los dos sentidos: un superávit representado reduce IRPF o aumenta `g`. Se calcula sobre los niveles decididos: los retardos del motor pueden dejar desfases anuales, que se informan. No garantiza equilibrio ex post. Si no cabe en el rango, ese escenario se declara inviable, sin recortarlo. F1 y F2 no son propuestas de ningún partido. Un escenario que anule por construcción el instrumento de un paquete (F2 con solo `irpf` o `cot_trab`; F1 con solo `g`) no cuenta como cambio de signo ni como cero.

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
- El gasto que dependa de cada presupuesto anual y no tenga continuidad legal clara se ejecuta de dos formas: se mantiene o termina en 2030. Para los importes representados, la primera lectura coincide con la modalidad A.
- Una rampa se detiene en el nivel alcanzado en 2030. Los tramos prometidos para después no se ejecutan.
- Como al corte ninguna promesa está ejecutada, cada una lleva estado propio:
  - **B1, cumplimiento programado [S]:** se ejecuta dentro del mandato según su calendario.
  - **B0, sin ejecución:** solo base común. Es el contrafactual, igual para ambos.
- No se asignan probabilidades de cumplimiento ni se usa el historial para aplicar descuentos distintos.
- Las promesas fuera de la ventana de B1 se listan en un anexo separado de **promesas no ejecutadas**, con importe si consta.

La continuidad legal en B es una hipótesis sobre la forma que tendría la norma; cada ficha la justifica. Si no puede justificarse, se ejecutan las dos lecturas.

## 7. Ejecución

- A y B comparten estado inicial, parámetros, exógenos y shocks en un mismo `Environment`. `differences` rechaza entornos distintos. Los instrumentos del punto 4.2.14 son política de cada economía, no entornos distintos.
- **El motor solo recibe instrumentos.** Las etiquetas son `A` y `B`; la correspondencia con los partidos queda en un registro externo. Intercambiar paquetes entre etiquetas debe intercambiar exactamente los resultados.
- Esto no es una revisión ciega: la simetría de la extracción depende de la ficha y de la segunda revisión.
- Los paquetes, sus alternativas y la batería se **congelan con huella antes de la primera ejecución**. Una corrección posterior se documenta según la regla inicial.
- **Prerregistro.** Cada hito lleva aprobación del responsable, commit local sin push y etiqueta anotada: `protocolo-1.2`, `protocolo-1.3`, `metodo-e5`, `instrumento-cotizaciones`, `paquetes-congelados` y `bateria-congelada`. Una prueba comprueba que el commit de cada registro es anterior, en el historial, al de su primera aplicación. Es un registro local sin sello externo: no demuestra la fecha ante terceros. La batería comprueba además las huellas de `politicas/paquetes_v1/registro.json` antes de ejecutar.

**Orden:** (1) ampliar el esquema y las pruebas; (2) fijar senda nominal y alcance de la base común; (3) archivar ambos programas; (4) extraer todas las medidas de ambos; (5) registrar el método E5 y sellar los instrumentos por economía; (6) segunda revisión de las fichas; (7) buscar costes con el mismo procedimiento, registrar cada búsqueda sin resultado y asignar E5; (8) revisar lo añadido en el paso 7; (9) informe de cobertura; (10) congelar; (11) ejecutar. Cada paso requiere que su fase esté autorizada.

### Informe de cobertura, previo a los resultados

Por partido y área: número de medidas por clase y representabilidad; importes documentados representados y excluidos, con costes e ingresos separados y sin compensarlos; medidas representadas solo mediante E5; y medidas sin coste. Los recuentos no miden importancia, y no se calcula un porcentaje de cobertura monetaria como si los importes desconocidos fueran cero.

Además, una matriz **medida excluida × indicador** marca `canal_plausible`, `sin_canal_identificado` o `desconocido`, con justificación y sin asignar magnitud. En caso de duda se marca `desconocido`.

### Batería de robustez mínima

| Dimensión | Ejecuciones |
|---|---|
| Pensiones | Las tres variantes `v2`, todas; demanda coherente como sensibilidad |
| Financiación | F0, F1, F2 |
| Modalidad | A; B1 y B0 |
| Paquetes | Central y de sensibilidad (§4.1); costes alternativos, duración y calendario (§4–§6); lecturas alternativas `psoe-032_como_central` y `base_sin_deflactar`; `psoe-032` con el calendario de cuatro años del programa y concentrado en 2029–2030 |
| Cálculo propio | Paquete central con E5 baja, con E5 alta y sin cifras E5 |
| Conversión | Denominador propio como principal; sendas neutrales del motor y senda común con sus variantes (§4.2) |
| Parámetros | `v1` (referencia de desarrollo) y `v3` (experimental) |
| Mecanismos asimétricos | `alpha_g`, `iota_cit`, `iota_cf`, `eps_l` y `chi`, de uno en uno: extremos de su rango declarado, y 0 en los cuatro primeros; `theta_ig` = 0; `rho_emp` 1 y 0 solo si un paquete mueve `cot_emp` |
| Otros | Variantes estructurales de `motor/sensitivity.py` (`iva_traslado_integro` es `chi` = 1); entornos con tipos externos y demanda exterior alternativos |

La lista cerrada de ejecuciones es `politicas/bateria_v1.json`. Sin ninguna cifra E5, la dimensión «Cálculo propio» queda en una sola versión. Las tres primeras dimensiones, los parámetros `v1`/`v3` y las versiones de «Cálculo propio» se cruzan por completo. Las alternativas de paquetes, mecanismos y otros se ejecutan de una en una sobre ese cruce, además de un caso conjunto con todos los extremos bajos de coste y otro con todos los altos, cada uno aplicado a ambos. Esto no explora todas las interacciones, y se declara. Cada A − B usa el mismo entorno para los dos. No es un intervalo de probabilidad ni un Monte Carlo.

## 8. Reglas de conclusión

**No hay ganador global, puntuación ni índice.** Los indicadores y años se presentan desglosados; B0 y las ejecuciones sin cifras E5 son controles y no cuentan para los signos.

Para cada indicador, horizonte (2030, 2035, 2046) y modalidad se asigna la **primera** etiqueta que corresponda:

| Etiqueta | Condición | Qué puede decirse |
|---|---|---|
| **No evaluable** | El indicador depende de un bloque ausente (vivienda, distribución, calidad de servicios, emisiones…) o ningún paquete tiene un canal representado hacia él | Nada comparativo |
| **No concluyente por cobertura** | Una exclusión de cualquiera de los dos tiene canal `canal_plausible` o `desconocido`, o hay un instrumento `excluida_rango` | Solo la diferencia de los **subpaquetes representados** |
| **No concluyente por sensibilidad** | El signo cambia, la diferencia es cero en parte de las ejecuciones o falta una ejecución requerida | El rango completo y qué supuesto lo cambia |
| **Exploratorio** | La diferencia solo aparece con el paquete de sensibilidad | El rango, diciendo que depende de cifras no centrales |
| **Condicional (estimación propia)** | Como «Condicional», pero sin las cifras E5 la diferencia desaparece o cambia de signo en alguna ejecución | La frase de «Condicional», diciendo que depende de costes de cálculo propio y nombrando todas las medidas E5 del paquete central |
| **Condicional** | El paquete central produce la diferencia y el signo se mantiene en toda la batería | «En este modelo experimental y con estos supuestos, A − B es positivo/negativo en …» |

- Una ejecución requerida que falta se mira antes que «Exploratorio». En «Exploratorio», las ejecuciones centrales son todas cero por definición: «cero en parte» se refiere a las de sensibilidad. Una diferencia de valor absoluto no mayor que 0,000001 en la unidad del indicador es cero.
- No se descarta una exclusión alegando que es pequeña sin una estimación documentada.
- Si la diferencia depende de un mecanismo hipotético, aunque mantenga el signo, se nombra junto al resultado. Que sobreviva a la batería no lo valida.
- Déficit, deuda y sostenibilidad nunca pasan de lectura contable de los subpaquetes: faltan reacción fiscal y gasto por envejecimiento en sanidad y cuidados.
- «Positivo» no significa «mejor». «Condicional» no demuestra causalidad.
- Se presenta siempre el mínimo y el máximo de las ejecuciones, sin elegir una central, junto con la cobertura, las exclusiones y el estado `experimental_no_validado`.

### Desigualdades conocidas del motor

Se publican junto a cualquier resultado: `ig` tiene efecto de oferta y `g` no; IRPF afecta a la oferta de trabajo, y Sociedades e IVA absorbido por márgenes a la inversión; varias áreas del catálogo no tienen palanca por economía; las palancas de cotizaciones no tienen canal de coste laboral ni cambian pensiones futuras; `ig` se ejecuta suponiendo que todo suma capital (`theta_ig` = 1) salvo en su alternativa; la base supone que el IRPF se deflacta solo en las dos economías, así que en la lectura principal proponer deflactarlo no las puede diferenciar y no proponerlo no penaliza (4.2.10); solo el partido que gobierna puede tener planes ministeriales sobre sus propias propuestas, lo que da a un lado más cifras E3 posibles; E5 amplía la cobertura de los impuestos y no la del gasto, con distinto peso en cada paquete; y no se ven efectos de calidad ni distributivos. Hasta completar la cobertura no se sabe a qué paquete favorece cada omisión.

## 9. Lista de control antes de ejecutar

- [ ] Autorización expresa de la comparación y de su etiquetado.
- [ ] `perfil_v2` probado; senda nominal y base común fijadas; conversión de importes fijos implementada y probada.
- [ ] Ambos programas archivados con huella; las 17 áreas revisadas y el resto del texto inventariado.
- [ ] `perfil_v2` ampliado a E5 y probado.
- [ ] Método E5 revisado de forma independiente, registrado y etiquetado antes de asignar medidas; asignación en dos pasadas.
- [ ] Cada instrumento por economía en uso, sellado antes de asignarle medidas y probado.
- [ ] Plantillas de programa con su divulgación probada.
- [ ] Todas las medidas con ficha; ninguna cifra sin fuente; segunda revisión hecha; si no es independiente, se declara junto a cada resultado.
- [ ] Balances de financiación, anexo de no ejecutadas, informe de cobertura y matriz de canales.
- [ ] Paquetes y batería congelados con huella, commit y etiqueta; prueba del orden de los commits superada.
- [ ] Pruebas de integridad, simetría e intercambio de etiquetas superadas.
