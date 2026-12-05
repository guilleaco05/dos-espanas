#requires -Version 5.1
<#
    P0.1.1 - Validacion del piloto de adquisicion.
    Solo lectura sobre data/raw/pilot. No escribe ni transforma datos.
    Salida por consola para su traslado al informe.
#>

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$Root  = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Pilot = Join-Path $Root 'data\raw\pilot'

function Read-Text([string]$rel, [string]$enc) {
    $p = Join-Path $Pilot $rel
    $b = [System.IO.File]::ReadAllBytes($p)
    if ($enc -eq 'latin1') { return [System.Text.Encoding]::GetEncoding(28591).GetString($b) }
    return [System.Text.Encoding]::UTF8.GetString($b)
}

function ConvertFrom-InePeriodStart([int64]$ms) {
    $utc = [DateTimeOffset]::FromUnixTimeMilliseconds($ms)
    $es  = [System.TimeZoneInfo]::FindSystemTimeZoneById('Romance Standard Time')
    return [System.TimeZoneInfo]::ConvertTime($utc, $es).ToString('yyyy-MM-dd')
}

Write-Host '=== 1. INE CNTR6548: integridad de la serie ===' -ForegroundColor Cyan
$ine = (Read-Text 'ine\ine_CNTR6548_pib_nominal_trimestral.json' 'latin1') | ConvertFrom-Json
$rows = @($ine.Data)
$periods = $rows | ForEach-Object { ConvertFrom-InePeriodStart ([int64]$_.Fecha) }
$dup = $periods | Group-Object | Where-Object { $_.Count -gt 1 }
$nulls = @($rows | Where-Object { $null -eq $_.Valor }).Count
$secret = @($rows | Where-Object { $_.Secreto -eq $true }).Count
Write-Host ("  observaciones          : {0}" -f $rows.Count)
Write-Host ("  primera / ultima       : {0} / {1}" -f $periods[0], $periods[-1])
Write-Host ("  periodos duplicados    : {0}" -f @($dup).Count)
Write-Host ("  valores nulos          : {0}" -f $nulls)
Write-Host ("  marcados 'Secreto'     : {0}" -f $secret)
Write-Host ("  valores negativos      : {0}" -f @($rows | Where-Object { $_.Valor -lt 0 }).Count)
Write-Host ("  min / max              : {0} / {1}" -f ($rows | Measure-Object Valor -Minimum).Minimum, ($rows | Measure-Object Valor -Maximum).Maximum)
Write-Host ("  FK_TipoDato distintos  : {0}" -f (($rows | Select-Object -ExpandProperty FK_TipoDato -Unique) -join ','))

Write-Host ''
Write-Host '=== 2. Eurostat namq_10_gdp: integridad ===' -ForegroundColor Cyan
$eu = (Read-Text 'eurostat\eurostat_namq_10_gdp_ES_B1GQ_CP_MEUR_NSA.json' 'utf8') | ConvertFrom-Json
$timeIdx = $eu.dimension.time.category.index.PSObject.Properties
$euMap = @{}
foreach ($p in $eu.value.PSObject.Properties) {
    $k = [int]$p.Name
    $lab = ($timeIdx | Where-Object { [int]$_.Value -eq $k }).Name
    $euMap[$lab] = [double]$p.Value
}
$euStatus = @{}
if ($eu.status) { foreach ($p in $eu.status.PSObject.Properties) { $euStatus[[int]$p.Name] = [string]$p.Value } }
$timeSorted = @($timeIdx | Sort-Object { [int]$_.Value })
Write-Host ("  observaciones          : {0}" -f $euMap.Count)
Write-Host ("  primera / ultima       : {0} / {1}" -f $timeSorted[0].Name, $timeSorted[-1].Name)
Write-Host ("  valores ausentes       : {0}" -f ($euMap.Count - @($eu.value.PSObject.Properties).Count))
Write-Host ("  flags de estado        : {0}" -f (($euStatus.Values | Group-Object | ForEach-Object { "$($_.Name)=$($_.Count)" }) -join ', '))
if ($euStatus.Count -gt 0) {
    $flagPeriods = foreach ($k in ($euStatus.Keys | Sort-Object)) {
        $target = $k
        ($timeIdx | Where-Object { [int]$_.Value -eq $target }).Name
    }
    Write-Host ("  periodos con flag      : {0} .. {1}" -f $flagPeriods[0], $flagPeriods[-1])
}
Write-Host ("  actualizado por fuente : {0}" -f $eu.updated)

