# Protocolo de comparación política, versión 1.2: borrador de cambios

**Versión:** protocolo-1.2 · **Fecha:** 05-12-2026 · **Base:** protocolo-1.1 · **Motor de referencia:** 0.8.3

**Estado:** integrado y sellado el 24-12-2026 en el [protocolo vigente](PROTOCOLO_COMPARACION_POLITICA.md). Este documento queda como registro de los cambios.

## Estado y registro

La 1.2 se aprobó en principio el 05-12-2026. La revisión EGM del mismo día obligó a corregirla ([informe consolidado](revisiones/egm_2026-12-05/consolidated_review_report.md), S1–S8) y el responsable aprobó las decisiones D1–D5. El texto corregido está pendiente de su revisión.

| Estado | Significado |
|---|---|
| `borrador` | El texto puede cambiar |
| `aprobado_sin_sellar` | El responsable ha aprobado el texto; sigue rigiendo la versión anterior |
| `vigente` | Integrado y registrado con su huella |
| `sustituida` | Versión anterior, conservada sin editar |

El estado oficial es el campo `estado` de [`politicas/protocolo_registro.json`](../politicas/protocolo_registro.json). Mientras la 1.2 no tenga entrada, es el de la cabecera de este documento.

## Apartados afectados

La lista es cerrada: introducción (incluye el nuevo apartado 0), 3, 4.1, 4.2 (solo el punto 14), 5, 7, 8 y 9. Los apartados 1, 2, 4.3 y 6, y los puntos 1–13 del 4.2, no cambian.

| Apartado | Texto 1.1 | Texto 1.2 | Efecto |
|---|---|---|---|
| Introducción | Reglas fijadas antes de leer los programas | Declara que los cambios son posteriores a la lectura y publica la incidencia previa de E5 | Los resultados llevan esa advertencia |
| 0 (nuevo) | No existe | Tipos de escenario, procedencia, plantillas de programa y partidos | Una plantilla no se puede ver sin la divulgación del protocolo |
| 3 | 12 áreas | 17 áreas con criterio escrito; ficha con E5 | Desglose más fino; no amplía la cobertura |
| 4.1 | Central: E1 y E2. Un cambio de tipo sin estimación no se convierte | Se añade E5, cálculo propio de IVA, IRPF y Sociedades | Más medidas de impuestos pueden entrar en el paquete central |
| 4.2, punto 14 | Cotizaciones y pensiones no difieren por economía | Pueden diferir con un instrumento sellado antes de asignarle medidas | Condicionado a un cambio de motor probado |
| 5 | Balance sin distinguir el origen de las cifras | El balance separa E5 y el gasto sin coste | Se ve la asimetría del saldo |
| 7 | Congelación con huella; batería sin E5 | Commits y etiquetas por hito; batería con E5 | Orden de registro comprobable en local |
| 8 | Cinco etiquetas | Se añade «Condicional (estimación propia)» | Un signo que depende de E5 queda identificado |
| 9 | 12 áreas | 17 áreas y controles nuevos | Más condiciones antes de ejecutar |

## Alternativas y riesgos de cada cambio

| Cambio | Alternativas descartadas | Riesgos | Mitigación |
|---|---|---|---|
| **E5** | No calcular costes (paquetes centrales vacíos). E5 también para el gasto (D5) | El método se define conociendo las medidas. Amplía más la cobertura de un partido que la del otro | Calculadora separada de la asignación, banda por retrocálculo, revisión independiente, registro previo, etiquetas |
| **Instrumentos por economía** | Aplazarlo a una 1.3 (D4) | Se decide conociendo las medidas. Doble contabilización con `contributions.py` y `cohorts.py` | Sellado antes de asignar medidas, capa nula idéntica al motor actual, pruebas |
| **Plantillas en el laboratorio** | Prohibir las plantillas. Mostrarlas sin la divulgación | Una diferencia casi nula se lee como equivalencia; una diferencia de subpaquetes, como la de los programas | Divulgación obligatoria, «efecto no evaluado», sin plantilla si no se puede mostrar |
| **Solo PSOE y PP** | Incluir Vox, Frente Amplio o coaliciones | Elegir partidos o parejas ya es un juicio | Exigir en la 1.3 un criterio de selección y emparejamiento escrito |
| **17 áreas** | Mantener 12. Añadir temas para lo hoy inventariado fuera de áreas | Se decide tras ver la extracción. Puede parecer que cubre más | Criterio temático sin recuentos; declarar que no amplía la cobertura |
| **Commits de prerregistro** | Solo el JSON local. Sello externo, que exige autorización | Un historial local se puede reescribir | Etiquetas anotadas, prueba de orden y declaración del límite |

