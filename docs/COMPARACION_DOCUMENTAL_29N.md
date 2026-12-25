# Comparación documental de los programas del 29-N de 2026

Fecha: 29-11-2026; revisado el 24-12-2026. **Extracción completa; segunda revisión hecha, no independiente** ([nota](revisiones/fichas_2026-12-24.md)). Compara textos. No simula, no calcula efectos, no consulta resultados electorales y no declara ganador.

Detalle: [fichas PSOE](../politicas/perfiles/psoe.json) · [fichas PP](../politicas/perfiles/pp.json) · [tabla completa](../politicas/comparacion_documental_v1/tabla.csv) · [anexo de cobertura](../politicas/comparacion_documental_v1/cobertura.md) · [requieren ampliar el motor](../politicas/comparacion_documental_v1/requieren_ampliar_motor.csv) · [inventario de todos los puntos](../politicas/extraccion_v1/inventario.csv) · [criterios](../politicas/extraccion_v1/CRITERIOS.md)

## 1. Resultado principal

**Con las reglas del protocolo 1.1, ninguna medida de ninguno de los dos programas se puede introducir hoy en el motor.** Los paquetes central y de sensibilidad quedan vacíos para ambos. Ejecutarlos daría dos economías idénticas: una diferencia nula por construcción, que **no** significa que los programas tengan efectos iguales o nulos.

| | PSOE | PP |
|---|---:|---:|
| Puntos numerados | 500 | 249 |
| de ellos, no publicados | 0 | 8 |
| de ellos, fuera de las áreas | 192 | 101 |
| Fichas | 307 | 169 |
| Promesas cuantificables (C2) | 0 | 0 |
| Promesas sin cuantificar (C3) | 301 | 167 |
| Declaraciones generales (C4) | 6 | 2 |
| Representadas o parciales | 0 | 0 |
| Con palanca identificada, sin cifra utilizable | 74 | 54 |
| Palanca indeterminada (gasto mixto o impuesto sin identificar) | 68 | 40 |
| Requieren ampliar el motor | 159 | 73 |
| Con algún coste del partido registrado (E4) | 7 | 0 |
| Con financiación identificada | 1 | 0 |
| Con financiación nombrada sin cifra utilizable | 8 | 4 |

- **Los recuentos no miden importancia, ambición, coste ni calidad.** Dependen de la extensión y redacción de cada programa y de cómo se dividen los puntos.
- **Sin cifra utilizable no es lo mismo que sin cifra.** Hay cifras en los dos textos (tipos, importes, plazas, plazos), guardadas en `magnitud`. No bastan para calcular un efecto estático incremental.
- **El PP no publica ocho medidas** (puntos 83, 109, 132, 164, 167, 173, 200 y 210): solo anuncia que las dará a conocer en la campaña. No se ha deducido su contenido. Además, advierte de que su documento no pretende recoger todas las acciones de un Gobierno.

## 2. Diferencias principales

Selección temática de quien redacta, no ordenada por importancia. «PP 145» remite a la ficha `pp-145`. Que un programa no mencione algo **no indica que se oponga**.

### Fiscalidad

| | Qué figura |
|---|---|
| PSOE | Tipo máximo del 35 % en las rentas del capital más altas (130); mínimo por descendiente convertido en crédito reembolsable (134a); deducción de IRPF ligada a la subida de precios (88); mayor tributación de cotizadas según su ratio salarial (133); tasa de transacciones financieras del 0,2 % al 0,4 % (135); gravámenes sobre solares, viviendas de grandes propietarios, pernoctaciones turísticas, viajes de lujo y grandes tecnológicas (53, 70, 73, 132, 131). No hay ficha que cambie el IVA |
| PP | Subir mínimos y bajar el IRPF de rentas medias y bajas, deflactarlo y reducirlo a jóvenes (177a, 178, 179); varias deducciones (114b, 155, 156a, 225); IVA del 0 % temporal en alimentos básicos, 4 % en primera vivienda de menores de 40 años y en rehabilitación, y exención para autónomos por debajo de 85.000 euros (180, 153a, 148a, 171a); libertad de amortización (181); suprimir el impuesto del 7 % a la producción eléctrica (229a) |
| Coinciden | Que las subidas del SMI no generen IRPF, deducción a inquilinos, ventaja a arrendadores que contengan el alquiler y más incentivo a la I+D+i |

Ninguno publica la recaudación de sus cambios de IRPF, IVA o Sociedades. El protocolo prohíbe convertir un tipo en recaudación sin una estimación.

### Gasto, inversión y cuentas públicas

| | Qué figura |
|---|---|
| PSOE | Plan fiscal con senda de gasto en 2027 (125); sistema de financiación autonómica con 21.000 millones adicionales (229) y asunción de 83.000 millones de deuda autonómica (231); unos 19.000 millones en la red ferroviaria en 2026-2030, ligados a convenios firmados (23); 1.629 millones en firmes (32); Fondo España Crece, que «movilizará» 120.000 millones (prosa) |
| PP | Auditoría y revisión anual del gasto, y ningún gasto nuevo sin financiación (1, 4, 5); nuevo modelo autonómico con fondo de nivelación y reestructuración de la deuda autonómica (100, 102); plan de más de 300.000 millones en 15 años **junto con el sector privado** (117), con hasta 40.000 millones para agua hasta 2030 (126) |
| Coinciden | Reducir deuda y déficit (sin instrumento), priorizar la conservación y actuar en ferrocarril, carreteras, puertos, regadíos y red eléctrica |

