#requires -Version 5.1
<#
    P0.1.1.1 - Auditoria independiente del PIB nominal INE vs Eurostat.
    Solo lectura sobre data/raw/pilot. No modifica originales, sidecars ni el
    script de validacion anterior. Genera un CSV derivado en data/validation.
#>

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$Inv = [System.Globalization.CultureInfo]::InvariantCulture

$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Pilot = Join-Path $Root 'data\raw\pilot'
$OutDir = Join-Path $Root 'data\validation'
if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Path $OutDir -Force | Out-Null }

$InePath = Join-Path $Pilot 'ine\ine_CNTR6548_pib_nominal_trimestral.json'
$EuPath  = Join-Path $Pilot 'eurostat\eurostat_namq_10_gdp_ES_B1GQ_CP_MEUR_NSA.json'

function Fail([string]$msg) { throw "AUDITORIA FALLIDA: $msg" }

function Get-MadridDate([int64]$ms) {
    $utc = [DateTimeOffset]::FromUnixTimeMilliseconds($ms)
    $tz  = [System.TimeZoneInfo]::FindSystemTimeZoneById('Romance Standard Time')
    return [System.TimeZoneInfo]::ConvertTime($utc, $tz)
}

function Format-Dec([decimal]$v) { return $v.ToString('0.###############', $Inv) }

# ---------------------------------------------------------------------------
Write-Host '=== 0. Hashes SHA-256 frente a sidecars ===' -ForegroundColor Cyan
$hashResults = @()
foreach ($pair in @(
    @{ raw = $InePath; meta = "$InePath.meta.json"; nombre = 'INE CNTR6548' },
    @{ raw = $EuPath;  meta = "$EuPath.meta.json";  nombre = 'Eurostat namq_10_gdp' }
)) {
    $meta = Get-Content $pair.meta -Raw -Encoding UTF8 | ConvertFrom-Json
    $actual = (Get-FileHash -Algorithm SHA256 -Path $pair.raw).Hash.ToLowerInvariant()
    $size   = (Get-Item $pair.raw).Length
    $okHash = ($actual -eq $meta.sha256)
    $okSize = ($size -eq [int64]$meta.tamano_bytes)
    Write-Host ("  {0,-22} sha256_ok={1} bytes_ok={2} ({3} B)" -f $pair.nombre, $okHash, $okSize, $size)
    Write-Host ("    esperado: {0}" -f $meta.sha256)
    Write-Host ("    obtenido: {0}" -f $actual)
    $hashResults += [pscustomobject]@{ nombre = $pair.nombre; ok = ($okHash -and $okSize); sha = $actual }
    if (-not ($okHash -and $okSize)) { Fail "hash o tamano no coincide para $($pair.nombre)" }
}

# ---------------------------------------------------------------------------
Write-Host ''
Write-Host '=== 1. Lectura y validacion estructural del INE ===' -ForegroundColor Cyan
$ineBytes = [System.IO.File]::ReadAllBytes($InePath)
$ine = [System.Text.Encoding]::GetEncoding(28591).GetString($ineBytes) | ConvertFrom-Json
$ineRows = @($ine.Data)
Write-Host ("  COD={0} | FK_Unidad={1} | FK_Escala={2} | registros={3}" -f $ine.COD, $ine.FK_Unidad, $ine.FK_Escala, $ineRows.Count)
if ($ineRows.Count -ne 127) { Fail "se esperaban 127 registros INE y hay $($ineRows.Count)" }
if ($ine.FK_Unidad -ne 7 -or $ine.FK_Escala -ne 13) { Fail "unidad/escala INE inesperadas" }

$fkToQ = @{ 19 = 1; 20 = 2; 21 = 3; 22 = 4 }
$ineByKey = @{}
$ineMeta = @{}
$ineErrors = @()
$ineWarnings = @()
$naiveUtcMisclassified = @()