Write-Host ''
Write-Host '=== 3. Contraste INE vs Eurostat (PIB nominal trimestral) ===' -ForegroundColor Cyan
$ineMap = @{}
foreach ($r in $rows) {
    $d = [datetime]::ParseExact((ConvertFrom-InePeriodStart ([int64]$r.Fecha)), 'yyyy-MM-dd', $null)
    $q = [int][math]::Ceiling($d.Month / 3)
    $ineMap[('{0}-Q{1}' -f $d.Year, $q)] = [double]$r.Valor
}
$common = $ineMap.Keys | Where-Object { $euMap.ContainsKey($_) } | Sort-Object
$diffs = foreach ($k in $common) { [math]::Abs($ineMap[$k] - $euMap[$k]) }
Write-Host ("  trimestres comparables : {0}  ({1} .. {2})" -f @($common).Count, $common[0], $common[-1])
Write-Host ("  diferencia maxima abs  : {0} millones EUR" -f ($diffs | Measure-Object -Maximum).Maximum)
Write-Host ("  diferencia media abs   : {0:N4}" -f (($diffs | Measure-Object -Average).Average))
Write-Host ("  coinciden exactamente  : {0} de {1}" -f @($diffs | Where-Object { $_ -eq 0 }).Count, @($common).Count)

Write-Host ''
Write-Host '=== 4. Banco de Espana: integridad ===' -ForegroundColor Cyan
$bdeA = @((Read-Text 'bde\bde_DANPDE2010_P00000_PS_APU_deuda_pde_anual.json' 'utf8') | ConvertFrom-Json)[0]
$bdeQ = @((Read-Text 'bde\bde_DTNPDE2010_P00000_PS_APU_deuda_pde_trimestral.json' 'utf8') | ConvertFrom-Json)[0]
Write-Host ("  anual     : {0} obs | {1} .. {2} | simbolo '{3}'" -f @($bdeA.fechas).Count, ([datetime]$bdeA.fechaInicio).ToString('yyyy-MM-dd'), ([datetime]$bdeA.fechaFin).ToString('yyyy-MM-dd'), $bdeA.simbolo)
Write-Host ("  trimestral: {0} obs | {1} .. {2} | simbolo '{3}'" -f @($bdeQ.fechas).Count, ([datetime]$bdeQ.fechaInicio).ToString('yyyy-MM-dd'), ([datetime]$bdeQ.fechaFin).ToString('yyyy-MM-dd'), $bdeQ.simbolo)
$bdeADates = @($bdeA.fechas | ForEach-Object { ([datetime]$_).Year })
$bdeAValues = @($bdeA.valores)
Write-Host ("  anual - duplicados     : {0}" -f @($bdeADates | Group-Object | Where-Object { $_.Count -gt 1 }).Count)
Write-Host ("  anual - nulos          : {0}" -f @($bdeAValues | Where-Object { $null -eq $_ }).Count)
Write-Host ("  trimestral - nulos     : {0}" -f @(@($bdeQ.valores) | Where-Object { $null -eq $_ }).Count)
$bdeMap = @{}
for ($i = 0; $i -lt $bdeADates.Count; $i++) { $bdeMap[[string]$bdeADates[$i]] = [double]$bdeAValues[$i] }

