# `data/validation/` — Productos derivados de auditoría

Este directorio **no contiene datos originales**. Contiene productos de validación generados a partir de los ficheros de `data/raw/pilot/`, sin modificarlos.

## `pib_nominal_ine_vs_eurostat_107_trimestres.csv`

- **Qué es:** comparación, trimestre a trimestre, de las series de PIB nominal del INE (`CNTR6548`) y de Eurostat (`namq_10_gdp`, `B1GQ`, `CP_MEUR`, `NSA`, `ES`) en los 107 trimestres comunes.
- **Qué no es:** no es un dato publicado por el INE ni por Eurostat, ni sustituye a los JSON originales.
- **Generado por:** `scripts/audit_pib_cruzada.ps1`.
- **Fecha de generación:** 2026-11-28.
- **Unidad:** millones de euros.
- **Columnas:**
  - `periodo`: clave canónica `YYYY-Qn`.
  - `ine_valor_millones_eur`, `eurostat_valor_millones_eur`: valores originales, sin redondeo.
  - `diferencia_abs_millones_eur`, `diferencia_relativa_pct`: diferencias calculadas.
  - `ine_fk_tipodato`: 1 o 2 según el campo original del INE.
  - `eurostat_status`: `p` si Eurostat marca provisional; vacío si no hay flag.
- **Codificación:** UTF-8 con BOM (para compatibilidad con Excel).
- **Filas:** 107, de 2000-Q1 a 2026-Q3.

Los hashes SHA-256 de los dos JSON de origen se verifican en cada ejecución del script y se documentan en [`../../docs/REVISION_VALIDACION_PIB.md`](../../docs/REVISION_VALIDACION_PIB.md).
