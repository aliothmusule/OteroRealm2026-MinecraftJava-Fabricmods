# Otero Realm :: modo dedicado de Windows (deja la PC enfocada en el servidor).
#   modo-dedicado.ps1             aplica los ajustes persistentes (pide permisos de administrador)
#   modo-dedicado.ps1 -Revertir   deja todo como estaba antes de aplicarlos
#   modo-dedicado.ps1 -Apps       solo cierra las apps de fondo de CERRAR_APPS (lo usa iniciar.sh en cada arranque; sin admin)
#   modo-dedicado.ps1 -Prioridad <pid>   sube la prioridad del proceso java segun PRIORIDAD_JAVA (lo usa iniciar.sh)
# Lo anterior se guarda en monitor/modo-dedicado.json para poder revertir.
param([switch]$Revertir, [switch]$Apps, [int]$Prioridad = 0)
$ErrorActionPreference = 'Continue'
$Raiz = Split-Path -Parent $PSScriptRoot
$Estado = Join-Path $Raiz 'monitor\modo-dedicado.json'

function Leer-Config {
    $c = @{}
    foreach ($l in Get-Content (Join-Path $Raiz 'config.env') -Encoding UTF8) {
        if ($l -match '^\s*([A-Z_]+)=(.*)$') { $c[$Matches[1]] = ($Matches[2] -replace '\s+#.*$', '').Trim() }
    }
    $c
}
$Cfg = Leer-Config
function Ok($t) { Write-Host "  [ok] $t" -ForegroundColor Green }
function Info($t) { Write-Host "  ->  $t" -ForegroundColor Cyan }
function Aviso($t) { Write-Host "  [!] $t" -ForegroundColor Yellow }

# ---------- en cada arranque (sin admin) ----------
if ($Apps) {
    $lista = ($Cfg['CERRAR_APPS'] -split ',') | ForEach-Object { $_.Trim() } | Where-Object { $_ }
    foreach ($n in $lista) {
        $p = Get-Process -Name $n -ErrorAction SilentlyContinue
        if ($p) { $p | Stop-Process -Force -ErrorAction SilentlyContinue; Ok "Cerrado: $n" }
    }
    exit 0
}
if ($Prioridad) {
    $nivel = if ($Cfg['PRIORIDAD_JAVA']) { $Cfg['PRIORIDAD_JAVA'] } else { 'AboveNormal' }
    try { (Get-Process -Id $Prioridad -ErrorAction Stop).PriorityClass = $nivel; Ok "Prioridad de java: $nivel" } catch { Aviso "No se pudo cambiar la prioridad de java: $_" }
    exit 0
}

# ---------- ajustes persistentes (admin) ----------
$esAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $esAdmin) {
    Info 'Pidiendo permisos de administrador...'
    $a = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"")
    if ($Revertir) { $a += '-Revertir' }
    Start-Process powershell -Verb RunAs -ArgumentList $a -Wait
    exit 0
}
$Servidor = $Raiz
$Java = Get-ChildItem (Join-Path $Raiz '_java') -Recurse -Filter java.exe -ErrorAction SilentlyContinue | Select-Object -First 1
$Servicios = @('SysMain', 'WSearch')     # precarga de apps e indexado de búsqueda: leen disco y CPU en segundo plano
$AltoRend = '8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c'   # plan "Alto rendimiento" de Windows
$LID = '5ca83367-6e45-459f-a27b-476b1d01c936'; $BOTONES = '4f971e89-eebd-4455-a8de-9e59040e7347'

function Plan-Activo { if ((powercfg /getactivescheme) -match '([0-9a-f-]{36})') { $Matches[1] } }
function Valor-Tapa {
    $q = powercfg /query SCHEME_CURRENT $BOTONES $LID | Select-String 'AC Power Setting Index|corriente alterna'
    if ($q -and ($q[0].ToString() -match '0x([0-9a-f]+)')) { [Convert]::ToInt32($Matches[1], 16) } else { 1 }
}