## Sellado

Se ejecuta solo con la aprobación expresa del responsable. Cambios exactos:

1. `docs/PROTOCOLO_COMPARACION_POLITICA.md` se mueve sin editar a `docs/historico/PROTOCOLO_COMPARACION_POLITICA_1.1.md`. Sus enlaces relativos quedan rotos a propósito, para conservar la huella.
2. Una copia de ese texto, con las ediciones de la sección siguiente, pasa a ser `docs/PROTOCOLO_COMPARACION_POLITICA.md`. La diferencia con la 1.1 solo toca los apartados de la lista cerrada.
3. En `politicas/protocolo_registro.json`, la 1.1 cambia `fichero` a la ruta de `historico/` y `estado` a `sustituida`, con la misma huella. Se añade la entrada `protocolo-1.2`, `vigente`, con programas descargados y leídos al registrar.
4. En `tests/test_extraccion_programas.py`, la clase `Protocolo` pasa a exigir `protocolo-1.2` vigente y `programas_leidos_al_registrar` verdadero, porque esta versión se escribió después de leerlos.
5. Enlaces: `docs/FASE_1_1_PROTOCOLO_Y_EXTRACCION.md` y `politicas/extraccion_v1/CRITERIOS.md` apuntan a la 1.1 de `historico/`; `README.md` y `docs/README.md`, a la 1.2.
6. Commit local sin push y etiqueta anotada `protocolo-1.2`.

### JSON y prueba que se aplican

En `politicas/protocolo_registro.json`, la entrada `protocolo-1.1` cambia solo estos dos campos:

```json
"fichero": "docs/historico/PROTOCOLO_COMPARACION_POLITICA_1.1.md",
"estado": "sustituida"
```

Y se añade al final de `versiones`. `sha256_lf` y `registrado_utc` se calculan al sellar:

```json
{
  "version": "protocolo-1.2",
  "fichero": "docs/PROTOCOLO_COMPARACION_POLITICA.md",
  "sha256_lf": "<sha256 del fichero integrado, con LF>",
  "estado": "vigente",
  "registrado_utc": "<hora UTC del sellado>",
  "programas_descargados_al_registrar": true,
  "programas_leidos_al_registrar": true,
  "resultados_electorales_consultados": false,
  "resultados_de_partidos_ejecutados": false
}
```

`resultados_electorales_consultados` se confirma con el responsable en el momento del sellado.

En la clase `Protocolo`, las tres últimas líneas pasan a ser:

```python
current = versions["protocolo-1.2"]
self.assertEqual(current["estado"], "vigente")
self.assertTrue(current["programas_leidos_al_registrar"])
```

## Texto de integración

Cada edición sustituye un fragmento literal y único de la 1.1. Lo no citado queda igual.

### Introducción

#### Edición 1

Sustituye:

~~~text
**Versión:** protocolo-1.1 · **Fecha:** 29-11-2026 · **Motor de referencia:** 0.8.3 (`comparacion/referencia_v1.json`)

Fija las reglas **antes** de extraer medidas y de ver resultados. No contiene medidas, no configura países y no usa resultados electorales. La 1.1 acompaña a la autorización de la extracción; no autoriza ejecutar la comparación.

La huella de esta versión se anota en [`politicas/protocolo_registro.json`](../politicas/protocolo_registro.json) antes de leer los programas. La 1.0 se conserva en [historico/](historico/PROTOCOLO_COMPARACION_POLITICA_1.0.md).
~~~

Por:

~~~text
**Versión:** protocolo-1.2 · **Fecha:** 05-12-2026 · **Motor de referencia:** 0.8.3 (`comparacion/referencia_v1.json`)