Las cifras de infraestructuras **no son comparables ni sumables**: tienen plazos, perímetros y fuentes de fondos distintos.

### Pensiones, empleo y salarios

| | Qué figura |
|---|---|
| PSOE | Blindaje constitucional de las pensiones y su IPC (100); un año de cotización por hijo (101); orfandad del 20 % al 30 % (106); acelerar la cuota de solidaridad (98c); jornada de 37,5 horas, reforma del despido y ley de negociación colectiva (108, 110, 121); SMI por ley por encima del 60 % del salario medio (87) |
| PP | Caja única por ley (18); incentivos en IRPF a la jubilación activa (108b); rebajas de cotizaciones a autónomos, primeras contrataciones y empresas con plantillas estables (170, 171b, 174); cheque de formación (169); bancos de horas (162). Sin fichas en el área de salarios y salario mínimo; el SMI aparece respecto del IRPF (177b) |
| Coinciden | Revalorizar las pensiones con el IPC |

### Vivienda

| | Qué figura |
|---|---|
| PSOE | Movilizar cada año un 1 % del PIB, entre administraciones e ICO (38); parque estatal de 100.000 viviendas (42); más de 25.000 millones en avales y préstamos (55); contratos de alquiler más largos y congelación temporal de rentas sobre el índice (61, 62); limitar compras especulativas (71, 78) |
| PP | Un millón de viviendas con suelo público y privado (144a); derogar la Ley de Vivienda, las zonas tensionadas y el índice (145); aval de hasta el 20 % a menores de 40 años (154); cuenta de ahorro con deducción (155); ley para recuperar viviendas ocupadas en 48 horas (157) |
| Coinciden | Nueva ley de suelo, movilizar suelo, vivienda industrializada y financiación con el ICO |

En alquiler van en sentido contrario. El PSOE menciona el desalojo en 48 horas en una introducción, como objetivo y sin instrumento (`psoe-p100`): no se cuenta como medida común.

### Energía

| | Qué figura |
|---|---|
| PSOE | Mantener el cierre nuclear hasta 2035 (240); 81 % de generación renovable en 2030 (234) |
| PP | Eliminar el calendario de cierre de cinco centrales y tramitar su continuidad (228); revisar los ritmos de la descarbonización por sectores (232) |
| Coinciden | Ampliar la red eléctrica y unificar los bonos eléctrico y térmico |

### Sanidad, educación, protección social, familia y defensa

| | Qué figura |
|---|---|
| PSOE | Financiación sanitaria en torno al 7 % del PIB (136); salud bucodental (137); universalizar 0-3 (157); nuevo modelo de becas y gratuidad del primer curso de grado (176-179); prestación universal por crianza (192) y cuenta de 1.000 euros por nacimiento (193) |
| PP | Al menos 4.500 médicos más de atención primaria (220a); 0-3 gratuito con la mitad del coste a cargo del Estado (163); sustituir la LOMLOE, garantizar conciertos con demanda y PAU común (209, 212, 95); aportación estatal del 50 % a dependencia (114a); prioridad en ayudas según arraigo (98); refundir las deducciones familiares en una reembolsable (158); ley de programación de la defensa y más efectivos y retribuciones militares (52, 53) |
| Coinciden | 0-3 (con distinto diseño), listas de espera, salud mental, paliativos, plazas de FP, dependencia, permisos por nacimiento, modernización militar y defensa europea |

**Ninguno de los dos fija una cifra de gasto en defensa en las fichas extraídas.** Hay 42 grupos de medidas comunes (43 fichas del PSOE y 45 del PP), cada uno justificado en [`equivalencias_v1.json`](../politicas/equivalencias_v1.json). El resto figura como «sin equivalente identificado».

## 3. Qué puede representar el motor 0.8.3

| Grupo | PSOE | PP | Qué haría falta |
|---|---:|---:|---|
| Representable hoy | 0 | 0 | — |
| Parcialmente representable | 0 | 0 | — |
| Palanca identificada | 74 | 54 | Una cifra utilizable |
| Palanca indeterminada | 68 | 40 | Desglose y cifra; puede que además una palanca nueva |
| Requiere ampliar el modelo | 159 | 73 | Palanca, cifra y mecanismo documentado |

Con palanca identificada (la lista completa está en el [anexo](../politicas/comparacion_documental_v1/cobertura.md), apartado 8):

- **`iva`:** PP 148a, 153a, 171a, 180.
- **`irpf`:** 7 fichas del PSOE y 15 del PP.
- **`is`:** PSOE 8b y 133; PP 181 y 189a.
- **`g` e `ig`:** sobre todo plantillas, sanidad, educación e infraestructuras.