if ($Revertir) {
    if (-not (Test-Path $Estado)) { Aviso 'No hay ajustes guardados para revertir.'; Start-Sleep 4; exit 0 }
    $e = Get-Content $Estado -Raw | ConvertFrom-Json
    Write-Host "`n=== Revirtiendo el modo dedicado ===" -ForegroundColor Magenta
    if ($e.plan) { powercfg /setactive $e.plan | Out-Null; Ok 'Plan de energía anterior restaurado' }
    powercfg /setacvalueindex $e.plan $BOTONES $LID $e.tapa_ac | Out-Null; powercfg /setactive $e.plan | Out-Null; Ok 'Acción de la tapa restaurada'
    powercfg /change standby-timeout-ac $e.suspender_ac | Out-Null; powercfg /change hibernate-timeout-ac $e.hibernar_ac | Out-Null; Ok 'Suspensión restaurada'
    foreach ($s in $e.servicios) { Set-Service -Name $s.nombre -StartupType $s.inicio -ErrorAction SilentlyContinue; if ($s.corriendo) { Start-Service $s.nombre -ErrorAction SilentlyContinue }; Ok "Servicio $($s.nombre): $($s.inicio)" }
    if ($e.defender) { Remove-MpPreference -ExclusionPath $Servidor -ErrorAction SilentlyContinue; if ($e.java) { Remove-MpPreference -ExclusionProcess $e.java -ErrorAction SilentlyContinue }; Ok 'Exclusiones de Defender quitadas' }
    Remove-Item $Estado
    Write-Host "`nListo: Windows quedó como antes." -ForegroundColor Green; Start-Sleep 6; exit 0
}

Write-Host "`n=== Otero Realm: modo dedicado ===" -ForegroundColor Magenta
$prev = if (Test-Path $Estado) { Get-Content $Estado -Raw | ConvertFrom-Json } else { $null }
$sus = powercfg /query SCHEME_CURRENT SUB_SLEEP STANDBYIDLE | Select-String 'AC Power Setting Index|corriente alterna'
$hib = powercfg /query SCHEME_CURRENT SUB_SLEEP HIBERNATEIDLE | Select-String 'AC Power Setting Index|corriente alterna'
$min = { param($q) if ($q -and ($q[0].ToString() -match '0x([0-9a-f]+)')) { [int]([Convert]::ToInt32($Matches[1], 16) / 60) } else { 30 } }
$e = if ($prev) { $prev } else {
    [pscustomobject]@{ plan = (Plan-Activo); tapa_ac = (Valor-Tapa); suspender_ac = (& $min $sus); hibernar_ac = (& $min $hib); defender = $false; java = $null
        servicios = @($Servicios | ForEach-Object { $s = Get-Service $_ -ErrorAction SilentlyContinue; if ($s) { [pscustomobject]@{ nombre = $_; inicio = [string]$s.StartType; corriendo = $s.Status -eq 'Running' } } }) }
}

# 1. Energía: alto rendimiento, sin suspender con el cargador, la tapa cerrada no hace nada (con cargador)
powercfg /setactive $AltoRend 2>$null | Out-Null
if ((Plan-Activo) -ne $AltoRend) { powercfg /duplicatescheme $AltoRend $AltoRend 2>$null | Out-Null; powercfg /setactive $AltoRend | Out-Null }
if ((Plan-Activo) -eq $AltoRend) { Ok 'Plan de energía: Alto rendimiento' } else { Aviso 'No se pudo activar Alto rendimiento (se queda el plan actual)' }
powercfg /change standby-timeout-ac 0 | Out-Null; powercfg /change hibernate-timeout-ac 0 | Out-Null
powercfg /setacvalueindex SCHEME_CURRENT $BOTONES $LID 0 | Out-Null; powercfg /setactive SCHEME_CURRENT | Out-Null
Ok 'Con el cargador: nunca se suspende y cerrar la tapa no hace nada'

# 2. Servicios de fondo que compiten por disco/CPU
foreach ($s in $Servicios) {
    if (Get-Service $s -ErrorAction SilentlyContinue) { Stop-Service $s -Force -ErrorAction SilentlyContinue; Set-Service $s -StartupType Manual -ErrorAction SilentlyContinue; Ok "Servicio $s detenido (inicio manual)" }
}

# 3. Defender: no escanear cada lectura/escritura del mundo ni los .jar de los mods (se verifican con SHA-512 al instalar)
try {
    Add-MpPreference -ExclusionPath $Servidor -ErrorAction Stop
    if ($Java) { Add-MpPreference -ExclusionProcess $Java.FullName -ErrorAction Stop; $e.java = $Java.FullName }
    $e.defender = $true; Ok "Defender no escanea $Servidor ni el java del servidor"
} catch { Aviso "No se pudo configurar Defender (¿otro antivirus?): $_" }

New-Item -ItemType Directory -Force (Split-Path $Estado) | Out-Null
$e | ConvertTo-Json -Depth 4 | Set-Content $Estado -Encoding UTF8
Write-Host "`nListo. Además, en cada arranque el servidor cierra: $($Cfg['CERRAR_APPS'])" -ForegroundColor Green
Write-Host "Para deshacer todo: MODO-DEDICADO.bat revertir" -ForegroundColor Green
Start-Sleep 8
