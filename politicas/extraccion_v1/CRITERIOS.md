# Criterios de codificación (extracción v1)

Se aplican igual a los dos programas. Concretan el [protocolo 1.1](../../docs/historico/PROTOCOLO_COMPARACION_POLITICA_1.1.md), que no se modifica.

**Cuándo se fijaron:** el 29-11-2026, **después de leer ambos programas** y antes de redactar las fichas. A diferencia de las reglas del protocolo, estas convenciones no son ciegas al contenido. Son decisiones de quien codifica y deben pasar la segunda revisión.

## 1. Unidad

- La unidad de partida es el punto numerado de cada programa. Un punto se divide (mismo `grupo_id`) cuando contiene acciones que afectan a **instrumentos fiscales o palancas distintos**, que tienen **cuantía propia** o que son materia de **dos temas** del protocolo. La división es potestativa en el protocolo: los recuentos dependen de ella y no miden importancia.
- Las repeticiones no crean ficha: se anotan como referencia a la primera.
- Los anuncios en la prosa que no están en ningún punto numerado tienen ficha propia. Diagnósticos, críticas y balance, no.
- Las medidas no publicadas se registran como tales. No se deduce su contenido.
- Las citas se cortan del texto del PDF archivado. La normalización solo deshace efectos de maquetación.

## 2. Qué entra en las áreas

Entra una unidad si:

1. trata de uno de los doce temas del protocolo (fiscalidad, gasto, inversión, pensiones, empleo, salarios, vivienda, energía, defensa, sanidad y educación, protección social, demografía y familia), o
2. propone expresamente un impuesto o beneficio fiscal, o gasto: dinero, fondos, dotación, inversión, financiación, plantillas o medios.

Queda fuera, y se inventaría con su motivo, lo que sea solo penal, judicial, institucional, de derechos civiles, memoria, cultura, medio ambiente, agricultura, consumo, digital, industria sin gasto ni impuesto, migración o política exterior. Crear un organismo sin mencionar dotación, plantilla ni medios no basta. La defensa de partidas del presupuesto europeo (PAC, pesca, cohesión) es política exterior en los dos programas.

## 3. Área de la ficha

Si la unidad es tributaria, manda el impuesto (`iva`, `irpf`, `sociedades`, `cotizaciones`, `otros_impuestos`), aunque su fin sea otro, como la vivienda. En lo demás, la materia.

## 4. Concreción

- `specific_commitment`: aprobar, crear, derogar, eliminar, fijar, prohibir o cambiar un objeto identificado (una ley, un impuesto, una prestación, un límite, una cifra).
- `directional_commitment`: reforzar, impulsar, promover, mejorar, fomentar, avanzar, apoyar, estudiar o garantizar sin decir cómo; y «desplegar» un plan sin concretar su cambio.
- `aspiration`: objetivo de resultado o principio sin instrumento.

## 5. Representabilidad

| Código | Estado | Significado |
|---|---|---|
| `g`, `ig`, `iva`, `irpf`, `is` | `excluida_sin_cifra` | Hay palanca. Falta una cifra utilizable |
| `mix` | `excluida_sin_cifra` | Gasto sin desglose entre consumo, inversión y transferencias: no se puede asignar palanca |
| `fis` | `excluida_sin_cifra` | Beneficio o cambio fiscal sin identificar el impuesto |
| `tra`, `pen`, `cot`, `lab`, `sal`, `viv`, `ene`, `fin`, `imp`, `ter`, `reg`, `mar`, `int` | `excluida_motor` | No hay palanca que pueda diferir por país |

Códigos sin palanca: transferencias y prestaciones; pensiones; cotizaciones; regulación laboral; salarios; vivienda; energía y regulación sectorial energética; operaciones financieras (préstamos, avales, fondos de capital, deuda); otros impuestos; financiación entre administraciones; regulación sin variable presupuestaria; marco fiscal sin instrumento; actuación internacional.

## 6. Cifras

- Toda cifra del programa se guarda en `magnitud` con su texto literal.
- Solo se anota **coste** (nivel E4, naturaleza no declarada) cuando el texto presenta la cifra como gasto o ingreso público en euros o en % del PIB. No son coste: préstamos y avales; deuda asumida; importes «movilizados» que mezclan sector privado, crédito o varias administraciones sin desglose; importes por persona; tipos impositivos; objetivos.
- **Para cuantificar**, además, la cifra debe identificarse como **gasto adicional** sobre la base común y su naturaleza (consumo público o formación bruta de capital) debe ser inequívoca. Se deduce de las reglas 1, 8, 9 y 10 del apartado 4.2 del protocolo, que exigen efecto incremental, naturaleza SEC y ausencia de doble contabilización. Es la convención con más consecuencias: se informa de cada caso límite.
- No se usan reglas de conversión de tipos ni estimaciones propias.
- **No se han buscado estimaciones E1–E3.** Es el paso 5 del protocolo.

## 7. Financiación

Solo cuenta la que el programa **asocia a esa medida**. Un compromiso general de financiar el gasto se ficha aparte y no se reparte entre las demás. `identificada` exige fuente concreta y cuantificada; nombrarla sin cifra es `declarada_sin_cuantificar`.

## 8. Duración y calendario

- `temporal`: el texto fija el final, un número de años o una dotación cerrada.
- `permanente`: compromiso específico que cambia una ley, la Constitución o un impuesto, sin fecha final. Convención sobre el apartado 6 del protocolo.
- En el resto, `tipo` queda en `null` y la persistencia en `no_determinada`.
- Solo se anotan años y plazos escritos. Que un programa hable de «la legislatura» no limita la medida al mandato.

## 9. Medidas comunes

Misma acción sobre el mismo objeto, justificada en [`equivalencias_v1.json`](../equivalencias_v1.json). Las diferencias de diseño se dicen en la justificación. Coincidir en el tema, o actuar en sentido contrario sobre el mismo objeto, no es medida común.