foreach ($r in $ineRows) {
    $utc = [DateTimeOffset]::FromUnixTimeMilliseconds([int64]$r.Fecha)
    $d = Get-MadridDate ([int64]$r.Fecha)
    $qFromDate = [int][math]::Ceiling($d.Month / 3.0)
    if (-not $fkToQ.ContainsKey([int]$r.FK_Periodo)) { $ineErrors += "FK_Periodo desconocido: $($r.FK_Periodo)" ; continue }
    $qFromFk = [int]$fkToQ[[int]$r.FK_Periodo]
    $keyDate = '{0}-Q{1}' -f $d.Year, $qFromDate
    $keyFk   = '{0}-Q{1}' -f [int]$r.Anyo, $qFromFk

    if ($d.Day -ne 1 -or ($d.Month % 3) -ne 1) {
        $ineErrors += "fecha no es primer dia de trimestre: $($d.ToString('yyyy-MM-dd HH:mm:ss'))"
    }
    if ($d.Hour -ne 0 -or $d.Minute -ne 0 -or $d.Second -ne 0) {
        $ineWarnings += ("{0}-Q{1}: hora local {2} (epoch {3})" -f $r.Anyo, $qFromFk, $d.ToString('HH:mm:ss'), $r.Fecha)
    }
    if ($keyDate -ne $keyFk) { $ineErrors += "clave fecha=$keyDate != clave Anyo/FK_Periodo=$keyFk" }
    if ($ineByKey.ContainsKey($keyDate)) { $ineErrors += "periodo duplicado: $keyDate" }

    # Clasificacion ingenua en UTC: solo para medir el riesgo de no usar Europe/Madrid.
    $utcKey = '{0}-Q{1}' -f $utc.UtcDateTime.Year, [int][math]::Ceiling($utc.UtcDateTime.Month / 3.0)
    if ($utcKey -ne $keyDate) { $naiveUtcMisclassified += ("{0}: Madrid={1} / UTC={2}" -f $r.Anyo, $keyDate, $utcKey) }

    $ineByKey[$keyDate] = [decimal]$r.Valor
    $ineMeta[$keyDate] = [pscustomobject]@{ tipo = [int]$r.FK_TipoDato; anyo = [int]$r.Anyo; fk = [int]$r.FK_Periodo; fecha = $d }
}

Write-Host ("  errores estructurales: {0}" -f $ineErrors.Count)
foreach ($e in $ineErrors) { Write-Host ("    - {0}" -f $e) }
Write-Host ("  avisos de hora no exacta: {0}" -f $ineWarnings.Count)
foreach ($w in $ineWarnings) { Write-Host ("    - {0}" -f $w) }
Write-Host ("  registros mal clasificados si se usara UTC ingenuo: {0}" -f $naiveUtcMisclassified.Count)
$sampleUtc = @($naiveUtcMisclassified | Select-Object -First 3) + @($naiveUtcMisclassified | Select-Object -Last 3)
foreach ($m in $sampleUtc) { Write-Host ("    - {0}" -f $m) }
if ($naiveUtcMisclassified.Count -gt 6) { Write-Host '    (se muestran solo los 3 primeros y los 3 ultimos)' }
if ($ineErrors.Count -gt 0) { Fail "el INE presenta errores estructurales" }

Write-Host ("  errores estructurales: {0}" -f $ineErrors.Count)
foreach ($e in $ineErrors) { Write-Host ("    - {0}" -f $e) }
if ($ineErrors.Count -gt 0) { Fail "el INE presenta errores estructurales" }

