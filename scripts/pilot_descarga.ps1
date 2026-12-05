#requires -Version 5.1
<#
    P0.1.1 - Piloto de adquisicion de datos oficiales (INE, Banco de Espana, Eurostat)
    ---------------------------------------------------------------------------------
    Objetivo: descargar un numero reducido de series oficiales, guardar la respuesta
    EXACTA (bytes sin modificar) y generar un sidecar de metadatos con SHA-256.

    Reglas aplicadas:
      - No se transforma, limpia ni agrega ningun dato.
      - No se sustituyen valores ausentes.
      - Solo se usan endpoints oficiales de los tres organismos.
      - Cada fichero descargado va acompanado de <fichero>.meta.json.

    Uso:  powershell -ExecutionPolicy Bypass -File scripts\pilot_descarga.ps1
#>

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$Root  = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Pilot = Join-Path $Root 'data\raw\pilot'

foreach ($d in @('ine', 'bde', 'eurostat')) {
    $p = Join-Path $Pilot $d
    if (-not (Test-Path $p)) { New-Item -ItemType Directory -Path $p -Force | Out-Null }
}

# ---------------------------------------------------------------------------
# Definicion de trabajos de descarga
# ---------------------------------------------------------------------------
$Jobs = @(
    @{
        id             = 'ine_gdp_nominal_q'
        organismo      = 'INE'
        subdir         = 'ine'
        fichero        = 'ine_CNTR6548_pib_nominal_trimestral.json'
        url            = 'https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/CNTR6548?nult=200'
        indicador      = 'gdp_nominal'
        codigo_oficial = 'CNTR6548 (tabla INE 67823, operacion 237)'
        frecuencia     = 'trimestral'
        unidad         = 'millones de euros (FK_Unidad=7 Euros; FK_Escala=13 Millones 1E6)'
        estado         = 'no declarado por la API; ver notas'
        notas          = 'Serie "PIB a precios de mercado. Dato base. Precios corrientes. Datos no ajustados de estacionalidad y calendario". API INEbase OpenAPI v3 (wstempus). nult=200 devuelve la serie completa (127 obs). El parametro sin nult o nult=0 devuelve HTTP 404/500.'
    },
    @{
        id             = 'ine_tabla_67823_series'
        organismo      = 'INE'
        subdir         = 'ine'
        fichero        = 'ine_tabla_67823_metadatos_series.json'
        url            = 'https://servicios.ine.es/wstempus/js/ES/SERIES_TABLA/67823'
        indicador      = 'metadatos de tabla (soporte de gdp_nominal)'
        codigo_oficial = 'tabla INE 67823 - PIB pm Demanda (Precios corrientes)'
        frecuencia     = 'trimestral (234 series en la tabla)'
        unidad         = 'mixta: niveles (Euros) y tasas'
        estado         = 'no aplica (metadatos)'
        notas          = 'Listado oficial de las 234 series de la tabla con Id, COD, FK_Unidad, FK_Escala y nombre completo.'
    },
    @{
        id             = 'ine_catalogo_unidades'
        organismo      = 'INE'
        subdir         = 'ine'
        fichero        = 'ine_catalogo_unidades.json'
        url            = 'https://servicios.ine.es/wstempus/js/ES/UNIDADES'
        indicador      = 'catalogo de unidades (soporte)'
        codigo_oficial = 'UNIDADES'
        frecuencia     = 'no aplica'
        unidad         = 'no aplica'
        estado         = 'no aplica (catalogo)'
        notas          = 'Necesario para interpretar FK_Unidad=7 (Euros) y FK_Unidad=135 (Tasas).'
    },
    @{
        id             = 'ine_catalogo_escalas'
        organismo      = 'INE'
        subdir         = 'ine'
        fichero        = 'ine_catalogo_escalas.json'
        url            = 'https://servicios.ine.es/wstempus/js/ES/ESCALAS'
        indicador      = 'catalogo de escalas (soporte)'
        codigo_oficial = 'ESCALAS'
        frecuencia     = 'no aplica'
        unidad         = 'no aplica'
        estado         = 'no aplica (catalogo)'
        notas          = 'Necesario para interpretar FK_Escala=13 (Millones, factor 1E6).'
    },
    @{
        id             = 'bde_debt_pde_annual'
        organismo      = 'Banco de Espana'
        subdir         = 'bde'
        fichero        = 'bde_DANPDE2010_P00000_PS_APU_deuda_pde_anual.json'
        url            = 'https://app.bde.es/bierest/resources/srdatosapp/listaSeries?idioma=es&series=DANPDE2010_P00000_PS_APU&rango=MAX'
        indicador      = 'general_government_debt_pde_nominal'
        codigo_oficial = 'DANPDE2010_P00000_PS_APU'
        frecuencia     = 'anual'
        unidad         = 'millones de euros (exponente 6)'
        estado         = 'FINAL (segun catalogo de series del BdE)'
        notas          = 'PDE (SEC 2010). AAPP. Deuda PDE. Total. Serie anual BE_2_9.2. Codigo localizado en el catalogo oficial catalogo_be.csv (columna "Nombre de la serie "), no inferido.'
    },
    @{
        id             = 'bde_debt_pde_quarterly'
        organismo      = 'Banco de Espana'
        subdir         = 'bde'
        fichero        = 'bde_DTNPDE2010_P00000_PS_APU_deuda_pde_trimestral.json'
        url            = 'https://app.bde.es/bierest/resources/srdatosapp/listaSeries?idioma=es&series=DTNPDE2010_P00000_PS_APU&rango=MAX'
        indicador      = 'general_government_debt_pde_nominal (stock trimestral)'
        codigo_oficial = 'DTNPDE2010_P00000_PS_APU'
        frecuencia     = 'trimestral'
        unidad         = 'millones de euros (declarado por los metadatos de la API)'
        estado         = 'FINAL (segun catalogo de series del BdE)'
        notas          = 'PDE (SEC 2010). AAPP. Deuda PDE. Total. Serie trimestral BE_11_1.11. DISCREPANCIA DE UNIDAD: el catalogo CSV catalogo_be.csv declara exponente 3 ("Miles de euros") para este mismo codigo, mientras que los metadatos de la API declaran "Millones de euros". Las observaciones (1.762.936 en 2026-T2) solo son coherentes con millones de euros. La fecha de cada observacion es el primer dia del trimestre cuyo cierre mide el stock: 2025-10-01 = deuda a 31-12-2025.'
    },
    @{
        id             = 'eurostat_gdp_nominal_q'
        organismo      = 'Eurostat'
        subdir         = 'eurostat'
        fichero        = 'eurostat_namq_10_gdp_ES_B1GQ_CP_MEUR_NSA.json'
        url            = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/namq_10_gdp?format=JSON&lang=EN&geo=ES&na_item=B1GQ&unit=CP_MEUR&s_adj=NSA&sinceTimePeriod=2000-Q1'
        indicador      = 'eu_gdp_components / gdp_nominal (contraste)'
        codigo_oficial = 'namq_10_gdp'
        frecuencia     = 'trimestral'
        unidad         = 'CP_MEUR = million euro, current prices'
        estado         = 'flags por observacion en el campo "status" de la respuesta'
        notas          = 'PIB a precios de mercado (B1GQ), precios corrientes, millones de euros, sin ajuste estacional (NSA), Espana. JSON-stat 2.0.'
    },
    @{
        id             = 'eurostat_debt_pde_annual'
        organismo      = 'Eurostat'
        subdir         = 'eurostat'
        fichero        = 'eurostat_gov_10dd_edpt1_ES_S13_GD_MIO_EUR.json'
        url            = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/gov_10dd_edpt1?format=JSON&lang=EN&geo=ES&na_item=GD&unit=MIO_EUR&sector=S13&sinceTimePeriod=2000'
        indicador      = 'general_government_debt_pde_nominal (contraste)'
        codigo_oficial = 'gov_10dd_edpt1'
        frecuencia     = 'anual'
        unidad         = 'MIO_EUR = million euro'
        estado         = 'flags por observacion en el campo "status"'
        notas          = 'Deuda bruta consolidada de las AAPP (GD), sector S.13, millones de euros, Espana.'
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
    $json = $obj | ConvertTo-Json -Depth 12
    [System.IO.File]::WriteAllText($path, $json, (New-Object System.Text.UTF8Encoding($false)))
}

# Interpretacion de fechas INE: epoch ms en hora local de Madrid (Europe/Madrid).
# El instante corresponde a las 00:00 del primer dia del trimestre en hora peninsular.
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
    $dest = Join-Path (Join-Path $Pilot $job.subdir) $job.fichero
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
        piloto                = 'P0.1.1'
        organismo             = $job.organismo
        indicador             = $job.indicador
        codigo_oficial        = $job.codigo_oficial
        fichero               = ('data/raw/pilot/{0}/{1}' -f $job.subdir, $job.fichero)
        url_peticion          = $job.url
        url_final             = $resp.BaseResponse.ResponseUri.AbsoluteUri
        redirecciones         = if ($resp.BaseResponse.ResponseUri.AbsoluteUri -ne $job.url) { 'si' } else { 'no' }
        fecha_descarga_utc    = $now
        latencia_ms           = $sw.ElapsedMilliseconds
        http_status           = [int]$resp.StatusCode
        tipo_contenido        = [string]$resp.Headers['Content-Type']
        content_encoding      = [string]$resp.Headers['Content-Encoding']
        last_modified         = [string]$resp.Headers['Last-Modified']
        etag                  = [string]$resp.Headers['ETag']
        tamano_bytes          = $size
        sha256                = $sha
        frecuencia            = $job.frecuencia
        unidad                = $job.unidad
        estado                = $job.estado
        notas                 = $job.notas
        primera_observacion   = $null
        ultima_observacion    = $null
        numero_observaciones  = $null
        codificacion_declarada = $null
        codificacion_real     = $null
    }

    # --- Extraccion de metadatos especificos por organismo (solo lectura) ---
    switch ($job.id) {

        'ine_gdp_nominal_q' {
            $text = [System.Text.Encoding]::GetEncoding(28591).GetString($bytes)
            $obj  = $text | ConvertFrom-Json
            $data = @($obj.Data)
            $meta.numero_observaciones = $data.Count
            $meta.primera_observacion  = ConvertFrom-InePeriodStart ([int64]$data[0].Fecha)
            $meta.ultima_observacion   = ConvertFrom-InePeriodStart ([int64]$data[-1].Fecha)
            $meta.codificacion_declarada = 'application/json;charset=UTF-8'
            $meta.codificacion_real      = 'ISO-8859-1 / Windows-1252 (los bytes NO son UTF-8; la cabecera HTTP declara UTF-8 de forma incorrecta)'
            $nProv = @($data | Where-Object { $_.FK_TipoDato -eq 2 }).Count
            $nDef  = @($data | Where-Object { $_.FK_TipoDato -eq 1 }).Count
            $meta.estado = ("{0} observaciones con FK_TipoDato=1 (definitivo) y {1} con FK_TipoDato=2. Las 11 observaciones con FK_TipoDato=2 son exactamente 2024-T1..2026-T3, las mismas que Eurostat marca con flag 'p' (provisional). La API no publica lista de codigos de FK_TipoDato." -f $nDef, $nProv)
        }

        'bde_debt_pde_annual' {
            $obj = [System.Text.Encoding]::UTF8.GetString($bytes) | ConvertFrom-Json
            $s   = @($obj)[0]
            $meta.numero_observaciones = @($s.fechas).Count
            $meta.ultima_observacion   = ([datetime]$s.fechaFin).ToString('yyyy-MM-dd')
            $meta.primera_observacion  = ([datetime]$s.fechaInicio).ToString('yyyy-MM-dd')
            $meta.codificacion_real    = 'UTF-8'
            $meta.metadatos_api        = $s.informacion
            $u = ($s.informacion | Where-Object { $_.titulo -match 'Unidades' }).descripcion
            if ($u) { $meta.unidad_declarada_api = $u }
            $meta.estado = 'Sin flag de estado por observacion en la respuesta JSON. El catalogo oficial de series declara la serie como FINAL.'
        }

        'bde_debt_pde_quarterly' {
            $obj = [System.Text.Encoding]::UTF8.GetString($bytes) | ConvertFrom-Json
            $s   = @($obj)[0]
            $meta.numero_observaciones = @($s.fechas).Count
            $meta.ultima_observacion   = ([datetime]$s.fechaFin).ToString('yyyy-MM-dd')
            $meta.primera_observacion  = ([datetime]$s.fechaInicio).ToString('yyyy-MM-dd')
            $meta.codificacion_real    = 'UTF-8'
            $meta.metadatos_api        = $s.informacion
            $u = ($s.informacion | Where-Object { $_.titulo -match 'Unidades' }).descripcion
            if ($u) { $meta.unidad_declarada_api = $u }
            $meta.estado = 'Sin flag de estado por observacion en la respuesta JSON. El catalogo oficial de series declara la serie como FINAL.'
            $meta.aviso_fechas = 'La fecha de cada observacion es el primer dia del trimestre cuyo cierre mide el stock (2025-10-01 = deuda a 31-12-2025). Verificado: el valor de 2025-10-01 coincide exactamente con la serie anual 2025.'
        }

        'eurostat_gdp_nominal_q' {
            $obj = [System.Text.Encoding]::UTF8.GetString($bytes) | ConvertFrom-Json
            $t   = @($obj.dimension.time.category.index.PSObject.Properties | Sort-Object { [int]$_.Value })
            $meta.numero_observaciones = $t.Count
            $meta.primera_observacion  = $t[0].Name
            $meta.ultima_observacion   = $t[-1].Name
            $meta.actualizado_fuente   = $obj.updated
            $meta.codificacion_real    = 'UTF-8'
            $flags = @{}
            if ($obj.status) { foreach ($p in $obj.status.PSObject.Properties) { $f = [string]$p.Value; $flags[$f] = 1 + [int]$flags[$f] } }
            if ($flags.Count -gt 0) {
                $firstFlag = ($t | Where-Object { [int]$_.Value -eq (@($obj.status.PSObject.Properties | ForEach-Object { [int]$_.Name }) | Measure-Object -Minimum).Minimum }).Name
                $meta.estado = ("Flags de Eurostat por observacion: {0}. Los {1} trimestres marcados 'p' (provisional) son {2}..{3}; el resto no lleva flag." -f (($flags.Keys | ForEach-Object { "$_=$($flags[$_])" }) -join ', '), $flags['p'], $firstFlag, $t[-1].Name)
            } else { $meta.estado = 'Sin flags de estado en la respuesta.' }
        }

        'eurostat_debt_pde_annual' {
            $obj = [System.Text.Encoding]::UTF8.GetString($bytes) | ConvertFrom-Json
            $t   = @($obj.dimension.time.category.index.PSObject.Properties | Sort-Object { [int]$_.Value })
            $meta.numero_observaciones = $t.Count
            $meta.primera_observacion  = $t[0].Name
            $meta.ultima_observacion   = $t[-1].Name
            $meta.actualizado_fuente   = $obj.updated
            $meta.codificacion_real    = 'UTF-8'
            if ($obj.status) { $meta.estado = 'Con flags de estado por observacion (ver campo status de la respuesta).' }
            else { $meta.estado = 'Sin flags de estado en la respuesta: ninguna observacion se declara provisional.' }
        }

        'ine_tabla_67823_series' {
            $obj = [System.Text.Encoding]::GetEncoding(28591).GetString($bytes) | ConvertFrom-Json
            $meta.numero_observaciones = @($obj).Count
            $meta.codificacion_real    = 'ISO-8859-1 / Windows-1252'
        }
    }

    $metaPath = $dest + '.meta.json'
    Write-JsonFile $metaPath $meta

    [void]$manifest.Add([ordered]@{
        id                    = $job.id
        organismo             = $job.organismo
        codigo_oficial        = $job.codigo_oficial
        fichero               = $meta.fichero
        sha256                = $sha
        tamano_bytes          = $size
        numero_observaciones  = $meta.numero_observaciones
        primera_observacion   = $meta.primera_observacion
        ultima_observacion    = $meta.ultima_observacion
        http_status           = [int]$resp.StatusCode
        fecha_descarga_utc    = $now
    })

    Write-Host ("   {0} bytes | {1} obs | sha256={2}" -f $size, $meta.numero_observaciones, $sha.Substring(0, 16))
}

Write-JsonFile (Join-Path $Pilot 'manifest.json') ([ordered]@{
    piloto          = 'P0.1.1'
    generado_utc    = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    script          = 'scripts/pilot_descarga.ps1'
    nota            = 'Los ficheros de data/raw/pilot son respuestas originales sin modificar. Los sidecar *.meta.json son metadatos generados, no datos.'
    descargas       = $manifest
})

Write-Host ''
Write-Host ("Manifiesto: {0}" -f (Join-Path $Pilot 'manifest.json'))
