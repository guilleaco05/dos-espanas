# Diccionario de indicadores P0.1

> **Aviso (24-12-2026): documento histórico.** Solo define los indicadores del baseline inicial. Los que emite el motor y sus unidades están en `motor/outputs.py` (`UNITS`).

**Versión:** 0.1 · **Corte documental:** 27-11-2026 · **Ámbito base:** España, salvo indicación.  
Este diccionario cataloga variables para investigación y construcción posterior del baseline; no contiene una serie transformada ni valores estimados. Las URL exactas, identificadores de serie, formato de acceso, cobertura localizada y estado de verificación están en [`data/source_registry.json`](../data/source_registry.json). `null` significa que el identificador de tabla o fichero binario todavía no se ha confirmado y no debe inferirse.

## Convenciones comunes

| Campo | Convención |
|---|---|
| Periodo de referencia | El observado, no la fecha de publicación. En renta ECV puede ser el año anterior a la entrevista. |
| Cobertura institucional | AAPP = sector S.13 SEC 2010; no confundir con Estado/S.1311. Hogares incluye hogares residentes según operación. |
| Estado | Debe registrarse por observación: `final`, `provisional`, `advance`, `revised`, `forecast`, o `not_stated`. |
| Agregación | Sumas solo para flujos homogéneos; stocks a fin de periodo; tasas no se suman; índices se encadenan solo según método oficial. |
| Ajuste estacional | `SA` solo si lo publica el productor. No derivarlo de una tabla sin ajuste. |
| Prioridad | `P0` imprescindible para el núcleo y estado inicial; `P1` secundario/expansión; `P2` módulo posterior. |

## Actividad, cuentas nacionales e inversión

| ID | Pri. | Definición o fórmula | Unidad / frecuencia / tipo | Periodo y cobertura | Fuente, tabla/serie |
|---|---|---|---|---|---|
| `gdp_nominal` | P0 | PIB a precios de mercado, precios corrientes. | millones EUR; A/Q; flujo | España, año/trimestre. | `ine_cna`, `ine_cntr`; CNA/CNTR. |
| `gdp_real` | P0 | PIB en volumen encadenado publicado por INE. | índice o millones encadenados; A/Q; flujo | España. | `ine_cna`, `ine_cntr`; CNA/CNTR. |
| `gdp_real_growth_yoy` | P0 | Variación interanual oficial del PIB en volumen. | %; A/Q; tasa | España. | `ine_cna`, `ine_cntr`. |
| `gdp_deflator` | P0 | Deflactor implícito del PIB, si se publica o se deriva con series compatibles. | índice/%; A; índice | España. | `ine_cna`; identificación de tabla pendiente. |
| `gdp_per_capita_nominal` | P0 | PIB nominal dividido por población media compatible. | EUR/persona; A; ratio derivado | España. | `ine_cna` + `ine_census`; derivación documentada. |
| `household_final_consumption` | P0 | Gasto final de hogares e ISFLSH SEC. | EUR millones y volumen; A/Q; flujo | España. | `ine_cna`, `ine_cntr`; componente de demanda. |
| `government_final_consumption` | P0 | Gasto en consumo final de AAPP SEC. | EUR millones y volumen; A/Q; flujo | España. | `ine_cna`, `ine_cntr`; componente de demanda. |
| `gross_fixed_capital_formation` | P0 | Formación bruta de capital fijo SEC. | EUR millones y volumen; A/Q; flujo | España. | `ine_cna`, `ine_cntr`; FBCF. |
| `inventory_changes` | P1 | Variación de existencias SEC. | EUR millones; A/Q; flujo | España. | `ine_cna`, `ine_cntr`. |
| `exports_goods_services` | P0 | Exportaciones de bienes y servicios SEC. | EUR millones y volumen; A/Q; flujo | España. | `ine_cna`, `ine_cntr`; X. |
| `imports_goods_services` | P0 | Importaciones de bienes y servicios SEC. | EUR millones y volumen; A/Q; flujo | España. | `ine_cna`, `ine_cntr`; M. |
| `gross_value_added_sector` | P1 | VAB por rama de actividad. | EUR millones/volumen; A/Q; flujo | España, clasificación vigente. | `ine_cna`, `ine_cntr`; vigilar CNAE. |
| `capital_stock_net` | P1 | Stock neto de capital productivo, si fuente oficial comparable lo proporciona. | EUR o volumen; A; stock | España. | `ine_cna`; recurso específico pendiente. |
| `labour_productivity_per_hour` | P0 | PIB o VAB real por hora trabajada; usar definición de productor. | volumen/hora; A/Q; ratio | España. | `ine_cntr`, `oecd_productivity`; no mezclar escalas. |

