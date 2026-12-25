# Metodología para el baseline con fecha inicial 01-01-2027

> **Aviso (24-12-2026): documento histórico.** Las capas, el manifiesto y el nowcast que describe no se implementaron. La referencia del núcleo es `data/processed/core_v2/`.

## 1. Objetivo y principio de corte

El estado inicial representa lo conocido a las 23:59 del **27-11-2026**, no información publicada posteriormente ni una fotografía estadística artificial de 31-12-2026. El estado se congela con un manifiesto de fuentes, versiones y hashes. Las dos réplicas reciben exactamente el mismo manifiesto.

La fecha de inicio operacional es 01-01-2027; la fecha de conocimiento es anterior. En consecuencia, el baseline tendrá campos observados de distintos periodos y, si se autoriza, un puente de cierre de 2026 identificado como estimación.

## 2. Capas temporales obligatorias

| Capa | Qué contiene | Ejemplos | Regla |
|---|---|---|---|
| `opening_stock` | Stock existente al inicio de un periodo observado. | Población a 01-01, deuda al fin de trimestre, parque de viviendas. | Nunca sumar con flujos. |
| `observed_flow` | Flujo cuya totalidad ya se publicó. | PIB 2025, recursos AAPP 2025, gasto 2024. | Conservar año y vintage originales. |
| `high_frequency_observation` | Observación mensual/trimestral disponible al corte. | EPA T3, CNTR T3, IPC octubre, afiliación octubre. | No anualizar mecánicamente. |
| `official_forecast` | Previsión publicada por organismo oficial. | Comisión, Banco de España, AIReF, FMI. | No es un dato observado. |
| `nowcast_candidate` | Estimación reproducible de cierre 2026, aún no aprobada. | PIB anual 2026 o ejecución anual. | Debe contener método, inputs, intervalo y versión. |
| `opening_2027_candidate` | Estado generado al cerrar el puente. | Stock deuda 31-12-2026 estimado. | No sustituye al baseline observado hasta validación. |

## 3. Reglas por tipo de magnitud

### Stocks

- Población: usar Censo a 01-01-2026 como último stock definitivo conocido; ECP posterior solo como actualización provisional y nunca como sustitución silenciosa.
- Deuda: preservar fecha exacta y concepto PDE. La deuda de T2 de 2026 no es deuda a 31-12-2026.
- Viviendas y capital: utilizar el último stock oficial con fecha de referencia; no acumular visados como viviendas terminadas.

### Flujos anuales

- PIB, recursos, empleos, gasto social, emisiones y comercio anual se usan solo cuando el ejercicio esté publicado.
- Un total de enero-octubre no es el total anual: puede alimentar un `nowcast_candidate`, pero no un flujo observado 2026.
- La identidad nominal de cuentas nacionales se valida dentro de un mismo vintage y perímetro; los volúmenes encadenados no se fuerzan a sumar exactamente.

### Series trimestrales y mensuales

- Conservar frecuencia nativa, ajuste estacional y calendario.
- Las variaciones interanuales no se convierten en niveles sin el índice/nivel base compatible.
- Para una estimación de cierre, la metodología debe describir agregación (media, suma, último mes o modelo), justificarse por variable y declarar incertidumbre. No habrá una regla global de anualización.

## 4. Puente candidato hacia 01-01-2027

El puente solo puede comenzar tras aprobar fuentes descargadas y una especificación por indicador:

1. **Congelar vintage:** descargar y hashear cada fichero disponible el 27-11-2026.
2. **Clasificar:** asignar cada observación a una de las seis capas anteriores.
3. **Cerrar datos observados:** para 2026 conservar T3/mensual disponible sin atribuirle un cierre anual.
4. **Nowcast por variable:** si se autoriza, aplicar un método documentado con inputs exclusivamente disponibles en el corte. Ejemplos de familias admisibles, aún no elegidas: identidad de suma mensual, modelo de indicadores coincidentes o previsión oficial como contraste.
5. **Cuantificar incertidumbre:** guardar punto central solo si es necesario, intervalo, distribución elegida, fundamentos, sensibilidad y responsable de aprobación.
6. **Construir estado inicial:** ligar flujos 2026 a stocks 31-12-2026 con identidades y ajustes stock-flujo explícitos.
7. **Validar:** comprobar coherencia de unidades, año, subsector, definición, signo, identidad y simetría A/B.

No se propone ningún nowcast numérico en esta fase.

## 5. Estructura mínima del manifiesto de baseline

```json
{
  "baseline_id": "baseline_2027_candidate_vN",
  "knowledge_cutoff": "2026-11-27",
  "initial_state_date": "2027-01-01",
  "observation": {
    "indicator_id": "...",
    "value": null,
    "unit": "...",
    "reference_period": "...",
    "published_at": "...",
    "classification": "opening_stock|observed_flow|high_frequency_observation|official_forecast|nowcast_candidate",
    "source_id": "...",
    "source_file": "data/raw/...",
    "sha256": "...",
    "methodology": "...",
    "seasonal_adjustment": "...",
    "status": "...",
    "uncertainty": null
  }
}
```

Hasta que se disponga de fuentes descargadas, `source_file` y `sha256` deben ser `null`, no valores de relleno.

## 6. Controles de aceptación

- Toda observación tiene unidad, fecha de referencia, fecha de publicación, organismo, URL y tipo de estado.
- Ningún indicador de previsión entra como `observed`.
- AAPP S.13, Administración central S.1311 y recaudación AEAT permanecen en campos distintos.
- Las dos réplicas importan el mismo baseline y los mismos intervalos; no se aplica corrección por partido.
- Los datos publicables después del 27-11-2026 no alteran esta versión; forman un vintage posterior.