Write-Host ''
Write-Host '=== 5. Contraste BdE vs Eurostat (deuda PDE anual) ===' -ForegroundColor Cyan
$euD = (Read-Text 'eurostat\eurostat_gov_10dd_edpt1_ES_S13_GD_MIO_EUR.json' 'utf8') | ConvertFrom-Json
$euDIdx = $euD.dimension.time.category.index.PSObject.Properties
$euDMap = @{}
foreach ($p in $euD.value.PSObject.Properties) {
    $k = [int]$p.Name
    $lab = ($euDIdx | Where-Object { [int]$_.Value -eq $k }).Name
    $euDMap[$lab] = [double]$p.Value
}
$euDStatus = @{}
if ($euD.status) { foreach ($p in $euD.status.PSObject.Properties) { $euDStatus[[int]$p.Name] = [string]$p.Value } }
$euDSorted = @($euDIdx | Sort-Object { [int]$_.Value })
Write-Host ("  Eurostat obs / rango   : {0} | {1} .. {2}" -f $euDMap.Count, $euDSorted[0].Name, $euDSorted[-1].Name)
Write-Host ("  Eurostat flags         : {0}" -f (($euDStatus.Values | Group-Object | ForEach-Object { "$($_.Name)=$($_.Count)" }) -join ', '))
$commonD = $bdeMap.Keys | Where-Object { $euDMap.ContainsKey($_) } | Sort-Object
$diffsD = foreach ($k in $commonD) { [math]::Abs($bdeMap[$k] - $euDMap[$k]) }
Write-Host ("  anios comparables      : {0}  ({1} .. {2})" -f @($commonD).Count, $commonD[0], $commonD[-1])
Write-Host ("  diferencia maxima abs  : {0} millones EUR" -f ($diffsD | Measure-Object -Maximum).Maximum)
Write-Host ("  diferencia media abs   : {0:N2}" -f (($diffsD | Measure-Object -Average).Average))
foreach ($y in @('2000','2007','2012','2020','2025')) {
    if ($bdeMap.ContainsKey($y) -and $euDMap.ContainsKey($y)) {
        Write-Host ("    {0}: BdE={1,12:N0}  Eurostat={2,12:N1}  dif={3:N1}" -f $y, $bdeMap[$y], $euDMap[$y], ($bdeMap[$y] - $euDMap[$y]))
    }
}

Write-Host ''
Write-Host '=== 6. Coherencia interna BdE: trimestral vs anual (ambas en millones EUR) ===' -ForegroundColor Cyan
Write-Host ("  primeras fechas trimestrales: {0}" -f ((@($bdeQ.fechas)[0..3] | ForEach-Object { ([datetime]$_).ToString('yyyy-MM-dd') }) -join ', '))
Write-Host ("  ultimas fechas trimestrales : {0}" -f ((@($bdeQ.fechas)[-4..-1] | ForEach-Object { ([datetime]$_).ToString('yyyy-MM-dd') }) -join ', '))
$qMap = @{}
for ($i = 0; $i -lt @($bdeQ.fechas).Count; $i++) {
    $d = [datetime]$bdeQ.fechas[$i]
    if ($d.Month -eq 10) { $qMap[[string]$d.Year] = [double]@($bdeQ.valores)[$i] }
}
$checked = 0; $maxRel = 0.0
foreach ($k in $qMap.Keys) {
    if ($bdeMap.ContainsKey($k) -and $bdeMap[$k] -ne 0) {
        $rel = [math]::Abs($qMap[$k] - $bdeMap[$k]) / $bdeMap[$k]
        if ($rel -gt $maxRel) { $maxRel = $rel }
        $checked++
    }
}
Write-Host ("  cierres comparados (fecha 01-10 = stock a 31-12): {0}" -f $checked)
Write-Host ("  desviacion relativa max: {0:P6}" -f $maxRel)
Write-Host ("  ejemplo 2025: trimestral 2025-10-01={0:N0} | anual={1:N0}" -f $qMap['2025'], $bdeMap['2025'])
Write-Host ("  ultimo stock trimestral : {0} = {1:N0} M EUR" -f ([datetime]$bdeQ.fechas[0]).ToString('yyyy-MM-dd'), [double]@($bdeQ.valores)[0])

Write-Host ''
Write-Host '=== 7. Dominios de origen (de los sidecar) ===' -ForegroundColor Cyan
Get-ChildItem -Path $Pilot -Recurse -Filter '*.meta.json' | ForEach-Object {
    $m = Get-Content $_.FullName -Raw | ConvertFrom-Json
    $host_ = ([uri]$m.url_final).Host
    $shaOk = (Get-FileHash -Algorithm SHA256 -Path (Join-Path $Root $m.fichero)).Hash.ToLowerInvariant() -eq $m.sha256
    Write-Host ("  {0,-58} host={1,-22} sha256_ok={2} bytes_ok={3}" -f $m.fichero.Split('/')[-1], $host_, $shaOk, ((Get-Item (Join-Path $Root $m.fichero)).Length -eq $m.tamano_bytes))
}