Fija las reglas para comparar paquetes de programa. La 1.1 se registró antes de leer los programas; **la 1.2 cambia reglas después de haberlos leído**. No contiene medidas, no configura países, no usa resultados electorales y no autoriza ejecutar la comparación.

La huella y el estado de cada versión se anotan en [`politicas/protocolo_registro.json`](../politicas/protocolo_registro.json). La [1.1](historico/PROTOCOLO_COMPARACION_POLITICA_1.1.md) y la [1.0](historico/PROTOCOLO_COMPARACION_POLITICA_1.0.md) se conservan en `historico/`.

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
~~~

#### Edición 2

Sustituye:

~~~text
## 1. Fuentes y corte documental
~~~

Por:

~~~text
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
~~~

### Apartado 3

#### Edición 3

Sustituye:

~~~text
| Coste o impacto fiscal | Cifra, signo, año, base de comparación, nivel de evidencia | `cuantificacion.fuente_coste`; nivel: **falta** |
~~~

Por:

~~~text
| Coste o impacto fiscal | Cifra, signo, año, base de comparación, nivel de evidencia. En E5, además, huella del método, parámetro asignado y resultado de las dos pasadas | `cuantificacion.fuente_coste`; nivel: **falta**; E5: **falta** |
~~~

#### Edición 4

Sustituye:

~~~text
- Los dos programas se leen completos, con los mismos criterios. Áreas: fiscalidad; gasto público; inversión; pensiones; empleo y mercado laboral; salarios; vivienda; energía; defensa; sanidad y educación; protección social; demografía y familia. El resto se inventaría como fuera de las áreas, sin ficha.
~~~

Por:

~~~text
- Los dos programas se leen completos, con los mismos criterios. Las áreas son las 17 de las fichas `perfil_v2` ([catálogo](CATALOGO_POLITICAS.md)). Desglosan los doce temas de la 1.1 y no añaden temas:
  - Si la unidad es tributaria, manda el impuesto, porque cada uno entra en el modelo por una vía distinta: `iva`, `irpf`, `sociedades`, `cotizaciones` y `otros_impuestos`. Sustituyen al tema de fiscalidad.
  - `sanidad` y `educacion` separan un tema en dos funciones distintas del gasto público (COFOG 07 y 09).
  - El resto se corresponde uno a uno: `gasto_publico`, `inversion_publica`, `pensiones`, `empleo`, `salario_minimo` (salarios), `vivienda`, `energia`, `defensa`, `proteccion_social` y `demografia_familia`.
- Una unidad entra si trata de uno de esos temas o propone expresamente un impuesto, un beneficio fiscal o un gasto (dinero, fondos, dotación, inversión, financiación, plantillas o medios). El resto se inventaría como fuera de las áreas, con motivo y sin ficha. El criterio es temático y no usa recuentos por partido.
- El desglose no amplía la cobertura de la extracción v1: los puntos inventariados fuera de las áreas (197 del PSOE y 102 del PP) siguen sin ficha.
~~~

### Apartado 4.1

#### Edición 5

Sustituye:

~~~text
| **E0** | Ninguno | `null`; no se cuantifica |
~~~

Por:

~~~text
| **E5** | Cálculo propio estático sobre datos oficiales, con método registrado | Central, con las condiciones de «Cálculo propio» |
| **E0** | Ninguno | `null`; no se cuantifica |
~~~

#### Edición 6

Sustituye:

~~~text
- Solo una cifra E1 o E2 de naturaleza **estática declarada** puede ser central.
~~~

Por:

~~~text
- Solo pueden ser centrales las cifras E1 o E2 de naturaleza **estática declarada** y las E5, estáticas por construcción.
~~~

#### Edición 7

Sustituye:

~~~text
- Un cambio de tipo, tramo o deducción **sin estimación no se convierte**: no se usan reglas del tipo «un punto de tipo equivale a X».
~~~

Por:

~~~text
- Un cambio de tipo, tramo o deducción **solo se convierte con una estimación o mediante E5**. Sigue prohibida cualquier regla del tipo «un punto de tipo equivale a X» que no salga del método registrado.
~~~

#### Edición 8

Sustituye:

~~~text
- El **paquete central** contiene solo cifras centrales. El **paquete de sensibilidad** añade las demás. Ambos se construyen igual para los dos partidos. Un paquete central vacío significa que no hay cifras admisibles, no que el programa no tenga coste.
~~~

