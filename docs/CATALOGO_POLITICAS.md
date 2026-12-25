# Catálogo de políticas

Generado desde `politicas/catalogo_v1.json` (motor 0.10.0, motor_parametros_v1). No editar a mano.

Los coeficientes citados son hipótesis salvo que se indique otra cosa. «No definido» no significa cero. Ningún valor pertenece a un partido.

## Disponibilidad

- **Simulable:** instrumento del motor, distinto por país y por año (2027–2046).
- **Parcial:** el motor responde, pero no como palanca por país y año.
- **Requiere desarrollo:** no hay mecanismo de política.

| Área | Medida | Disponibilidad | Por país y año |
|---|---|---|---|
| IVA | Recaudación ex ante del IVA | Simulable | Sí |
| IRPF | Recaudación ex ante del IRPF | Simulable | Sí |
| Impuesto de sociedades | Recaudación ex ante de Sociedades | Simulable | Sí |
| Cotizaciones | Cuotas de trabajadores y autónomos | Simulable | Sí |
| Cotizaciones | Cuotas a cargo de los empleadores privados | Simulable | Sí |
| Cotizaciones | MEI, cuota de solidaridad y tope máximo legislados | Parcial | No |
| Inversión pública | Inversión pública | Simulable | Sí |
| Gasto público | Consumo público | Simulable | Sí |
| Gasto público | Transferencia extraordinaria a hogares | Parcial | No |
| Pensiones | Revalorización de las pensiones | Parcial | No |
| Pensiones | Edad efectiva de jubilación | Parcial | No |
| Pensiones | Cálculo y cuantías (base reguladora, mínimas, máxima, no contributivas) | Requiere desarrollo | No |
| Salarios y salario mínimo | Salario mínimo interprofesional | Requiere desarrollo | No |
| Políticas de empleo | Políticas activas, jornada y regulación laboral | Requiere desarrollo | No |
| Vivienda | Vivienda | Requiere desarrollo | No |
| Energía | Política energética | Requiere desarrollo | No |
| Defensa | Gasto en defensa | Requiere desarrollo | No |
| Otros impuestos y fiscalidad | Otros impuestos, tasas y gestión tributaria | Requiere desarrollo | No |
| Sanidad | Sanidad | Requiere desarrollo | No |
| Educación | Educación | Requiere desarrollo | No |
| Protección social | Protección social y dependencia | Requiere desarrollo | No |
| Demografía y familia | Demografía y familia | Requiere desarrollo | No |

## Fichas

### Recaudación ex ante del IVA

IVA · **Simulable** · `iva`

- **Variable:** z_iva
- **Unidad:** pp del PIB sin cuña de IVA; positivo = subir
- **Referencia:** 0 pp (statu quo 2025). Recaudación 2025: 6,77 % del PIB
- **Rango permitido:** -2 a 2
- **Mecanismo:** Cuña sobre precios de consumo (traslado chi = 0,7), que cambia renta real y consumo. La parte no trasladada reduce el excedente: renta de hogares propietarios, beneficio retenido (inversión) y recaudación de Sociedades.
- **Coste fiscal:** Ingreso ex ante = +z × PIB sin cuña. El ex post incluye la respuesta de las bases y la pérdida de Sociedades.
- **Retardo:** t: 100 %
- **Efectos secundarios modelados:** Segunda ronda por salarios indexados y precios interiores; Con bloque de pensiones: la revalorización sigue la inflación de t-1, así que una subida de IVA eleva el gasto en pensiones al año siguiente; El resto de prestaciones no se indexa al consumo y pierde valor real
- **Evidencia:** H: mecanismo económico habitual con magnitud hipotética; sin revisión de literatura en el repositorio
- **No modelado:** Tipos legales, reducidos y exenciones (no hay conversión de tipo a pp); Composición del consumo y distribución; Fraude y anticipación

### Recaudación ex ante del IRPF

IRPF · **Simulable** · `irpf`