Bloques que faltan (fichas PSOE / PP): transferencias y prestaciones (32 / 8), regulación laboral (26 / 7), regulación sin variable presupuestaria (23 / 16), vivienda (23 / 7), energía (10 / 6), operaciones financieras (10 / 5), financiación entre administraciones (5 / 7), pensiones (8 / 4), cotizaciones (3 / 6), otros impuestos (7 / 2), actuación internacional (4 / 1), marco fiscal (2 / 4) y salarios (3 / 0).

En **pensiones y cotizaciones** el motor ya tiene módulos, pero comunes a las dos economías: lo que falta es que puedan diferir por país y modelar cada reforma. No todo lo que falta admite una ampliación fiable: en parte de la regulación puede no haber evidencia para un mecanismo.

## 4. Bloqueos técnicos

1. **Paquetes vacíos.** No hay nada que simular.
2. **No se han buscado costes E1-E3** (paso 5 del protocolo). Esta extracción solo recoge lo que dicen los programas. No se sabe cuántas medidas tienen estimación utilizable. Una cifra E3 solo serviría como sensibilidad.
3. **Cambios de impuestos sin recaudación estimada.** Son las fichas de `iva`, `irpf` e `is`.
4. **Gasto sin adicionalidad o sin naturaleza económica.** Hay importes de los que no se sabe si son nuevos, ni si son consumo, inversión o transferencia.
5. **Faltan palancas** para 159 fichas del PSOE y 73 del PP; no existen bloques de vivienda ni de energía.
6. **La conversión de importes fijos** al PIB propio está especificada, no implementada.
7. **Cobertura.** El apartado 8 del protocolo declara no concluyente por cobertura un indicador si alguna medida excluida de cualquiera de los dos tiene un canal plausible o desconocido hacia él. Con tantas exclusiones es previsible que, incluso consiguiendo algunos costes, solo se puedan describir **subpaquetes**. La matriz de canales, que lo determina, no está hecha.
8. **Pasos previos pendientes:** informe de cobertura con la matriz de canales, balances de financiación, congelación de la batería y base común legislada (identificada, sin cuantificar ni aplicar).

## 5. Casos límite

La convención con más consecuencias es exigir que una cifra se identifique como **gasto adicional** y de naturaleza económica inequívoca ([criterios](../politicas/extraccion_v1/CRITERIOS.md), apartado 6).

| Ficha | Cifra | Por qué queda fuera |
|---|---|---|
| `psoe-032` | 1.629 millones en firmes, cuatro años | El texto la llama inversión, pero no dice si es adicional a la conservación ordinaria. **Es el caso más discutible:** una lectura más amplia podría llevarla al paquete de sensibilidad |
| `psoe-023` | Unos 19.000 millones, 2026-2030 | Convenios ya firmados, incluye 2026 y mezcla conservación e inversión |
| `psoe-388` | 500 millones | Gasto sin desglose ni adicionalidad declarada |
| `psoe-056` | Más de 4.700 millones | Plan Social del Clima, sin reparto anual ni naturaleza |
| `psoe-229` | 21.000 millones «adicionales» | Transferencia entre administraciones |
| `pp-117`, `pp-126` | Más de 300.000 y hasta 40.000 millones | Importes movilizados que incluyen, o pueden incluir, sector privado, sin desglose público |

## 6. Cómo se ha extraído y qué fiabilidad tiene

- **Lectura:** el texto de los dos PDF completos, dos veces (29-11 y 24-12). Se revisaron en imagen las 2 páginas sin texto del PSOE y las 13 del PP: fotos, fondos, portadillas o páginas en blanco, sin propuestas. También las páginas del PSOE con la numeración descolocada y cuatro páginas del PP con huecos de medidas no publicadas. En las demás páginas no se ha comprobado visualmente si hay texto dentro de imágenes.
- **Cobertura:** cada número tiene destino (ficha, fuera de áreas, repetición o no publicado). El programa falla si falta uno.
- **Citas:** se cortan del PDF y se comprueban contra su página. Algunas continúan en la siguiente; `pagina_pdf` indica dónde empiezan. En el PSOE, la página del PDF suele ser una menos que la impresa. El orden del texto y la asignación de números dependen de `pdftotext`.
- **Juicios:** área, concreción, palanca, inclusión, división y medidas comunes son decisiones de quien codifica. Las convenciones se fijaron **después de leer ambos programas**.
- **Simetría:** en la revisión se igualaron dos pares codificados de forma distinta (`pp-093` con `psoe-148`; `psoe-264` con `pp-199`) y se dividió `psoe-214`. Quedan divididos 21 puntos del PP y 8 del PSOE. Los puntos del PP son más largos, pero la diferencia puede reflejar también un criterio desigual: **debe comprobarse**.
- **Segunda revisión:** hecha el 24-12-2026 por el mismo codificador, así que **no es independiente**: puede repetir los mismos errores de juicio. Añadió 6 fichas que faltaban (PSOE 96, 97, 376, 435 y 487; PP 131), ninguna con palanca que cambie un paquete. Ver la [nota de revisión](revisiones/fichas_2026-12-24.md).