# Consecutividad 1995-Q1 .. 2026-Q3
$expected = @()
for ($y = 1995; $y -le 2026; $y++) {
    for ($q = 1; $q -le 4; $q++) {
        if ($y -eq 2026 -and $q -gt 3) { continue }
        $expected += ('{0}-Q{1}' -f $y, $q)
    }
}
$missingIne = @($expected | Where-Object { -not $ineByKey.ContainsKey($_) })
$extraIne   = @($ineByKey.Keys | Where-Object { $expected -notcontains $_ })
Write-Host ("  rango esperado 1995-Q1..2026-Q3: {0} trimestres | ausentes={1} | sobrantes={2}" -f $expected.Count, $missingIne.Count, $extraIne.Count)
if ($missingIne.Count -gt 0) { Write-Host ("    ausentes: {0}" -f ($missingIne -join ', ')) }
if ($extraIne.Count -gt 0)   { Write-Host ("    sobrantes: {0}" -f ($extraIne -join ', ')) }
if ($missingIne.Count -gt 0 -or $extraIne.Count -gt 0) { Fail "serie INE no consecutiva" }

# ---------------------------------------------------------------------------
Write-Host ''
Write-Host '=== 2. Lectura y validacion estructural de Eurostat ===' -ForegroundColor Cyan
$euBytes = [System.IO.File]::ReadAllBytes($EuPath)
$eu = [System.Text.Encoding]::UTF8.GetString($euBytes) | ConvertFrom-Json
$euDims = @($eu.dimension.PSObject.Properties)
$multi = @($euDims | Where-Object { @($_.Value.category.index.PSObject.Properties).Count -ne 1 -and $_.Name -ne 'time' })
Write-Host ("  id={0} | dimensiones={1} | valores={2}" -f ($eu.id -join ','), $euDims.Count, @($eu.value.PSObject.Properties).Count)
if ($multi.Count -gt 0) { Fail "hay dimensiones con mas de una categoria ademas de time" }

$euDimSummary = foreach ($d in $euDims) {
    $cat = $d.Value.category
    $lab = if ($cat.label) { @($cat.label.PSObject.Properties)[0].Value } else { '' }
    '{0}={1}' -f $d.Name, $lab
}
Write-Host ("  " + ($euDimSummary -join ' | '))
if (@($eu.value.PSObject.Properties).Count -ne 107) { Fail "se esperaban 107 valores Eurostat" }

$timeProps = @($eu.dimension.time.category.index.PSObject.Properties)
$idxToLabel = @{}
$labelToIdx = @{}
foreach ($p in $timeProps) {
    $idx = [int]$p.Value
    $label = [string]$p.Name
    if ($label -notmatch '^\d{4}-Q[1-4]$') { Fail "etiqueta temporal no canonica: $label" }
    if ($idxToLabel.ContainsKey($idx)) { Fail "indice temporal duplicado: $idx" }
    $idxToLabel[$idx] = $label
    $labelToIdx[$label] = $idx
}
if ($timeProps.Count -ne 107) { Fail "dimension time no tiene 107 categorias" }
for ($i = 0; $i -lt 107; $i++) { if (-not $idxToLabel.ContainsKey($i)) { Fail "falta el indice temporal $i" } }

$euValues = @{}
$euStatus = @{}
$euErrors = @()
foreach ($p in $eu.value.PSObject.Properties) {
    $idx = [int]$p.Name
    if (-not $idxToLabel.ContainsKey($idx)) { $euErrors += "indice de valor sin etiqueta: $idx"; continue }
    $euValues[$idxToLabel[$idx]] = [decimal]$p.Value
}
foreach ($p in $eu.status.PSObject.Properties) {
    $idx = [int]$p.Name
    if (-not $idxToLabel.ContainsKey($idx)) { $euErrors += "indice de status sin etiqueta: $idx"; continue }
    $euStatus[$idxToLabel[$idx]] = [string]$p.Value
}
$euMissingVals = @($idxToLabel.Keys | Where-Object { -not $euValues.ContainsKey($idxToLabel[$_]) })
Write-Host ("  valores ausentes: {0} | flags: {1}" -f $euMissingVals.Count, (($euStatus.Values | Group-Object | ForEach-Object { "$($_.Name)=$($_.Count)" }) -join ', '))
if ($euErrors.Count -gt 0) { foreach ($e in $euErrors) { Write-Host ("    - {0}" -f $e) }; Fail "Eurostat estructural" }
if ($euMissingVals.Count -gt 0) { Fail "Eurostat tiene indices sin valor" }