## Empleo, salarios y renta laboral

| ID | Pri. | Definición o fórmula | Unidad / frecuencia / tipo | Periodo y cobertura | Fuente, tabla/serie |
|---|---|---|---|---|
| `labour_force_epa` | P0 | Personas activas según EPA. | personas/miles; Q/A; stock medio | Población residente en viviendas familiares. | `ine_epa`; activos. |
| `employment_epa` | P0 | Personas ocupadas según EPA. | personas/miles; Q/A; stock medio | EPA. | `ine_epa`; ocupados. |
| `unemployment_epa` | P0 | Personas paradas según EPA. | personas/miles; Q/A; stock medio | EPA. | `ine_epa`; parados. |
| `unemployment_rate_epa` | P0 | `unemployment_epa / labour_force_epa * 100`. | %; Q/A; tasa | EPA. | `ine_epa`; publicar ratio oficial y componentes. |
| `youth_unemployment_rate_epa` | P0 | Tasa de paro para grupo de edad oficial seleccionado. | %; Q/A; tasa | Definir 16-24 o 16-29 antes de uso. | `ine_epa`; tabla por edad pendiente. |
| `participation_rate_epa` | P0 | Activos respecto de población de edad definida por EPA. | %; Q/A; tasa | España. | `ine_epa`. |
| `hours_worked_cntr` | P0 | Horas trabajadas según CNTR. | horas o índice; Q/A; flujo | España. | `ine_cntr`. |
| `fte_employment_cntr` | P0 | Empleo equivalente a tiempo completo CNTR. | personas; Q/A; stock medio | España. | `ine_cntr`. |
| `social_security_affiliation_mean` | P1 | Afiliados medios en alta laboral. | personas; M; stock medio | Sistema de Seguridad Social. | `ss_affiliation_pxweb`, `ss_affiliation_xls`. |
| `labour_cost_per_worker_month` | P0 | Coste laboral empresarial por trabajador y mes ETCL. | EUR; Q; flujo/tasa de coste | Empresas cubiertas por ETCL. | `ine_etcl`. |
| `wage_cost_per_worker_month` | P0 | Coste salarial por trabajador y mes ETCL. | EUR; Q; flujo/tasa de coste | Empresas cubiertas por ETCL. | `ine_etcl`. |
| `compensation_employees` | P1 | Remuneración de asalariados SEC. | EUR millones; A/Q; flujo | España. | `ine_cna`, `ine_cntr`. |
| `real_wage_index` | P1 | Salario/coste laboral deflactado; fórmula y deflactor se deben aprobar. | índice; A/Q; índice derivado | España. | `ine_etcl` + `ine_ipc`; no calcular aún. |

## Precios, demografía y distribución

| ID | Pri. | Definición o fórmula | Unidad / frecuencia / tipo | Periodo y cobertura | Fuente, tabla/serie |
|---|---|---|---|---|---|
| `cpi_general_yoy` | P0 | Tasa de variación anual del IPC general. | %; M; tasa | España. | `ine_ipc`. |
| `cpi_core_yoy` | P1 | Inflación subyacente publicada por INE. | %; M; tasa | España. | `ine_ipc`. |
| `hicp_yoy` | P1 | Tasa anual del IPCA. | %; M; tasa | España; armonizado UE. | `ine_ipc`, `eurostat_nama_10_gdp` no aplica; tabla Eurostat HICP pendiente. |
| `population_total` | P0 | Población residente a 1 de enero. | personas; A; stock | España. | `ine_census`. |
| `population_age_sex_nationality` | P0 | Población residente desagregada por edad, sexo y nacionalidad. | personas; A; stock | España. | `ine_census`. |
| `population_quarterly` | P1 | Población residente de ECP. | personas; Q; stock provisional | España. | `ine_ecp`. |
| `households_total` | P0 | Número de hogares según ECP. | hogares; Q; stock provisional | España. | `ine_ecp`. |
| `net_migration` | P0 | Saldo migratorio oficial. | personas; A/Q; flujo | España. | `ine_census`/ECP; tabla pendiente. |
| `births` | P1 | Nacimientos registrados. | personas; M/A; flujo | España. | Recurso INE específico pendiente. |
| `deaths` | P1 | Defunciones registradas. | personas; M/A; flujo | España. | Recurso INE específico pendiente. |
| `life_expectancy_birth` | P1 | Esperanza de vida al nacimiento de tabla de mortalidad. | años; A; indicador | España. | Recurso INE específico pendiente. |
| `equivalised_disposable_income` | P0 | Renta disponible equivalente según ECV. | EUR; A; flujo/mediana/media según tabla | Hogares privados. | `ine_ecv`. |
| `gini_equivalised_income` | P0 | Índice de Gini de renta disponible equivalente. | índice/%; A; índice | Hogares privados. | `ine_ecv`; tabla pendiente. |
| `arope_rate` | P0 | Población en riesgo de pobreza o exclusión social. | %; A; tasa | Población residente; observar año de renta. | `ine_ecv`. |
| `material_social_deprivation_severe` | P1 | Carencia material y social severa ECV. | %; A; tasa | ECV. | `ine_ecv`. |

