# Otero Realm :: monitor en consola (via sin Python ni navegador)
# Muestra cada N segundos: estado del servidor, jugadores, avisos de lag ("Can't keep up"), CPU, frecuencia, RAM y paginacion.
# Solo lee logs/latest.log (de forma incremental) y contadores de Windows: no usa RCON, no abre puertos, no escribe nada.
# Uso: MONITOR-CONSOLA.bat [segundos]   (por defecto 10)   |   Ctrl+C para salir
param([int]$Intervalo = 10)
$ErrorActionPreference = 'SilentlyContinue'
$Raiz = Split-Path -Parent $PSScriptRoot
$Log = Join-Path $Raiz 'logs\latest.log'
$Host.UI.RawUI.WindowTitle = 'Otero Realm - monitor'

$pos = 0L; $estado = 'apagado'; $jug = New-Object 'System.Collections.Generic.HashSet[string]'
$lags = New-Object System.Collections.ArrayList      # [hora, ms] de cada "Can't keep up" de esta sesion
$ultimoLag = $null; $listoA = $null

function Read-LogNuevo {
  # Lee solo lo agregado desde la ultima vez; si el archivo se reemplazo (nuevo arranque), empieza de cero.
  if (-not (Test-Path $Log)) { return @() }
  $fs = [IO.File]::Open($Log, 'Open', 'Read', 'ReadWrite,Delete')
  try {
    if ($fs.Length -lt $script:pos) { $script:pos = 0; Reset-Sesion }
    $fs.Seek($script:pos, 'Begin') | Out-Null
    $sr = New-Object IO.StreamReader($fs, [Text.Encoding]::UTF8)
    $txt = $sr.ReadToEnd(); $script:pos = $fs.Position
  } finally { $fs.Close() }
  if (-not $txt) { return @() }
  return $txt -split "`r?`n"
}
function Reset-Sesion { $script:jug.Clear(); $script:lags.Clear(); $script:ultimoLag = $null; $script:listoA = $null; $script:estado = 'arrancando' }

function Update-Estado($lineas) {
  foreach ($l in $lineas) {
    if ($l -match 'Loading Minecraft .* with Fabric Loader') { Reset-Sesion }
    elseif ($l -match '\]: Done \(([\d\.,]+)s\)') { $script:estado = 'abierto'; $script:listoA = $Matches[1] }
    elseif ($l -match 'Stopping server') { $script:estado = 'apagando' }
    elseif ($l -match '\]: (\S+) joined the game') { [void]$script:jug.Add($Matches[1]) }
    elseif ($l -match '\]: (\S+) left the game') { [void]$script:jug.Remove($Matches[1]) }
    elseif ($l -match "^\[(\d\d:\d\d:\d\d)\].*Can't keep up!.*Running (\d+)ms") {
      [void]$script:lags.Add(@($Matches[1], [int]$Matches[2])); $script:ultimoLag = "$($Matches[1]) ($([math]::Round([int]$Matches[2]/1000,1)) s)"
    }
    elseif ($l -match 'Preparing spawn area: (\d+)%') { $script:estado = "generando spawn $($Matches[1])%" }
    elseif ($l -match '\[Chunky\].*?(\d+(?:\.\d+)?)%') { $script:estado = "pregenerando $($Matches[1])%" }
  }
}

function Get-Medidas {
  $c = (Get-Counter '\Processor(_Total)\% Processor Time', '\Processor Information(_Total)\% Processor Performance', '\Memory\Pages/sec' -SampleInterval 1 -MaxSamples 2).CounterSamples
  $prom = { param($pat) ($c | Where-Object Path -like $pat | Measure-Object CookedValue -Average).Average }
  $os = Get-CimInstance Win32_OperatingSystem
  $j = Get-Process java | Sort-Object WorkingSet64 -Descending | Select-Object -First 1
  [pscustomobject]@{
    Cpu = & $prom '*% processor time'; Perf = & $prom '*% processor performance'; Pag = & $prom '*pages/sec'
    Libre = $os.FreePhysicalMemory / 1MB; Total = $os.TotalVisibleMemorySize / 1MB
    Java = if ($j) { $j.WorkingSet64 / 1GB } else { $null }; JavaPriv = if ($j) { $j.PrivateMemorySize64 / 1GB } else { $null }
  }
}

$base = (Get-CimInstance Win32_Processor | Select-Object -First 1).MaxClockSpeed
# Al abrir: lee el log completo de la sesion actual para partir con el estado correcto
if (-not (Get-Process java)) { $estado = 'apagado' }
Update-Estado (Read-LogNuevo)

while ($true) {
  Update-Estado (Read-LogNuevo)
  if (-not (Get-Process java)) { $estado = 'apagado'; $jug.Clear() }
  $m = Get-Medidas
  $hace5 = (Get-Date).AddMinutes(-5).ToString('HH:mm:ss'); $ahora = (Get-Date).ToString('HH:mm:ss')
  $lag5 = @($lags | Where-Object { $_[0] -ge $hace5 -and $_[0] -le $ahora })
  Clear-Host
  Write-Host ' OTERO REALM - monitor (Ctrl+C para salir)' -ForegroundColor Cyan
  Write-Host (' {0}   actualiza cada {1} s' -f (Get-Date -Format 'HH:mm:ss'), $Intervalo) -ForegroundColor DarkGray
  Write-Host ''
  $colE = switch -Wildcard ($estado) { 'abierto' { 'Green' } 'apagado' { 'Red' } default { 'Yellow' } }
  Write-Host (' Servidor   : {0}{1}' -f $estado, $(if ($listoA -and $estado -eq 'abierto') { "  (cargo en $listoA s)" })) -ForegroundColor $colE
  Write-Host (' Jugadores  : {0}  {1}' -f $jug.Count, ($jug -join ', '))
  $colL = if ($lag5.Count -ge 3) { 'Red' } elseif ($lag5.Count -ge 1) { 'Yellow' } else { 'Green' }
  Write-Host (' Lag        : {0} avisos en 5 min | {1} en la sesion | ultimo: {2}' -f $lag5.Count, $lags.Count, $(if ($ultimoLag) { $ultimoLag } else { '-' })) -ForegroundColor $colL
  Write-Host ''
  Write-Host (' CPU        : {0,5:N1} %   frecuencia ~{1:N0} MHz ({2:N0} % de {3})' -f $m.Cpu, ($base * $m.Perf / 100), $m.Perf, $base)
  $colR = if ($m.Libre -lt 0.5) { 'Red' } elseif ($m.Libre -lt 1) { 'Yellow' } else { 'Green' }
  Write-Host (' RAM libre  : {0,5:N2} GB de {1:N1} GB' -f $m.Libre, $m.Total) -ForegroundColor $colR
  if ($m.Java) { Write-Host (' Java       : {0:N2} GB en RAM | {1:N2} GB reservados' -f $m.Java, $m.JavaPriv) }
  $colP = if ($m.Pag -gt 3000) { 'Red' } elseif ($m.Pag -gt 500) { 'Yellow' } else { 'Green' }
  Write-Host (' Paginacion : {0,6:N0} paginas/s (alto = falta RAM y habra tirones)' -f $m.Pag) -ForegroundColor $colP
  Start-Sleep -Seconds ([math]::Max(1, $Intervalo - 2))
}