$expectedEu = @()
for ($y = 2000; $y -le 2026; $y++) {
    for ($q = 1; $q -le 4; $q++) {
        if ($y -eq 2026 -and $q -gt 3) { continue }
        $expectedEu += ('{0}-Q{1}' -f $y, $q)
    }
}
$missingEu = @($expectedEu | Where-Object { -not $euValues.ContainsKey($_) })
$extraEu   = @($euValues.Keys | Where-Object { $expectedEu -notcontains $_ })
Write-Host ("  rango esperado 2000-Q1..2026-Q3: {0} trimestres | ausentes={1} | sobrantes={2}" -f $expectedEu.Count, $missingEu.Count, $extraEu.Count)
if ($missingEu.Count -gt 0) { Write-Host ("    ausentes: {0}" -f ($missingEu -join ', ')) }
if ($extraEu.Count -gt 0)   { Write-Host ("    sobrantes: {0}" -f ($extraEu -join ', ')) }
if ($missingEu.Count -gt 0 -or $extraEu.Count -gt 0) { Fail "serie Eurostat no consecutiva" }

# ---------------------------------------------------------------------------
Write-Host ''
Write-Host '=== 3. Union por periodo canonico (no por posicion) ===' -ForegroundColor Cyan
$common = @($euValues.Keys | Sort-Object)
$onlyIne = @($ineByKey.Keys | Where-Object { -not $euValues.ContainsKey($_) } | Sort-Object)
$onlyEu  = @($euValues.Keys | Where-Object { -not $ineByKey.ContainsKey($_) } | Sort-Object)
Write-Host ("  comunes={0} | solo INE={1} | solo Eurostat={2}" -f $common.Count, $onlyIne.Count, $onlyEu.Count)
Write-Host ("  solo INE: {0} .. {1}" -f $onlyIne[0], $onlyIne[-1])
if ($onlyEu.Count -gt 0) { Write-Host ("  solo Eurostat: {0}" -f ($onlyEu -join ', ')) }
if ($common.Count -ne 107) { Fail "no hay 107 periodos comunes" }

# ---------------------------------------------------------------------------
Write-Host ''
Write-Host '=== 4. Comparacion numerica exacta ===' -ForegroundColor Cyan
$rows = @()
$exact = 0
$maxAbs = [decimal]0
$sumAbs = [decimal]0
$maxRel = [decimal]0
$maxAbsPeriod = ''
$maxRelPeriod = ''
$diffCount = 0

foreach ($k in $common) {
    $vi = $ineByKey[$k]
    $ve = $euValues[$k]
    $abs = [System.Math]::Abs($vi - $ve)
    $rel = if ($ve -ne 0) { $abs / [System.Math]::Abs($ve) * 100 } else { [decimal]0 }
    if ($abs -eq 0) { $exact++ } else { $diffCount++ }
    if ($abs -gt $maxAbs) { $maxAbs = $abs; $maxAbsPeriod = $k }
    if ($rel -gt $maxRel) { $maxRel = $rel; $maxRelPeriod = $k }
    $sumAbs += $abs
    $rows += [pscustomobject]@{
        periodo = $k
        ine     = $vi
        eurostat= $ve
        abs     = $abs
        rel_pct = $rel
        tipo    = $ineMeta[$k].tipo
        status  = if ($euStatus.ContainsKey($k)) { $euStatus[$k] } else { '' }
    }
}
$meanAbs = $sumAbs / [decimal]$common.Count
Write-Host ("  coincidencias exactas : {0} de {1}" -f $exact, $common.Count)
Write-Host ("  discrepancias         : {0}" -f $diffCount)
Write-Host ("  diferencia max abs    : {0} M EUR ({1})" -f (Format-Dec $maxAbs), $(if ($maxAbsPeriod) { $maxAbsPeriod } else { 'n/a' }))
Write-Host ("  diferencia media abs  : {0} M EUR" -f (Format-Dec $meanAbs))
Write-Host ("  diferencia max rel    : {0} % ({1})" -f (Format-Dec $maxRel), $(if ($maxRelPeriod) { $maxRelPeriod } else { 'n/a' }))

