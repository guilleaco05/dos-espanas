#requires -Version 5.1
<#
    P0.2 - Nucleo de datos (Core Data)
    ----------------------------------
    Descarga las series oficiales que faltan para el MVP economico, sin transformar
    ni agregar datos. Cada respuesta se guarda byte a byte y se acompania de un
    sidecar *.meta.json con URL, fecha, tamano y SHA-256.

    No descarga de nuevo lo ya verificado en data/raw/pilot/.
    No sustituye valores ausentes. No convierte unidades.

    Uso:  powershell -ExecutionPolicy Bypass -File scripts\p0_2_core_descarga.ps1
#>

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Core = Join-Path $Root 'data\raw\core'

foreach ($d in @('ine', 'eurostat')) {
    $p = Join-Path $Core $d
    if (-not (Test-Path $p)) { New-Item -ItemType Directory -Path $p -Force | Out-Null }
}

$Nult = 500

# ---------------------------------------------------------------------------
# Trabajos de descarga
# ---------------------------------------------------------------------------
$Jobs = @(
    # ---------------------------- EUROSTAT ---------------------------------
    @{
        id = 'eurostat_nama_10_gdp_cp_meur'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_nama_10_gdp_ES_CP_MEUR.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?format=JSON&lang=EN&geo=ES&na_item=B1GQ&na_item=P3&na_item=P31_S14_S15&na_item=P51G&na_item=P6&na_item=P7&na_item=D1&unit=CP_MEUR&sinceTimePeriod=1995'
        codigo_oficial = 'nama_10_gdp (B1GQ, P3, P31_S14_S15, P51G, P6, P7, D1; CP_MEUR; ES)'
        frecuencia = 'anual'
        unidad = 'CP_MEUR = precios corrientes, millones de euros'
        variables = 'gdp_nominal; final_consumption_nominal; household_consumption_nominal; gfcf_nominal; exports_nominal; imports_nominal; compensation_employees'
        notas = 'PIB y componentes de demanda a precios corrientes (SEC 2010). Una sola peticion con 7 na_item.'
    },
    @{
        id = 'eurostat_nama_10_gdp_clv20_meur'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_nama_10_gdp_ES_CLV20_MEUR.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?format=JSON&lang=EN&geo=ES&na_item=B1GQ&na_item=P3&na_item=P31_S14_S15&na_item=P51G&na_item=P6&na_item=P7&unit=CLV20_MEUR&sinceTimePeriod=1995'
        codigo_oficial = 'nama_10_gdp (B1GQ, P3, P31_S14_S15, P51G, P6, P7; CLV20_MEUR; ES)'
        frecuencia = 'anual'
        unidad = 'CLV20_MEUR = volumenes encadenados, referencia 2020, millones de euros'
        variables = 'gdp_real; final_consumption_real; household_consumption_real; gfcf_real; exports_real; imports_real'
        notas = 'Volumenes encadenados. No son sumables entre componentes: la identidad de demanda no se cumple en volumen encadenado.'
    },
    @{
        id = 'eurostat_nama_10_gdp_pd20_eur'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_nama_10_gdp_ES_PD20_EUR.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?format=JSON&lang=EN&geo=ES&na_item=B1GQ&unit=PD20_EUR&sinceTimePeriod=1995'
        codigo_oficial = 'nama_10_gdp (B1GQ; PD20_EUR; ES)'
        frecuencia = 'anual'
        unidad = 'PD20_EUR = indice de precios implicito (deflactor del PIB), 2020=100'
        variables = 'gdp_deflator'
        notas = 'Deflactor implicito del PIB publicado por Eurostat. Permite derivar inflacion del PIB sin usar el IPC.'
    },
    @{
        id = 'eurostat_nama_10_lp_ulc'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_nama_10_lp_ulc_ES.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_lp_ulc?format=JSON&lang=EN&geo=ES&na_item=RLPR_HW&na_item=RLPR_PER&na_item=D1_SAL_PER&na_item=D1_SAL_HW&na_item=HW_EMP&na_item=HW_HAB&na_item=EMP_HAB&na_item=NULC_HW&sinceTimePeriod=1995'
        codigo_oficial = 'nama_10_lp_ulc (RLPR_HW, RLPR_PER, D1_SAL_PER, D1_SAL_HW, HW_EMP, HW_HAB, EMP_HAB, NULC_HW; ES)'
        frecuencia = 'anual'
        unidad = 'mixta segun dimension unit: EUR, HW (horas), I20 (indice 2020=100), PC, PCH_PRE'
        variables = 'labour_productivity_per_hour; labour_productivity_per_person; compensation_per_employee; compensation_per_hour; hours_per_worker; hours_per_capita; employment_per_capita; unit_labour_cost'
        notas = 'No se filtra por unit: se conservan todas las combinaciones publicadas. La dimension unit identifica la unidad de cada valor.'
    },
    @{
        id = 'eurostat_lfsi_emp_a'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_lfsi_emp_a_ES.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfsi_emp_a?format=JSON&lang=EN&geo=ES&indic_em=EMP_LFS&indic_em=ACT&sex=T&age=Y15-64&unit=THS_PER&sinceTimePeriod=1995'
        codigo_oficial = 'lfsi_emp_a (EMP_LFS, ACT; Y15-64; T; THS_PER; ES)'
        frecuencia = 'anual'
        unidad = 'THS_PER = miles de personas'
        variables = 'employment; labour_force'
        notas = 'EPA armonizada (LFS), poblacion de 15 a 64 anos. El desempleo se deriva como ACT - EMP_LFS; no se publica en esta tabla. Serie disponible desde 2003. Se usa el tramo 15-64 para que empleo, actividad y desempleo sean coherentes entre si.'
    },
    @{
        id = 'eurostat_lfsa_egan'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_lfsa_egan_ES.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfsa_egan?format=JSON&lang=EN&geo=ES&sex=T&age=Y15-74&citizen=TOTAL&unit=THS_PER&sinceTimePeriod=1995'
        codigo_oficial = 'lfsa_egan (EMP; Y15-74; T; TOTAL; THS_PER; ES)'
        frecuencia = 'anual'
        unidad = 'THS_PER = miles de personas'
        variables = 'employment'
        notas = 'Empleo EPA armonizada, tramo 15-74, 1995-2025. Se usa para la serie larga de empleo. lfsi_emp_a (15-64, 2009-2025) se conserva como contraste.'
    },
    @{
        id = 'eurostat_une_rt_a'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_une_rt_a_ES.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/une_rt_a?format=JSON&lang=EN&geo=ES&age=Y15-74&sex=T&unit=PC_ACT&unit=THS_PER&sinceTimePeriod=1995'
        codigo_oficial = 'une_rt_a (Y15-74; T; PC_ACT, THS_PER; ES)'
        frecuencia = 'anual'
        unidad = 'PC_ACT = % de la poblacion activa; THS_PER = miles de personas'
        variables = 'unemployment_rate_official; unemployment_official'
        notas = 'Tasa y nivel de desempleo armonizados, tramo 15-74 (el que publica une_rt_a; no existe 15-64 en esta tabla). Se usa como referencia oficial y contraste. Para el bloque de empleo coherente con lfsi_emp_a (15-64) se deriva el desempleo como ACT - EMP.'
    },
    @{
        id = 'eurostat_prc_hicp_aind'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_prc_hicp_aind_ES.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_aind?format=JSON&lang=EN&geo=ES&unit=RCH_A_AVG&coicop=CP00&coicop=TOT_X_NRG_FOOD_NP&coicop=CP041&sinceTimePeriod=1996'
        codigo_oficial = 'prc_hicp_aind (CP00, TOT_X_NRG_FOOD_NP, CP041; RCH_A_AVG; ES)'
        frecuencia = 'anual'
        unidad = 'RCH_A_AVG = tasa de variacion anual media (%)'
        variables = 'cpi_headline; cpi_core; rent_price_index_hicp'
        notas = 'IPCA. TOT_X_NRG_FOOD_NP = indice general excluyendo energia y alimentos no elaborados (definicion de inflacion subyacente). CP041 = alquileres efectivos de vivienda. No es el IPC del INE: la definicion y la cesta difieren.'
    },
    @{
        id = 'eurostat_gov_10a_main'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_gov_10a_main_ES_S13_MIO_EUR.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10a_main?format=JSON&lang=EN&geo=ES&sector=S13&na_item=B9&na_item=D41PAY&na_item=TR&na_item=TE&na_item=D211REC&na_item=D2REC&na_item=D5REC&na_item=D51A_C1REC&na_item=D51B_C2REC&na_item=D61REC&na_item=D1PAY&na_item=P3&na_item=D3PAY&na_item=D62PAY&na_item=P51G&unit=MIO_EUR&sinceTimePeriod=1995'
        codigo_oficial = 'gov_10a_main (B9, D41PAY, TR, TE, D211REC, D2REC, D5REC, D51A_C1REC, D51B_C2REC, D61REC, D1PAY, P3, D3PAY, D62PAY, P51G; S13; MIO_EUR; ES)'
        frecuencia = 'anual'
        unidad = 'MIO_EUR = millones de euros'
        variables = 'net_lending; interest; revenue; expenditure; vat; taxes_on_production; current_taxes_income_wealth; household_income_tax; corporate_tax; social_contributions; public_compensation; public_intermediate_consumption; subsidies; social_benefits; public_investment'
        notas = 'B9 = capacidad/necesidad de financiacion; D41PAY = intereses devengados; TR/TE = recursos y empleos totales. D211REC = IVA; D51A_C1REC = impuestos sobre la renta de hogares; D51B_C2REC = impuestos sobre sociedades; D61REC = cotizaciones sociales netas; D1PAY = remuneracion de asalariados publicos; P3 = consumo intermedio; D3PAY = subvenciones; D62PAY = prestaciones sociales; P51G = FBCF publica. Permite calibrar el bloque fiscal por instrumento.'
    },
    @{
        id = 'eurostat_nasa_10_nf_tr_s14'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_nasa_10_nf_tr_ES_S14.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nasa_10_nf_tr?format=JSON&lang=EN&geo=ES&sector=S14&unit=CP_MEUR&na_item=B6G&na_item=B8G&direct=RECV&sinceTimePeriod=1995'
        codigo_oficial = 'nasa_10_nf_tr (B6G, B8G; S14; RECV; CP_MEUR; ES)'
        frecuencia = 'anual'
        unidad = 'CP_MEUR = millones de euros'
        variables = 'household_gross_disposable_income; household_gross_saving'
        notas = 'Renta disponible bruta de los hogares (B6G) y ahorro bruto (B8G), sector S14. Es la variable de entrada de la funcion de consumo; sin ella habria que usar el PIB como proxy, lo que sesgaria el modelo.'
    },
    @{
        id = 'eurostat_demo_pjan'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_demo_pjan_ES.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_pjan?format=JSON&lang=EN&geo=ES&sex=T&unit=NR&sinceTimePeriod=1995'
        codigo_oficial = 'demo_pjan (sex=T; NR; ES)'
        frecuencia = 'anual'
        unidad = 'NR = numero de personas a 1 de enero'
        variables = 'population_total; population_age_structure'
        notas = 'Poblacion por edad individual y total. Los grupos 0-14, 15-64 y 65+ se derivan sumando edades; la agregacion es una transformacion documentada, no un dato original.'
    },
    @{
        id = 'eurostat_demo_gind'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_demo_gind_ES.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_gind?format=JSON&lang=EN&geo=ES&indic_de=JAN&indic_de=LBIRTH&indic_de=DEATH&indic_de=CNMIGRAT&sinceTimePeriod=1995'
        codigo_oficial = 'demo_gind (JAN, LBIRTH, DEATH, CNMIGRAT; ES)'
        frecuencia = 'anual'
        unidad = 'personas (JAN, LBIRTH, DEATH, CNMIGRAT)'
        variables = 'population_jan; births; deaths; net_migration'
        notas = 'JAN = poblacion a 1 de enero; LBIRTH = nacimientos; DEATH = defunciones; CNMIGRAT = saldo migratorio mas ajuste estadistico. Incluye 2026 para JAN.'
    },
    @{
        id = 'eurostat_lfst_hhnhtych'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_lfst_hhnhtych_ES.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfst_hhnhtych?format=JSON&lang=EN&geo=ES&phhcomp=TOTAL&n_child=TOTAL&agechild=TOTAL&unit=THS_HH&sinceTimePeriod=2010'
        codigo_oficial = 'lfst_hhnhtych (TOTAL; THS_HH; ES)'
        frecuencia = 'anual'
        unidad = 'THS_HH = miles de hogares'
        variables = 'households_lfs'
        notas = 'Hogares segun EPA. La ECP del INE (tabla 60131) es una fuente distinta y mas reciente; se conservan ambas por separado.'
    },
    @{
        id = 'eurostat_prc_hpi_a'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_prc_hpi_a_ES.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hpi_a?format=JSON&lang=EN&geo=ES&purchase=TOTAL&unit=I15_A_AVG&unit=I25_A_AVG&unit=RCH_A_AVG&sinceTimePeriod=2005'
        codigo_oficial = 'prc_hpi_a (TOTAL; I15_A_AVG, I25_A_AVG, RCH_A_AVG; ES)'
        frecuencia = 'anual'
        unidad = 'indice (2015=100 o 2025=100) y tasa de variacion anual (%)'
        variables = 'house_price_index; house_price_growth'
        notas = 'Indice de precios de vivienda (IPV armonizado). TOTAL = compraventa de vivienda nueva y usada.'
    },
    @{
        id = 'eurostat_sts_cobp_a'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_sts_cobp_a_ES.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/sts_cobp_a?format=JSON&lang=EN&geo=ES&indic_bt=BPRM_DW&cpa2_1=CPA_F41001_X_410014&unit=THS&s_adj=NSA&sinceTimePeriod=1995'
        codigo_oficial = 'sts_cobp_a (BPRM_DW; CPA_F41001_X_410014; THS; NSA; ES)'
        frecuencia = 'anual'
        unidad = 'THS = miles de viviendas'
        variables = 'housing_permits_dwellings'
        notas = 'Licencias de obra para edificios residenciales (excepto residencias para comunidades), numero de viviendas. Es un flujo de permisos, no viviendas terminadas ni stock. La categoria CPA_F41001 (todos los edificios residenciales) no tiene valores en esta tabla; la serie disponible es CPA_F41001_X_410014 (2005-2025).'
    },
    @{
        id = 'eurostat_irt_lt_mcby_a'
        organismo = 'Eurostat'; subdir = 'eurostat'
        fichero = 'eurostat_irt_lt_mcby_a_ES.json'
        url = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/irt_lt_mcby_a?format=JSON&lang=EN&geo=ES&sinceTimePeriod=1995'
        codigo_oficial = 'irt_lt_mcby_a (MCBY; ES)'
        frecuencia = 'anual'
        unidad = 'porcentaje (tipo de interes a 10 anos, criterio de convergencia)'
        variables = 'long_term_interest_rate'
        notas = 'Rendimiento de la deuda publica espanola a 10 anos. No es el tipo al que se financia toda la deuda: el coste efectivo depende del vencimiento y de la vintage.'
    },

    # ------------------------------- INE -----------------------------------
    @{
        id = 'ine_ecp_hogares'
        organismo = 'INE'; subdir = 'ine'
        fichero = 'ine_ECP355533_hogares_trimestral.json'
        url = ('https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/ECP355533?nult={0}' -f $Nult)
        codigo_oficial = 'ECP355533 (tabla 60131, operacion 450 ECP)'
        frecuencia = 'trimestral'
        unidad = 'hogares (numero)'
        variables = 'households_ecp'
        notas = 'Hogares en viviendas familiares, total nacional. ECP. Incluye 2026-T3; el baseline registra 19.953.529 hogares a 2026-10-01.'
    },
    @{
        id = 'ine_ecp_poblacion'
        organismo = 'INE'; subdir = 'ine'
        fichero = 'ine_ECP320_poblacion_trimestral.json'
        url = ('https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/ECP320?nult={0}' -f $Nult)
        codigo_oficial = 'ECP320 (tabla 56934, operacion 450 ECP)'
        frecuencia = 'trimestral'
        unidad = 'personas (numero)'
        variables = 'population_ecp'
        notas = 'Poblacion residente total, todas las edades. ECP. No sustituye al Censo: es una estadistica continua con estado provisional.'
    },
    @{
        id = 'ine_ipva_indice'
        organismo = 'INE'; subdir = 'ine'
        fichero = 'ine_IPVA4962_indice_alquiler.json'
        url = ('https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/IPVA4962?nult={0}' -f $Nult)
        codigo_oficial = 'IPVA4962 (tabla 59004, operacion 432 IPVA)'
        frecuencia = 'anual'
        unidad = 'indice (base la publicada por el INE)'
        variables = 'rent_price_index_ipva'
        notas = 'Indice de Precios de Vivienda en Alquiler, total nacional, indice general. Estadistica experimental basada en informacion tributaria. No es un nivel de alquiler en euros.'
    },
    @{
        id = 'ine_ipva_variacion'
        organismo = 'INE'; subdir = 'ine'
        fichero = 'ine_IPVA5016_variacion_anual_alquiler.json'
        url = ('https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/IPVA5016?nult={0}' -f $Nult)
        codigo_oficial = 'IPVA5016 (tabla 59004, operacion 432 IPVA)'
        frecuencia = 'anual'
        unidad = 'porcentaje (variacion anual)'
        variables = 'rent_price_growth_ipva'
        notas = 'Variacion anual del IPVA general. Se conserva la tasa publicada ademas del indice.'
    },
    @{
        id = 'ine_censo_viviendas'
        organismo = 'INE'; subdir = 'ine'
        fichero = 'ine_CENSO1527219_viviendas_censo_2011.json'
        url = 'https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/CENSO1527219?nult=10'
        codigo_oficial = 'CENSO1527219 (tabla 3457, operacion 8 Censos de Poblacion y Viviendas)'
        frecuencia = 'censo (una observacion)'
        unidad = 'viviendas (numero)'
        variables = 'housing_stock_census'
        notas = 'Total de viviendas, total nacional. La tabla accesible por la API wstempus corresponde al Censo 2011 (25.218.536 viviendas), NO al Censo 2021. Se conserva como ancla historica del stock; el stock de 2021 no esta disponible por esta via y queda documentado como carencia.'
    }
)

# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
function Get-Sha256([byte[]]$bytes) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { return ([BitConverter]::ToString($sha.ComputeHash($bytes)) -replace '-', '').ToLowerInvariant() }
    finally { $sha.Dispose() }
}

function Write-JsonFile([string]$path, $obj) {
    $json = $obj | ConvertTo-Json -Depth 20
    [System.IO.File]::WriteAllText($path, $json, (New-Object System.Text.UTF8Encoding($false)))
}

function ConvertFrom-InePeriodStart([int64]$ms) {
    $utc = [DateTimeOffset]::FromUnixTimeMilliseconds($ms)
    $es  = [System.TimeZoneInfo]::FindSystemTimeZoneById('Romance Standard Time')
    return [System.TimeZoneInfo]::ConvertTime($utc, $es).ToString('yyyy-MM-dd')
}

# ---------------------------------------------------------------------------
# Descarga
# ---------------------------------------------------------------------------
$manifest = New-Object System.Collections.ArrayList

foreach ($job in $Jobs) {
    $dest = Join-Path (Join-Path $Core $job.subdir) $job.fichero
    Write-Host ("-> {0}" -f $job.id)

    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $resp = Invoke-WebRequest -Uri $job.url -TimeoutSec 180 -UseBasicParsing
    $sw.Stop()

    $bytes = $resp.RawContentStream.ToArray()
    [System.IO.File]::WriteAllBytes($dest, $bytes)

    $sha  = Get-Sha256 $bytes
    $size = (Get-Item $dest).Length
    $now  = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')

    $meta = [ordered]@{
        grupo                  = 'P0.2 core'
        organismo              = $job.organismo
        indicador              = $job.variables
        codigo_oficial         = $job.codigo_oficial
        fichero                = ('data/raw/core/{0}/{1}' -f $job.subdir, $job.fichero)
        url_peticion           = $job.url
        url_final              = $resp.BaseResponse.ResponseUri.AbsoluteUri
        redirecciones          = if ($resp.BaseResponse.ResponseUri.AbsoluteUri -ne $job.url) { 'si' } else { 'no' }
        fecha_descarga_utc     = $now
        latencia_ms            = $sw.ElapsedMilliseconds
        http_status            = [int]$resp.StatusCode
        tipo_contenido         = [string]$resp.Headers['Content-Type']
        content_encoding       = [string]$resp.Headers['Content-Encoding']
        last_modified          = [string]$resp.Headers['Last-Modified']
        etag                   = [string]$resp.Headers['ETag']
        tamano_bytes           = $size
        sha256                 = $sha
        frecuencia             = $job.frecuencia
        unidad                 = $job.unidad
        notas                  = $job.notas
        primera_observacion    = $null
        ultima_observacion     = $null
        numero_observaciones   = $null
        codificacion_declarada = $null
        codificacion_real      = $null
    }

    if ($job.organismo -eq 'INE') {
        $text = [System.Text.Encoding]::GetEncoding(28591).GetString($bytes)
        $obj  = $text | ConvertFrom-Json
        $serie = if ($obj -is [array]) { $obj[0] } else { $obj }
        $data  = @($serie.Data)
        $meta.numero_observaciones   = $data.Count
        if ($data.Count -gt 0) {
            $meta.primera_observacion = ConvertFrom-InePeriodStart ([int64]$data[0].Fecha)
            $meta.ultima_observacion  = ConvertFrom-InePeriodStart ([int64]$data[-1].Fecha)
        }
        $meta.codificacion_declarada = 'application/json;charset=UTF-8'
        $meta.codificacion_real      = 'ISO-8859-1 / Windows-1252 (los bytes NO son UTF-8; la cabecera HTTP declara UTF-8 de forma incorrecta)'
        $meta.serie_nombre           = $serie.Nombre
        $meta.unidad_declarada_api   = ('FK_Unidad={0}; FK_Escala={1}' -f $serie.FK_Unidad, $serie.FK_Escala)
        $nProv = @($data | Where-Object { $_.FK_TipoDato -eq 2 }).Count
        $meta.estado = if ($nProv -gt 0) { "$nProv observaciones con FK_TipoDato=2 (provisional segun correspondencia con Eurostat); el resto con FK_TipoDato=1." } else { 'Sin FK_TipoDato=2 en la serie descargada.' }
    }
    else {
        $obj = [System.Text.Encoding]::UTF8.GetString($bytes) | ConvertFrom-Json
        $t   = @($obj.dimension.time.category.index.PSObject.Properties | Sort-Object { [int]$_.Value })
        $meta.numero_observaciones = $t.Count
        $meta.primera_observacion  = $t[0].Name
        $meta.ultima_observacion   = $t[-1].Name
        $meta.actualizado_fuente   = $obj.updated
        $meta.codificacion_real    = 'UTF-8'
        $dims = [ordered]@{}
        foreach ($d in $obj.dimension.PSObject.Properties) {
            $dims[$d.Name] = @($d.Value.category.index.PSObject.Properties).Count
        }
        $meta.dimensiones = $dims
        if ($obj.status) {
            $flags = @{}
            foreach ($p in $obj.status.PSObject.Properties) { $f = [string]$p.Value; $flags[$f] = 1 + [int]$flags[$f] }
            $meta.estado = 'Flags por observacion: ' + (($flags.Keys | Sort-Object | ForEach-Object { "$_=$($flags[$_])" }) -join ', ')
        } else {
            $meta.estado = 'Sin flags de estado por observacion en la respuesta.'
        }
    }

    $metaPath = $dest + '.meta.json'
    Write-JsonFile $metaPath $meta

    [void]$manifest.Add([ordered]@{
        id                   = $job.id
        organismo            = $job.organismo
        codigo_oficial       = $job.codigo_oficial
        fichero              = $meta.fichero
        sha256               = $sha
        tamano_bytes         = $size
        numero_observaciones = $meta.numero_observaciones
        primera_observacion  = $meta.primera_observacion
        ultima_observacion   = $meta.ultima_observacion
        http_status          = [int]$resp.StatusCode
        fecha_descarga_utc   = $now
        variables            = $job.variables
    })

    Write-Host ("   {0} bytes | {1} obs | {2}..{3} | sha256={4}" -f $size, $meta.numero_observaciones, $meta.primera_observacion, $meta.ultima_observacion, $sha.Substring(0, 16))
}

Write-JsonFile (Join-Path $Core 'manifest.json') ([ordered]@{
    grupo        = 'P0.2 core'
    generado_utc = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    script       = 'scripts/p0_2_core_descarga.ps1'
    nota         = 'Respuestas originales sin modificar. Los sidecar *.meta.json son metadatos generados. Los datos derivados van en data/processed/core/.'
    descargas    = $manifest
})

Write-Host ''
Write-Host ("Manifiesto: {0}" -f (Join-Path $Core 'manifest.json'))