## Sector público y sistema tributario

| ID | Pri. | Definición o fórmula | Unidad / frecuencia / tipo | Periodo y cobertura | Fuente, tabla/serie |
|---|---|---|---|---|---|
| `general_government_revenue_sec` | P0 | Recursos totales AAPP SEC. | EUR millones; A/Q; flujo | S.13. | `igae_aapp_annual`; SEC 2010. |
| `general_government_expenditure_sec` | P0 | Empleos totales AAPP SEC. | EUR millones; A/Q; flujo | S.13. | `igae_aapp_annual`; SEC 2010. |
| `general_government_net_lending` | P0 | Capacidad/necesidad de financiación SEC (`revenue - expenditure` bajo signos definidos). | EUR millones y % PIB; A/Q; flujo | S.13. | `igae_aapp_annual`, `eurostat_gov_10dd_edpt1`. |
| `general_government_primary_balance` | P1 | Saldo SEC antes de intereses; derivación solo con rúbrica compatible. | EUR millones/% PIB; A; flujo derivado | S.13. | IGAE/BdE; tabla de intereses pendiente. |
| `general_government_interest_expenditure` | P0 | Intereses devengados SEC de AAPP. | EUR millones; A/Q; flujo | S.13. | IGAE/BdE; tabla pendiente. |
| `general_government_debt_pde_nominal` | P0 | Deuda bruta consolidada PDE a valor nominal al fin de periodo. | EUR millones; Q/A; stock | S.13. | `bde_debt_pde`, `eurostat_gov_10dd_edpt1`. |
| `general_government_debt_pde_gdp` | P0 | Deuda PDE / PIB nominal. | % PIB; Q/A; ratio | S.13. | `bde_debt_pde`, `eurostat_gov_10dd_edpt1`. |
| `tax_revenue_cash` | P1 | Ingresos tributarios de caja AEAT. | EUR millones; A/M; flujo | Administración tributaria; no S.13 consolidado. | `aeat_revenue_annual`. |
| `tax_bases_effective_rates` | P1 | Bases, tipos efectivos e impuestos devengados de AEAT. | según figura; A; flujo/tasa | Figuras tributarias cubiertas. | `aeat_revenue_annual`. |
| `central_government_net_lending_monthly` | P1 | Operaciones no financieras S.1311. | EUR millones; M; flujo acumulado/periodo | Administración central, no toda AAPP. | `igae_ac_monthly`. |
| `fiscal_forecast_airef` | P2 | Previsión o nowcast AIReF. | según serie; M/Q/A; previsión | España. | `airef_data`; nunca observado. |

## Vivienda, energía, medioambiente y sector exterior