- **Variable:** z_irpf
- **Unidad:** pp del PIB sin cuña de IVA; positivo = subir
- **Referencia:** 0 pp (statu quo 2025). Recaudación 2025: 9,55 % del PIB
- **Rango permitido:** -3 a 3
- **Mecanismo:** Renta disponible y consumo; oferta de trabajo (eps_l = 0,1) con un año de retardo.
- **Coste fiscal:** Ingreso ex ante = +z × PIB sin cuña. Lo pagan íntegramente los hogares.
- **Retardo:** t: 100 % (oferta de trabajo: t+1)
- **Efectos secundarios modelados:** Población activa, empleo y potencial; Importaciones a través del consumo
- **Evidencia:** H: mecanismo económico habitual con magnitud hipotética; sin revisión de literatura en el repositorio
- **No modelado:** Tarifa, mínimos, deducciones, deflactación y progresividad; Distribución de la renta; Tramo autonómico; Respuesta de las horas trabajadas y por tipo de contribuyente

### Recaudación ex ante de Sociedades

Impuesto de sociedades · **Simulable** · `sociedades`

- **Variable:** z_is
- **Unidad:** pp del PIB sin cuña de IVA; positivo = subir
- **Referencia:** 0 pp (statu quo 2025). Recaudación 2025: 3,17 % del PIB
- **Rango permitido:** -1,5 a 1,5
- **Mecanismo:** Inversión privada ante el cambio de la medida (iota_cit = 1,5) y capital; reparto de la carga entre hogares propietarios y empresas.
- **Coste fiscal:** Ingreso ex ante = +z × PIB sin cuña.
- **Retardo:** t: 50 %; t+1: 50 %
- **Efectos secundarios modelados:** Capital privado y potencial en años posteriores; Renta y consumo de hogares propietarios
- **Evidencia:** H: mecanismo económico habitual con magnitud hipotética; sin revisión de literatura en el repositorio
- **No modelado:** Tipos, deducciones y tamaño de empresa; Traslado de beneficios y localización de la inversión; Traslado a salarios o precios

### Cuotas de trabajadores y autónomos

Cotizaciones · **Simulable** · `cot_trab`

- **Variable:** z_cot_trab
- **Unidad:** pp del PIB sin cuña de IVA; positivo = subir
- **Referencia:** 0 pp (lo legislado en el escenario)
- **Rango permitido:** -2 a 2
- **Mecanismo:** Renta disponible y consumo; oferta de trabajo como el IRPF.
- **Coste fiscal:** Ingreso ex ante = +z × PIB sin cuña. Lo pagan los hogares.
- **Retardo:** t: 100 % (oferta de trabajo: t+1)
- **Efectos secundarios modelados:** Población activa, empleo y potencial
- **Evidencia:** H: incidencia y magnitudes hipotéticas; docs/DISENO_COTIZACIONES.md
- **No modelado:** Tipos, topes, bases, bonificaciones y colectivos; Cambios de base reguladora y de pensiones futuras; Canal de coste laboral sobre salarios, precios y empleo; Deducción de las cuotas en la base del IRPF

### Cuotas a cargo de los empleadores privados

Cotizaciones · **Simulable** · `cot_emp`

- **Variable:** z_cot_emp
- **Unidad:** pp del PIB sin cuña de IVA; positivo = subir
- **Referencia:** 0 pp (lo legislado en el escenario)
- **Rango permitido:** -2 a 2
- **Mecanismo:** Según rho_emp: la parte que soporta el trabajador actúa como cot_trab; la otra reduce el excedente y la inversión.
- **Coste fiscal:** Ingreso ex ante = +z × PIB sin cuña, neto de lo que las administraciones se pagan a sí mismas.
- **Retardo:** t: 100 % (oferta de trabajo: t+1)
- **Efectos secundarios modelados:** Inversión privada e impuesto de sociedades; Población activa si la soporta el trabajador
- **Evidencia:** H: incidencia y magnitudes hipotéticas; docs/DISENO_COTIZACIONES.md
- **No modelado:** Tipos, topes, bases, bonificaciones y colectivos; Cambios de base reguladora y de pensiones futuras; Canal de coste laboral sobre salarios, precios y empleo; Deducción de las cuotas en la base del IRPF

### MEI, cuota de solidaridad y tope máximo legislados

Cotizaciones · **Parcial** · `cot_medidas_pensiones`