Por:

~~~text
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
~~~

### Apartado 4.2, punto 14

#### Edición 9

Sustituye:

~~~text
14. **Palancas compartidas.** Cotizaciones, pensiones, transferencias extraordinarias y series laborales no pueden diferir por país. Las propuestas sobre ellas son `excluida_motor`, y no se aproximan con otro instrumento ni con exógenos o parámetros.
~~~

Por:

~~~text
14. **Palancas compartidas.** Transferencias extraordinarias y series laborales no pueden diferir por economía. Las cotizaciones, la revalorización de las pensiones y la edad efectiva de jubilación tampoco, **salvo que exista para ellas un instrumento por economía** que cumpla todo esto:
    - su diseño (unidad, límites, ecuaciones, incidencia y pruebas) se sella con huella, aprobación del responsable, commit local y etiqueta **antes de asignarle ninguna medida**; para las cotizaciones, `instrumento-cotizaciones`;
    - es una capa de cada economía sobre el exógeno común, que sigue siendo el mismo para las dos; con la capa a cero se reproducen exactamente los resultados anteriores;
    - supera las pruebas de simetría, de intercambio de etiquetas y de ausencia de doble contabilización con `motor/contributions.py` y `motor/cohorts.py`.

    Una vez probado, cuenta como instrumento a efectos del apartado 2. Mientras no lo esté, las propuestas sobre estas materias son `excluida_motor`. Ninguna se aproxima con otro instrumento ni con exógenos o parámetros.
~~~

### Apartado 5

#### Edición 10

Sustituye:

~~~text
- No se supone autofinanciación por crecimiento. Ingresos por lucha contra el fraude, «eficiencias» o recortes sin partidas solo entran con estimación E1 o E2; con E4 se muestran únicamente en sensibilidad.
~~~

Por:

~~~text
- No se supone autofinanciación por crecimiento. Ingresos por lucha contra el fraude, «eficiencias» o recortes sin partidas solo entran con estimación E1 o E2; con E4 se muestran únicamente en sensibilidad. E5 no sirve para ellos.
~~~

#### Edición 11

Sustituye:

~~~text
importes excluidos y número de medidas con coste `null`. Ese saldo solo describe la parte cuantificada.
~~~

Por:

~~~text
importes excluidos y número de medidas con coste `null`. Separa lo calculado con E5 y cuenta aparte las medidas de gasto sin coste. Ese saldo solo describe la parte cuantificada; como E5 solo cubre impuestos, no se lee como el saldo del programa.
~~~

### Apartado 7

#### Edición 12

Sustituye:

~~~text
- A y B comparten estado inicial, parámetros, exógenos y shocks en un mismo `Environment`. `differences` rechaza entornos distintos.
~~~

Por:

~~~text
- A y B comparten estado inicial, parámetros, exógenos y shocks en un mismo `Environment`. `differences` rechaza entornos distintos. Los instrumentos del punto 4.2.14 son política de cada economía, no entornos distintos.
~~~

#### Edición 13

Sustituye:

~~~text
- Los paquetes, sus alternativas y la batería se **congelan con huella antes de la primera ejecución**. Una corrección posterior se documenta según la regla inicial.

**Orden:** (1) ampliar el esquema y las pruebas; (2) fijar senda nominal y alcance de la base común; (3) archivar ambos programas; (4) extraer todas las medidas de ambos; (5) buscar costes con el mismo procedimiento y registrar cada búsqueda sin resultado; (6) segunda revisión; (7) informe de cobertura; (8) congelar; (9) ejecutar. Cada paso requiere que su fase esté autorizada.
~~~

Por:

~~~text
- Los paquetes, sus alternativas y la batería se **congelan con huella antes de la primera ejecución**. Una corrección posterior se documenta según la regla inicial.
- **Prerregistro.** Cada hito lleva aprobación del responsable, commit local sin push y etiqueta anotada: `protocolo-1.2`, `metodo-e5`, `instrumento-cotizaciones`, `paquetes-congelados` y `bateria-congelada`. Una prueba comprueba que el commit de cada registro es anterior, en el historial, al de su primera aplicación. Es un registro local sin sello externo: no demuestra la fecha ante terceros.