# ---------------------------------------------------------------------------
Write-Host ''
Write-Host '=== 5. Minimos y maximos ===' -ForegroundColor Cyan
function Get-Extremos($map, [string]$nombre) {
    $minKey = $null; $maxKey = $null
    $minVal = $null; $maxVal = $null
    foreach ($k in $map.Keys) {
        $v = [decimal]$map[$k]
        if ($null -eq $minVal -or $v -lt $minVal) { $minVal = $v; $minKey = $k }
        if ($null -eq $maxVal -or $v -gt $maxVal) { $maxVal = $v; $maxKey = $k }
    }
    $minKeys = @($map.Keys | Where-Object { [decimal]$map[$_] -eq $minVal } | Sort-Object)
    $maxKeys = @($map.Keys | Where-Object { [decimal]$map[$_] -eq $maxVal } | Sort-Object)
    Write-Host ("  {0,-28} min={1,12} en {2,-8} | max={3,12} en {4,-8}" -f $nombre, (Format-Dec $minVal), $minKey, (Format-Dec $maxVal), $maxKey)
    if ($minKeys.Count -gt 1) { Write-Host ("    (empate en minimo: {0})" -f ($minKeys -join ', ')) }
    if ($maxKeys.Count -gt 1) { Write-Host ("    (empate en maximo: {0})" -f ($maxKeys -join ', ')) }
    return [pscustomobject]@{ min = $minVal; minKey = $minKey; max = $maxVal; maxKey = $maxKey }
}

$ineFull = Get-Extremos $ineByKey 'INE serie completa'
$euFull  = Get-Extremos $euValues 'Eurostat serie completa'
$ineCommonMap = @{}; $euCommonMap = @{}
foreach ($k in $common) { $ineCommonMap[$k] = $ineByKey[$k]; $euCommonMap[$k] = $euValues[$k] }
$ineCommon = Get-Extremos $ineCommonMap 'INE periodo comun'
$euCommon  = Get-Extremos $euCommonMap 'Eurostat periodo comun'

# ---------------------------------------------------------------------------
Write-Host ''
Write-Host '=== 6. Valores concretos 2025-Q4 y 2026-Q3 ===' -ForegroundColor Cyan
foreach ($k in @('2025-Q4','2026-Q3')) {
    $vi = $ineByKey[$k]; $ve = $euValues[$k]
    $st = if ($euStatus.ContainsKey($k)) { $euStatus[$k] } else { '(sin flag)' }
    Write-Host ("  {0}: INE={1,10} | Eurostat={2,10} | dif={3,6} | INE tipo={4} | EU status={5}" -f $k, (Format-Dec $vi), (Format-Dec $ve), (Format-Dec ([System.Math]::Abs($vi-$ve))), $ineMeta[$k].tipo, $st)
}

# ---------------------------------------------------------------------------
Write-Host ''
Write-Host '=== 7. Coherencia de flags provisionales ===' -ForegroundColor Cyan
$ineProv = @($common | Where-Object { $ineMeta[$_].tipo -eq 2 } | Sort-Object)
$euProv  = @($common | Where-Object { $euStatus.ContainsKey($_) -and $euStatus[$_] -eq 'p' } | Sort-Object)
Write-Host ("  INE FK_TipoDato=2: {0} -> {1} .. {2}" -f $ineProv.Count, $ineProv[0], $ineProv[-1])
Write-Host ("  Eurostat 'p'      : {0} -> {1} .. {2}" -f $euProv.Count, $euProv[0], $euProv[-1])
$sameProv = (@(Compare-Object $ineProv $euProv).Count -eq 0)
Write-Host ("  conjuntos identicos: {0}" -f $sameProv)