- **Variable:** contribution_block.measures
- **Unidad:** lista de medidas activas (sin cambiar sus parámetros)
- **Referencia:** Las tres activas (normas consultadas el 28-11-2026)
- **Rango permitido:** mei; solidaridad; base_maxima
- **Mecanismo:** Solo el incremento sobre las reglas de 2025. Reduce la renta disponible de los hogares; no cambia directamente salarios, empleo ni precios.
- **Coste fiscal:** Lo calcula el módulo con bases estimadas (AEAT); la cuota patronal pública es una cota superior.
- **Retardo:** Calendario legal desde 2026
- **Efectos secundarios modelados:** Consumo; Gasto de las AAPP como empleadoras; Derechos de pensión por el tope (cota superior)
- **Evidencia:** Parámetros legales del BOE; bases estimadas e incidencia supuesta
- **No modelado:** Parámetros alternativos: los legales no se modifican desde un escenario; Año de activación: rige desde 2026; Diferencia entre países: está en el entorno compartido; Subida condicional del MEI y dos cotizaciones sin cuantificar

### Inversión pública

Inversión pública · **Simulable** · `inversion_publica`

- **Variable:** z_ig
- **Unidad:** pp del PIB potencial (volumen)
- **Referencia:** 0 pp. Inversión pública 2025: 3,00 % del potencial
- **Rango permitido:** -1,5 a 2
- **Mecanismo:** Demanda e importaciones; capital público que eleva el potencial (alpha_g = 0,05).
- **Coste fiscal:** Gasto ex ante = +z × potencial.
- **Retardo:** Gasto: t 40 %, t+1 40 %, t+2 20 %. El capital actúa sobre el potencial 2 años después
- **Efectos secundarios modelados:** Importaciones; Deuda e intereses
- **Evidencia:** H: mecanismo económico habitual con magnitud hipotética; sin revisión de literatura en el repositorio
- **No modelado:** Tipo de proyecto, calidad y capacidad de ejecución; Fondos europeos y financiación; Efecto distinto por sector (vivienda, energía, defensa)

### Consumo público

Gasto público · **Simulable** · `consumo_publico`

- **Variable:** z_g
- **Unidad:** pp del PIB potencial (volumen)
- **Referencia:** 0 pp. Consumo público 2025: 19,20 % del potencial
- **Rango permitido:** -2 a 2
- **Mecanismo:** Demanda agregada, con contenido importado propio (import_rel_g = 0,3).
- **Coste fiscal:** Gasto ex ante = +z × potencial.
- **Retardo:** t: 80 %; t+1: 20 %
- **Efectos secundarios modelados:** Empleo solo a través del PIB (Okun); Precios por la brecha; Deuda e intereses
- **Evidencia:** H: mecanismo económico habitual con magnitud hipotética; sin revisión de literatura en el repositorio
- **No modelado:** Composición: sanidad, educación, dependencia o defensa; Empleo público directo; Calidad de los servicios y efecto sobre la productividad: solo tiene efecto de demanda

### Transferencia extraordinaria a hogares

Gasto público · **Parcial** · `transferencia_extraordinaria`

- **Variable:** extraordinary_spending_pct_gdp
- **Unidad:** % del PIB sin cuña de IVA
- **Referencia:** 0
- **Rango permitido:** No definido
- **Mecanismo:** Renta disponible de los hogares y consumo.
- **Coste fiscal:** Gasto = valor × PIB sin cuña.
- **Retardo:** Mismo año
- **Efectos secundarios modelados:** Deuda e intereses
- **Evidencia:** H: mecanismo económico habitual con magnitud hipotética; sin revisión de literatura en el repositorio
- **No modelado:** Es una exógena del entorno compartido: no puede diferir entre países; Sin rango declarado; Destinatarios; Subvenciones y demás transferencias no tienen instrumento

### Revalorización de las pensiones

Pensiones · **Parcial** · `pensiones_revalorizacion`

- **Variable:** pension_block.revaluation (extra_pp, fixed_pct, floor_pct)
- **Unidad:** pp sobre la inflación de t-1, o % anual
- **Referencia:** extra_pp = 0; floor_pct = 0 (supuesto: inflación de consumo de t-1)
- **Rango permitido:** No definido
- **Mecanismo:** Pensión media, gasto, renta disponible y consumo.
- **Coste fiscal:** Lo calcula el módulo de pensiones.
- **Retardo:** Un año respecto de la inflación; la regla rige desde 2026
- **Efectos secundarios modelados:** Base del IRPF; Deuda e intereses
- **Evidencia:** Cálculo sobre datos oficiales de 2025; la regla futura es un supuesto
- **No modelado:** Año de inicio: hoy afecta también al año puente 2026; Diferencia entre países: está en el entorno compartido; Sin rango declarado; Efecto de las cuantías mínimas y máxima