**Orden:** (1) ampliar el esquema y las pruebas; (2) fijar senda nominal y alcance de la base común; (3) archivar ambos programas; (4) extraer todas las medidas de ambos; (5) registrar el método E5 y sellar los instrumentos por economía; (6) segunda revisión de las fichas; (7) buscar costes con el mismo procedimiento, registrar cada búsqueda sin resultado y asignar E5; (8) revisar lo añadido en el paso 7; (9) informe de cobertura; (10) congelar; (11) ejecutar. Cada paso requiere que su fase esté autorizada.
~~~

#### Edición 14

Sustituye:

~~~text
Por partido y área: número de medidas por clase y representabilidad; importes documentados representados y excluidos, con costes e ingresos separados y sin compensarlos; y medidas sin coste.
~~~

Por:

~~~text
Por partido y área: número de medidas por clase y representabilidad; importes documentados representados y excluidos, con costes e ingresos separados y sin compensarlos; medidas representadas solo mediante E5; y medidas sin coste.
~~~

#### Edición 15

Sustituye:

~~~text
| Conversión | Denominador propio como principal; sendas neutrales del motor y senda común con sus variantes (§4.2) |
~~~

Por:

~~~text
| Cálculo propio | Paquete central con E5 baja, con E5 alta y sin cifras E5 |
| Conversión | Denominador propio como principal; sendas neutrales del motor y senda común con sus variantes (§4.2) |
~~~

#### Edición 16

Sustituye:

~~~text
Las tres primeras dimensiones y los parámetros `v1`/`v3` se cruzan por completo.
~~~

Por:

~~~text
Las tres primeras dimensiones, los parámetros `v1`/`v3` y las tres versiones de «Cálculo propio» se cruzan por completo.
~~~

### Apartado 8

#### Edición 17

Sustituye:

~~~text
B0 es el control y no cuenta para los signos.
~~~

Por:

~~~text
B0 y las ejecuciones sin cifras E5 son controles y no cuentan para los signos.
~~~

#### Edición 18

Sustituye:

~~~text
| **Condicional** | El paquete central produce la diferencia y el signo se mantiene en toda la batería | «En este modelo experimental y con estos supuestos, A − B es positivo/negativo en …» |
~~~

Por:

~~~text
| **Condicional (estimación propia)** | Como «Condicional», pero sin las cifras E5 la diferencia desaparece o cambia de signo en alguna ejecución | La frase de «Condicional», diciendo que depende de costes de cálculo propio y nombrando todas las medidas E5 del paquete central |
| **Condicional** | El paquete central produce la diferencia y el signo se mantiene en toda la batería | «En este modelo experimental y con estos supuestos, A − B es positivo/negativo en …» |
~~~

#### Edición 19

Sustituye:

~~~text
las cotizaciones y siete áreas del catálogo no tienen palanca por país; y no se ven efectos de calidad ni distributivos.
~~~

Por:

~~~text
siete áreas del catálogo no tienen palanca por economía, ni las cotizaciones mientras su instrumento no esté sellado y probado; E5 amplía la cobertura de los impuestos y no la del gasto, con distinto peso en cada paquete; y no se ven efectos de calidad ni distributivos.
~~~

### Apartado 9

#### Edición 20

Sustituye:

~~~text
- [ ] Ambos programas archivados con huella; las 12 áreas revisadas y el resto del texto inventariado.
~~~

Por:

~~~text
- [ ] Ambos programas archivados con huella; las 17 áreas revisadas y el resto del texto inventariado.
- [ ] `perfil_v2` ampliado a E5 y probado.
- [ ] Método E5 revisado de forma independiente, registrado y etiquetado antes de asignar medidas; asignación en dos pasadas.
- [ ] Cada instrumento por economía en uso, sellado antes de asignarle medidas y probado.
- [ ] Plantillas de programa con su divulgación probada.
~~~

#### Edición 21

Sustituye:

~~~text
- [ ] Paquetes y batería congelados con huella.
~~~

Por:

~~~text
- [ ] Paquetes y batería congelados con huella, commit y etiqueta; prueba del orden de los commits superada.
~~~