# ---------------------------------------------------------------------------
Write-Host ''
Write-Host '=== 8. Comprobaciones adicionales ===' -ForegroundColor Cyan
$ineFullVals = @($ineByKey.Values)
$euFullVals = @($euValues.Values)
Write-Host ("  INE: negativos={0} | nulos={1} | secretos={2}" -f @($ineRows | Where-Object { $_.Valor -lt 0 }).Count, @($ineRows | Where-Object { $null -eq $_.Valor }).Count, @($ineRows | Where-Object { $_.Secreto -eq $true }).Count)
Write-Host ("  suma |diferencias| = {0}" -f (Format-Dec $sumAbs))
Write-Host ("  suma valores INE = {0} | suma valores Eurostat = {1}" -f (Format-Dec (($ineFullVals | Measure-Object -Sum).Sum)), (Format-Dec (($euFullVals | Measure-Object -Sum).Sum)))

# Duplicados explicitos por clave
$dupIne = @($ineByKey.Keys | Group-Object | Where-Object { $_.Count -gt 1 })
$dupEu  = @($euValues.Keys | Group-Object | Where-Object { $_.Count -gt 1 })
Write-Host ("  duplicados por clave: INE={0} Eurostat={1}" -f $dupIne.Count, $dupEu.Count)

# ---------------------------------------------------------------------------
Write-Host ''
Write-Host '=== 9. Exportacion CSV derivada ===' -ForegroundColor Cyan
$csvPath = Join-Path $OutDir 'pib_nominal_ine_vs_eurostat_107_trimestres.csv'
$csvRows = foreach ($r in $rows) {
    [pscustomobject][ordered]@{
        periodo                        = $r.periodo
        ine_valor_millones_eur         = Format-Dec $r.ine
        eurostat_valor_millones_eur    = Format-Dec $r.eurostat
        diferencia_abs_millones_eur    = Format-Dec $r.abs
        diferencia_relativa_pct        = Format-Dec $r.rel_pct
        ine_fk_tipodato                = $r.tipo
        eurostat_status                = $r.status
    }
}
$csvRows | Export-Csv -Path $csvPath -NoTypeInformation -Encoding UTF8
Write-Host ("  escrito: {0} ({1} filas)" -f $csvPath, $rows.Count)

# ---------------------------------------------------------------------------
Write-Host ''
Write-Host '=== 10. Veredicto de la auditoria ===' -ForegroundColor Cyan
$checks = [ordered]@{
    '127 registros INE'                 = ($ineRows.Count -eq 127)
    '107 registros Eurostat'            = (@($eu.value.PSObject.Properties).Count -eq 107)
    'Sin duplicados INE'                = ($dupIne.Count -eq 0)
    'Sin duplicados Eurostat'           = ($dupEu.Count -eq 0)
    'Sin huecos INE'                    = ($missingIne.Count -eq 0)
    'Sin huecos Eurostat'               = ($missingEu.Count -eq 0)
    '107 periodos comunes'              = ($common.Count -eq 107)
    '107 coincidencias exactas'         = ($exact -eq 107 -and $diffCount -eq 0)
    'Hashes correctos'                  = (@($hashResults | Where-Object { -not $_.ok }).Count -eq 0)
    'Flags provisionales coincidentes'  = $sameProv
}
foreach ($k in $checks.Keys) { Write-Host ("  {0,-34} {1}" -f $k, $checks[$k]) }
$allOk = (@($checks.Values | Where-Object { $_ -ne $true }).Count -eq 0)
Write-Host ''
if ($allOk) { Write-Host '  RESULTADO: VALIDACION SUPERADA' -ForegroundColor Green }
else { Write-Host '  RESULTADO: VALIDACION FALLIDA' -ForegroundColor Red }