### Edad efectiva de jubilación

Pensiones · **Parcial** · `pensiones_edad_efectiva`

- **Variable:** pension_block.retirement_age (shift_years, start_year, end_year)
- **Unidad:** años, con rampa lineal
- **Referencia:** 0 años
- **Rango permitido:** -3 a 3
- **Mecanismo:** Cobertura de jubilación y actividad de 60-74 años; empleo e ingresos.
- **Coste fiscal:** Lo calcula el módulo. El efecto sobre la pensión inicial es un rango, no una estimación.
- **Retardo:** Rampa desde start_year (2027 o posterior)
- **Efectos secundarios modelados:** PIB potencial y cotizaciones
- **Evidencia:** Supuesto de comportamiento; no es una medida legal
- **No modelado:** Relación entre edad legal y edad efectiva; Quién se retrasa, coeficientes reductores y pensión máxima; Diferencia entre países: está en el entorno compartido

### Cálculo y cuantías (base reguladora, mínimas, máxima, no contributivas)

Pensiones · **Requiere desarrollo** · `pensiones_calculo`

- **Variable:** No definido
- **Unidad:** No definido
- **Referencia:** No definido
- **Rango permitido:** No definido
- **Mecanismo:** Sin mecanismo de política. Las variantes de pensión inicial son hipótesis de mecanismo, no políticas.
- **Coste fiscal:** No definido
- **Retardo:** No definido
- **Efectos secundarios modelados:** Ninguno en el modelo
- **Evidencia:** Sin mecanismo en el motor
- **No modelado:** Reforma de la base reguladora; Cuantías mínimas y máxima; Complementos; Reacción fiscal

### Salario mínimo interprofesional

Salarios y salario mínimo · **Requiere desarrollo** · `salario_minimo`

- **Variable:** No definido
- **Unidad:** EUR al mes
- **Referencia:** No definido
- **Rango permitido:** No definido
- **Mecanismo:** Ninguno.
- **Coste fiscal:** No definido
- **Retardo:** No definido
- **Efectos secundarios modelados:** Ninguno en el modelo
- **Evidencia:** Sin mecanismo en el motor
- **No modelado:** Distribución salarial con respuesta de empleo, precios y bases; Revisión de la evidencia sobre sus efectos

### Políticas activas, jornada y regulación laboral

Políticas de empleo · **Requiere desarrollo** · `empleo`

- **Variable:** No definido
- **Unidad:** No definido
- **Referencia:** No definido
- **Rango permitido:** No definido
- **Mecanismo:** Ninguno. Actividad y horas son supuestos del entorno; traducir una política a ellos exigiría una elasticidad sin respaldo.
- **Coste fiscal:** No definido
- **Retardo:** No definido
- **Efectos secundarios modelados:** Ninguno en el modelo
- **Evidencia:** Sin mecanismo en el motor
- **No modelado:** Intermediación y formación; Reducción de jornada; Contratación y despido; Migración y actividad como decisiones públicas

### Vivienda

Vivienda · **Requiere desarrollo** · `vivienda`

- **Variable:** No definido
- **Unidad:** No definido
- **Referencia:** No definido
- **Rango permitido:** No definido
- **Mecanismo:** Ninguno: bloque excluido.
- **Coste fiscal:** No definido
- **Retardo:** No definido
- **Efectos secundarios modelados:** Ninguno en el modelo
- **Evidencia:** Sin mecanismo en el motor
- **No modelado:** Stock, construcción, precios, alquiler y suelo; Datos del bloque; Regulación y vivienda pública

### Política energética

Energía · **Requiere desarrollo** · `energia`

- **Variable:** No definido
- **Unidad:** No definido
- **Referencia:** No definido
- **Rango permitido:** No definido
- **Mecanismo:** Sin mecanismo de política. Hay un shock de precio de la energía, común a todos los países.
- **Coste fiscal:** No definido
- **Retardo:** No definido
- **Efectos secundarios modelados:** Ninguno en el modelo
- **Evidencia:** Sin mecanismo en el motor
- **No modelado:** Mix de generación, redes, dependencia y emisiones; Impuestos, topes y subvenciones a la energía; Inversión sectorial

