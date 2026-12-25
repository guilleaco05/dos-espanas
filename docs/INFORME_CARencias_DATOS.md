# Informe de carencias de datos P0.1

> **Aviso (24-12-2026): documento histórico.** Varios bloques que lista como carencias ya tienen datos: sector exterior, demografía, pensiones, cohortes, ingresos legislados y PIB nominal.

**Corte:** 27-11-2026 · **Estado:** no existe aún un baseline de 01-01-2027. Este informe no propone valores de sustitución.

## Carencias bloqueantes (P0)

| Carencia | Por qué bloquea | Recurso o acción requerida | Estado |
|---|---|---|---|
| Ficheros originales de CNA/CNTR | Sin ellos no se puede reproducir PIB, demanda, inversión, comercio, empleo/hora y deflactores. | Exportar tablas detalladas INE de un mismo vintage, con metodología. | Localizado, no descargado. |
| Serie EPA homogénea | Activos, empleo, paro y juventud requieren tratar base poblacional y clasificación CNAE. | Descargar tablas nacionales vigentes y documentación de enlace 2000-2026. | Localizado, no descargado. |
| Cierre fiscal completo S.13 | Los recursos, empleos, saldo, intereses y deuda deben conciliarse por subsector. | IGAE anual/trimestral + BdE/Eurostat PDE + ajustes stock-flujo. | Parcialmente localizado; tablas faltantes. |
| Deuda nominal y perfil financiero | Una ratio deuda/PIB no permite generar el stock inicial ni intereses. | Catálogo BdE, deuda PDE nominal, vencimientos y coste efectivo. | Recurso BdE localizado; series no identificadas. |
| Stock residencial y flujos físicos | IPV/IPVA no bastan para modelar oferta ni acceso. | Serie oficial de parque, visados, iniciadas, terminadas, demolición y transacciones. | Portal localizado; tabla concreta pendiente. |
| Nivel de alquiler, precio y esfuerzo | Los índices de variación no generan una relación precio/renta. | Nivel oficial compatible de renta y precio/alquiler, más metodología. | Pendiente. |
| Stock de capital y depreciación | Necesario para productividad e inversión dinámica. | Serie oficial de capital productivo/residencial comparable. | Pendiente. |
| Renta, Gini y microsimulación | ECV agregada no permite proyectar efectos distributivos de impuestos/transferencias. | Tablas y, si se autoriza, microdatos/entorno de uso con licencia. | Pendiente de decisión y acceso. |
| Datos raw y hashes | Sin originales no hay reproducción de descarga ni control de revisiones. | Restablecer conectividad de descarga y ejecutar protocolo de `data/raw/README.md`. | Bloqueado técnicamente. |

## Carencias importantes (P1)

| Área | Carencia | Precaución metodológica |
|---|---|---|
| Salarios | Salario mediano, distribución, masa salarial y puente entre EPA, ETCL y CNTR. | Coste laboral no es salario neto ni renta disponible. |
| Tributación | Bases y tipos por figura, cotizaciones y gasto tributario vinculables a SEC. | AEAT de caja no debe sumarse a recursos S.13. |
| Servicios sanitarios | Personal, actividad, atención primaria, resultados y series de listas homogéneas. | Las listas dependen de datos CCAA y criterios de cómputo. |
| Educación | Personal universitario, ratios, resultados y series comparables de gasto por nivel. | Distinguir curso escolar, año natural y datos avance. |
| Energía | Generación/capacidad PRE/REE, precios mayoristas/minoristas y series de inversión. | Balance energético anual tiene retraso y posible estado provisional. |
| Medioambiente | Emisiones sectoriales y factores consistentes de una misma edición del inventario. | MITECO reestima la serie al publicar cada edición. |
| Comercio | Selección reproducible DataComex por producto/destino y concordancia con CN. | Comercio aduanero de bienes no equivale a X/M SEC de bienes y servicios. |
| Demografía | Natalidad, mortalidad, migración, edad y hogares en series con fecha de referencia explícita. | No mezclar Censo anual y ECP sin marcar provisionalidad. |
| Competitividad | Costes laborales unitarios, tipo de cambio efectivo, cuota exportadora y balanza de pagos. | Definir fuente primaria y unidad antes de registrar. |

## Series no comparables directamente

1. **AEAT vs IGAE/Eurostat:** recaudación tributaria de caja frente a recursos SEC consolidados.
2. **EPA vs afiliación TGSS:** encuesta de población frente a registros administrativos; cobertura, fecha y definición diferentes.
3. **PIB real por componentes:** volúmenes encadenados no se tratan como suma contable exacta.
4. **IPV, IPVA y accesibilidad:** índices de precios distintos no son niveles ni costes de vivienda de un hogar tipo.
5. **Censo, ECP y proyecciones:** stock censal, estimación continua y escenario demográfico tienen estados estadísticos distintos.
6. **Gasto de salud/educación y presupuesto central:** competencias descentralizadas y perímetros contables distintos.
7. **FMI, Comisión, AIReF y observaciones:** previsiones o nowcasts no sustituyen series observadas.
8. **S.13, S.1311 y seguridad social:** no son perímetros intercambiables.

## Cambios metodológicos identificados

| Serie | Cambio/riesgo | Acción requerida |
|---|---|---|
| EPA | Base poblacional 2021 desde 2021; clasificaciones históricas; CNAE-2025 desde 2026 en tablas afectadas. | Tomar series retrospectivas o aplicar puente oficial documentado. |
| TGSS | CNAE-2025 desde enero de 2026. | No concatenar actividad CNAE-09/CNAE-25 sin concordancia. |
| CNA/CNTR | Revisiones estadísticas y cambio de vintage. | Congelar un vintage común y conservar archivos. |
| IPV | Base 2025 en la publicación localizada. | No encadenar bases sin instrucciones INE. |
| Inventario GEI | Cada edición reestima la serie. | Usar una única edición para todo el histórico. |
| Educación | Serie de profesorado revisada para homogeneización en 2006. | Priorizar la serie revisada sobre tabulados antiguos aislados. |

## Requisitos para poder proponer un baseline candidato

No proceder hasta que se cumplan todos:

- Al menos una fuente raw hasheada para cada indicador P0 aplicable.
- Fecha de referencia, unidad, frecuencia, vintage y estado por observación.
- Conciliación de PIB nominal, saldo S.13, deuda PDE y sus denominadores compatibles.
- Inventario de stocks iniciales: población, deuda, viviendas y, si se modela, capital.
- Especificación aprobada de cualquier nowcast de 2026, incluido intervalo de incertidumbre.
- Registro explícito de los indicadores que quedan fuera de la primera versión.

## Prioridad de resolución

1. Restablecer conectividad de descarga o proporcionar los ficheros oficiales al espacio de trabajo.
2. Capturar INE CNA/CNTR/EPA/ETCL/IPC, IGAE, BdE y Eurostat en formato raw con catálogo/metadatos.
3. Resolver vivienda: stock, flujos, nivel de precios y esfuerzo.
4. Resolver stocks y costes de la deuda, interés y ajustes stock-flujo.
5. Definir el alcance realista de desigualdad, salud, educación y energía para la primera versión.