| ID | Pri. | Definición o fórmula | Unidad / frecuencia / tipo | Periodo y cobertura | Fuente, tabla/serie |
|---|---|---|---|---|---|
| `house_price_index` | P0 | IPV de vivienda libre adquirida por hogares. | índice y %; Q; índice | España. | `ine_ipv`. |
| `rental_price_index` | P0 | IPVA de alquiler habitual. | índice y %; A; índice | España. | `ine_ipva`. |
| `housing_stock` | P0 | Parque de viviendas según definición oficial. | viviendas; A; stock | España. | `housing_observatory`; tabla pendiente. |
| `housing_starts` | P0 | Viviendas iniciadas conforme a serie oficial seleccionada. | viviendas; M/Q/A; flujo | España. | `housing_observatory`; tabla pendiente. |
| `housing_completions` | P0 | Viviendas terminadas conforme a serie oficial seleccionada. | viviendas; M/Q/A; flujo | España. | `housing_observatory`; tabla pendiente. |
| `housing_transactions` | P1 | Transacciones de vivienda con definición del productor. | operaciones; M/Q/A; flujo | España. | `housing_observatory`; tabla pendiente. |
| `housing_affordability_ratio` | P1 | Ratio explícitamente definido, p. ej. precio/renta o cuota/renta. | ratio/%; A/Q; ratio derivado | España. | Requiere fuentes de nivel de precio y renta compatibles. |
| `primary_energy_supply` | P0 | Energía primaria del balance nacional. | unidad energética oficial; A; flujo | España. | `miteco_energy_balance`. |
| `final_energy_consumption` | P0 | Consumo final energético del balance. | unidad energética oficial; A; flujo | España. | `miteco_energy_balance`. |
| `energy_import_dependency` | P0 | Dependencia exterior según balance energético. | %; A; tasa | España. | `miteco_energy_balance`. |
| `electricity_generation_by_technology` | P1 | Generación eléctrica por tecnología. | MWh/GWh; M/A; flujo | España. | Fuente REE pendiente de registro específico. |
| `ghg_emissions_total` | P0 | Emisiones y absorciones del inventario nacional. | kt CO2e; A; flujo | España, perímetro inventario. | `miteco_ghg_inventory`. |
| `ghg_emissions_sector` | P1 | Emisiones del inventario por categoría/sector. | kt CO2e; A; flujo | España. | `miteco_ghg_inventory`. |
| `goods_exports_customs` | P0 | Comercio exterior de bienes con definición DataComex. | EUR/toneladas; M; flujo | España. | `datacomex`. |
| `goods_imports_customs` | P0 | Importaciones de bienes con definición DataComex. | EUR/toneladas; M; flujo | España. | `datacomex`. |
| `external_demand_indicator` | P2 | Indicador internacional seleccionado y documentado. | según fuente; A/Q; índice/tasa | UE/mundo. | `ec_forecast`, `imf_weo`; previsión o contraste. |

## Servicios públicos y comparadores internacionales

| ID | Pri. | Definición o fórmula | Unidad / frecuencia / tipo | Periodo y cobertura | Fuente, tabla/serie |
|---|---|---|---|---|---|
| `public_health_spending` | P1 | Gasto sanitario público consolidado. | EUR millones/% PIB/EUR habitante; A; flujo | España; gran peso CCAA. | `sanidad_spending`. |
| `surgical_waiting_list` | P2 | Pacientes estructurales y tiempos del SISLE-SNS. | personas/días; cortes; stock/indicador | SNS; datos aportados por CCAA. | `sanidad_waiting_lists`. |
| `public_education_spending` | P1 | Gasto público en educación, con marca de capítulos financieros. | EUR millones/% PIB; A; flujo | AAPP y universidades públicas. | `education_spending`. |
| `non_university_teachers` | P1 | Profesorado y otro personal de enseñanzas no universitarias. | personas; curso A; stock | Centros incluidos por estadística. | `education_teachers`. |
| `education_early_leaving_rate` | P2 | Abandono temprano educación-formación según fuente oficial. | %; A; tasa | Grupo de edad oficial. | Ministerio/EPA; tabla pendiente. |
| `oecd_gdp_per_hour_worked` | P1 | PIB por hora trabajada en definición OCDE. | unidad OCDE; A; ratio | España y comparadores. | `oecd_productivity`, `DSD_PDB@DF_PDB`. |
| `eu_gdp_components` | P1 | Contraste de PIB y componentes ESA 2010. | varias; A; flujo/tasa | España y UE. | `eurostat_nama_10_gdp`, `nama_10_gdp`. |
| `eu_deficit_debt` | P1 | Déficit/superávit y deuda PDE comparables. | % PIB/EUR; A; flujo/stock | España y UE. | `eurostat_gov_10dd_edpt1`, `gov_10dd_edpt1`. |
| `imf_weo_projection` | P2 | Serie histórica o proyección WEO identificada. | según indicador; A; observado/previsión | Países. | `imf_weo`; etiquetar proyección. |

## Reglas de calidad específicas

- Las series EPA anteriores a 2021 deben tratar el cambio de base poblacional; las clasificaciones CNAE también cambian en 2026.
- Las cuentas CNA/CNTR, IGAE y Eurostat usan SEC/ESA 2010, pero pueden diferir por vintage, frecuencia, revisión y subsector: nunca se agregan sin conciliación.
- Las series de vivienda descritas como índices no pueden sustituir un nivel de precios, renta ni esfuerzo de acceso.
- ECV, gasto sanitario y educación tienen rezagos de publicación. Son observaciones históricas válidas, no estados de 31-12-2026.
- FMI, Comisión y AIReF pueden incluir previsiones; el registro debe impedir que se carguen como `observed`.