### Gasto en defensa

Defensa · **Requiere desarrollo** · `defensa`

- **Variable:** No definido
- **Unidad:** % del PIB
- **Referencia:** No definido
- **Rango permitido:** No definido
- **Mecanismo:** Sin instrumento propio. Solo cabría dentro de los agregados de consumo o inversión pública, como cualquier otro gasto.
- **Coste fiscal:** No definido
- **Retardo:** No definido
- **Efectos secundarios modelados:** Ninguno en el modelo
- **Evidencia:** Sin mecanismo en el motor
- **No modelado:** Composición del gasto y contenido importado; Compromisos internacionales; Industria de defensa y productividad

### Otros impuestos, tasas y gestión tributaria

Otros impuestos y fiscalidad · **Requiere desarrollo** · `otros_impuestos`

- **Variable:** No definido
- **Unidad:** No definido
- **Referencia:** No definido
- **Rango permitido:** No definido
- **Mecanismo:** Sin instrumento. IVA, IRPF y Sociedades tienen área propia; el resto de ingresos sigue la actividad con reglas fijas.
- **Coste fiscal:** No definido
- **Retardo:** No definido
- **Efectos secundarios modelados:** Ninguno en el modelo
- **Evidencia:** Sin mecanismo en el motor
- **No modelado:** Impuestos especiales, patrimonio, sucesiones, sectoriales y ambientales; Lucha contra el fraude; Simplificación y gestión

### Sanidad

Sanidad · **Requiere desarrollo** · `sanidad`

- **Variable:** No definido
- **Unidad:** No definido
- **Referencia:** No definido
- **Rango permitido:** No definido
- **Mecanismo:** Sin mecanismo sanitario. Un gasto con coste y naturaleza contable documentados cabe en consumo o inversión pública, solo como agregado.
- **Coste fiscal:** No definido
- **Retardo:** No definido
- **Efectos secundarios modelados:** Ninguno en el modelo
- **Evidencia:** Sin mecanismo en el motor
- **No modelado:** Capacidad, calidad, listas de espera y resultados en salud; Gasto por envejecimiento; Competencias autonómicas

### Educación

Educación · **Requiere desarrollo** · `educacion`

- **Variable:** No definido
- **Unidad:** No definido
- **Referencia:** No definido
- **Rango permitido:** No definido
- **Mecanismo:** Sin mecanismo educativo. Un gasto con coste y naturaleza contable documentados cabe en consumo o inversión pública, solo como agregado.
- **Coste fiscal:** No definido
- **Retardo:** No definido
- **Efectos secundarios modelados:** Ninguno en el modelo
- **Evidencia:** Sin mecanismo en el motor
- **No modelado:** Capital humano y productividad; Abandono, aprendizaje y formación; Competencias autonómicas

### Protección social y dependencia

Protección social · **Requiere desarrollo** · `proteccion_social`

- **Variable:** No definido
- **Unidad:** No definido
- **Referencia:** No definido
- **Rango permitido:** No definido
- **Mecanismo:** Sin instrumento de transferencias por país. Las prestaciones no pensionarias siguen reglas agregadas comunes.
- **Coste fiscal:** No definido
- **Retardo:** No definido
- **Efectos secundarios modelados:** Ninguno en el modelo
- **Evidencia:** Sin mecanismo en el motor
- **No modelado:** Prestaciones, subsidios y rentas mínimas; Dependencia y cuidados; Distribución y pobreza

### Demografía y familia

Demografía y familia · **Requiere desarrollo** · `demografia_familia`

- **Variable:** No definido
- **Unidad:** No definido
- **Referencia:** No definido
- **Rango permitido:** No definido
- **Mecanismo:** Sin mecanismo de política. La población es una proyección oficial común y la actividad un supuesto compartido.
- **Coste fiscal:** No definido
- **Retardo:** No definido
- **Efectos secundarios modelados:** Ninguno en el modelo
- **Evidencia:** Sin mecanismo en el motor
- **No modelado:** Natalidad, migración y hogares; Ayudas a familias; Conciliación y participación laboral
