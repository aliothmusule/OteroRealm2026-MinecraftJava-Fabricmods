# Otero Realm :: modo servidor (la PC se apaga sola tras el cierre y el BIOS de HP la vuelve a encender).
#   modo-servidor.ps1 -Instalar      (admin) tareas programadas + BIOS + horas activas de Windows Update. Una sola vez.
#   modo-servidor.ps1 -Activar       candado ON  (sin admin): el panel apaga la PC tras el cierre y el BIOS la enciende
#   modo-servidor.ps1 -Desactivar    candado OFF (sin admin): uso personal; ni se apaga sola ni se enciende sola
#   modo-servidor.ps1 -Estado        muestra la configuración y la última sincronización del BIOS
#   modo-servidor.ps1 -Sincronizar   (lo ejecuta la tarea "Otero Realm\Energia" con privilegios altos) programa el despertar:
#                                    temporizador de Windows (desde suspensión) + BIOS Power-On (por si la PC quedó apagada)
#   modo-servidor.ps1 -Desinstalar   (admin) quita las tareas y apaga el encendido por BIOS
# Estado en monitor/modo-servidor.json (lo comparten el panel, iniciar.sh y este script).
param([switch]$Instalar, [switch]$Activar, [switch]$Desactivar, [switch]$Estado, [switch]$Sincronizar, [switch]$Desinstalar)
$ErrorActionPreference = 'Continue'
$Raiz = Split-Path -Parent $PSScriptRoot
$Json = Join-Path $Raiz 'monitor\modo-servidor.json'
$Sync = Join-Path $Raiz 'monitor\modo-servidor-bios.txt'
$Carpeta = '\Otero Realm\'
$Dias = @('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')   # 0 = lunes, como en el panel
$NomDias = @('Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom')
function Ok($t) { Write-Host "  [ok] $t" -ForegroundColor Green }
function Info($t) { Write-Host "  ->  $t" -ForegroundColor Cyan }
function Aviso($t) { Write-Host "  [!] $t" -ForegroundColor Yellow }

function Leer-Estado {
    $d = [ordered]@{ activo = $false; accion = 'suspender'; apagar = '02:45'; encender = '18:20'; dias = @(0, 1, 2, 3, 4, 5, 6) }
    if (Test-Path $Json) {
        try { $j = Get-Content $Json -Raw -Encoding UTF8 | ConvertFrom-Json; foreach ($k in 'activo', 'accion', 'apagar', 'encender', 'dias') { if ($null -ne $j.$k) { $d[$k] = $j.$k } } } catch {}
    }
    $d
}
function Guardar-Estado($d) {
    New-Item -ItemType Directory -Force (Split-Path $Json) | Out-Null
    $txt = [ordered]@{ activo = [bool]$d.activo; accion = $d.accion; apagar = $d.apagar; encender = $d.encender; dias = @($d.dias | ForEach-Object { [int]$_ }) } | ConvertTo-Json
    [IO.File]::WriteAllText($Json, $txt, (New-Object Text.UTF8Encoding $false))
}
function Es-Admin { ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) }
function Elevar($arg) {
    Info 'Pidiendo permisos de administrador...'
    Start-Process powershell -Verb RunAs -Wait -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"", $arg)
}
function Mostrar-Estado {
    $d = Leer-Estado
    $dias = (@($d.dias) | ForEach-Object { $NomDias[[int]$_] }) -join ' '
    Write-Host ''
    if ($d.activo) { Write-Host '  MODO SERVIDOR: ACTIVADO' -ForegroundColor Green } else { Write-Host '  MODO SERVIDOR: DESACTIVADO (uso personal)' -ForegroundColor Yellow }
    Write-Host "  Se $(if ($d.accion -eq 'apagar') { 'apaga' } else { 'suspende' }) desde las $($d.apagar) (cuando el servidor ya cerró y nadie usa la PC)"
    Write-Host "  Se enciende a las $($d.encender) · días: $dias"
    if (Test-Path $Sync) { Write-Host "  BIOS: $((Get-Content $Sync -Raw -Encoding UTF8).Trim())" }
    $t = Get-ScheduledTask -TaskPath $Carpeta -ErrorAction SilentlyContinue
    if (-not $t) { Aviso 'Falta instalar: MODO-SERVIDOR.bat instalar (una sola vez, como administrador)' }
    Write-Host ''
}

# ---------- BIOS de HP (WMI) ----------
function Valor-Bios($n) {
    $s = Get-CimInstance -Namespace root\HP\InstrumentedBIOS -ClassName HP_BIOSSetting -Filter "Name='$n'" -ErrorAction Stop | Select-Object -First 1
    if ($null -ne $s.CurrentValue) { [string]$s.CurrentValue } else { [string]$s.Value }
}
function Poner-Bios($n, $v) {
    if ((Valor-Bios $n) -eq [string]$v) { return $true }     # no reescribir la NVRAM si no cambia
    $i = Get-CimInstance -Namespace root\HP\InstrumentedBIOS -ClassName HP_BIOSSettingInterface -ErrorAction Stop
    foreach ($pw in @('', '<utf-16/>')) {
        $r = Invoke-CimMethod -InputObject $i -MethodName SetBIOSSetting -Arguments @{ Name = $n; Value = [string]$v; Password = $pw }
        if ($r.Return -eq 0) { return $true }
    }
    throw "el BIOS rechazó '$n = $v' (código $($r.Return))"
}
function Sincronizar-Bios {
    $d = Leer-Estado
    $hora = [int]($d.encender.Split(':')[0]); $min = [int]($d.encender.Split(':')[1])
    $marca = Get-Date -Format 'yyyy-MM-dd HH:mm'
    try {
        if ($d.activo) {
            Poner-Bios 'BIOS Power-On Hour' $hora | Out-Null
            Poner-Bios 'BIOS Power-On Minute' $min | Out-Null
        }
        for ($k = 0; $k -lt 7; $k++) { Poner-Bios $Dias[$k] $(if ($d.activo -and (@($d.dias) -contains $k)) { 'Enable' } else { 'Disable' }) | Out-Null }
        # verificación: se vuelve a leer lo que quedó en el BIOS
        $on = @(0..6 | Where-Object { (Valor-Bios $Dias[$_]) -eq 'Enable' })
        $txt = if ($on.Count) { 'enciende {0:00}:{1:00} · {2} (verificado {3})' -f [int](Valor-Bios 'BIOS Power-On Hour'), [int](Valor-Bios 'BIOS Power-On Minute'), (($on | ForEach-Object { $NomDias[$_] }) -join ' '), $marca } else { "encendido automático apagado (verificado $marca)" }
    } catch { $txt = "ERROR $marca : $($_.Exception.Message)" }
    # Despertar desde suspensión: tarea con WakeToRun a la hora de encendido + temporizadores de activación permitidos con cargador.
    try {
        Get-ScheduledTask -TaskPath $Carpeta -TaskName 'Despertar' -ErrorAction SilentlyContinue | Unregister-ScheduledTask -Confirm:$false
        if ($d.activo -and @($d.dias).Count) {
            $diasW = @($d.dias | ForEach-Object { $Dias[[int]$_] })
            $disp = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $diasW -At ('{0:00}:{1:00}' -f $hora, $min)
            $acc = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument '/c exit 0'
            $aj = New-ScheduledTaskSettingsSet -WakeToRun -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
            Register-ScheduledTask -TaskPath $Carpeta -TaskName 'Despertar' -Action $acc -Trigger $disp -Settings $aj -User 'SYSTEM' -RunLevel Highest -Force `
                -Description 'Otero Realm: despierta la PC de la suspensión a la hora de encendido del modo servidor.' | Out-Null
            powercfg /setacvalueindex SCHEME_CURRENT SUB_SLEEP RTCWAKE 1 | Out-Null; powercfg /setactive SCHEME_CURRENT | Out-Null
            $txt += ' · despierta de la suspensión a las {0:00}:{1:00}' -f $hora, $min
        }
    } catch { $txt += " · no se pudo programar el despertar de Windows: $($_.Exception.Message)" }
    if ($d.activo) {
        # que nada más despierte la PC a deshoras: mantenimiento automático de Windows y la tarjeta de red
        try { Set-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Schedule\Maintenance' -Name WakeUp -Value 0 -Type DWord } catch {}
        foreach ($dev in (powercfg /devicequery wake_armed)) {
            if ($dev -match 'Ethernet|GbE|Wi-?Fi|Wireless|Network|Red') { powercfg /devicedisablewake "$dev" | Out-Null }
        }
    }
    # Windows Update: horas activas = horario de la PC encendida (no reinicia durante el juego). Máximo 18 h.
    if ($d.activo) {
        try {
            $ini = $hora; $fin = ([int]($d.apagar.Split(':')[0]) + 1) % 24
            $k = 'HKLM:\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings'
            if (-not (Test-Path $k)) { New-Item -Force $k | Out-Null }   # sin -Force sobre una clave existente: la vaciaría
            Set-ItemProperty $k -Name ActiveHoursStart -Value $ini -Type DWord
            Set-ItemProperty $k -Name ActiveHoursEnd -Value $fin -Type DWord
            Set-ItemProperty $k -Name SmartActiveHoursState -Value 0 -Type DWord
            $txt += " · Windows Update sin reinicios de {0:00}:00 a {1:00}:00" -f $ini, $fin
        } catch { $txt += ' · no se pudieron fijar las horas activas' }
    }
    [IO.File]::WriteAllText($Sync, $txt, (New-Object Text.UTF8Encoding $false))
    $txt
}

# ---------- acciones ----------
if ($Sincronizar) { Sincronizar-Bios | Out-Null; exit 0 }

if ($Activar -or $Desactivar) {
    $d = Leer-Estado; $d.activo = [bool]$Activar; Guardar-Estado $d
    schtasks /run /tn "$($Carpeta)Energia" 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) { Aviso 'Falta instalar el modo servidor: MODO-SERVIDOR.bat instalar (el BIOS no se actualizó).' }
    else { Start-Sleep 6 }
    Mostrar-Estado; Start-Sleep 5; exit 0
}

if ($Estado) { Mostrar-Estado; Start-Sleep 8; exit 0 }

if ($Instalar -or $Desinstalar) {
    if (-not (Es-Admin)) { Elevar $(if ($Instalar) { '-Instalar' } else { '-Desinstalar' }); exit 0 }
    $usuario = "$env:USERDOMAIN\$env:USERNAME"
    if ($Desinstalar) {
        Write-Host "`n=== Quitando el modo servidor ===" -ForegroundColor Magenta
        Get-ScheduledTask -TaskPath $Carpeta -ErrorAction SilentlyContinue | Unregister-ScheduledTask -Confirm:$false
        Ok 'Tareas programadas quitadas'
        $d = Leer-Estado; $d.activo = $false; Guardar-Estado $d
        Ok ('BIOS: ' + (Sincronizar-Bios))
        Start-Sleep 6; exit 0
    }
    Write-Host "`n=== Instalando el modo servidor ===" -ForegroundColor Magenta
    try { Get-CimInstance -Namespace root\HP\InstrumentedBIOS -ClassName HP_BIOSSettingInterface -ErrorAction Stop | Out-Null; Ok 'BIOS de HP accesible' }
    catch { Aviso 'Este equipo no expone el BIOS de HP por WMI: el encendido automático no estará disponible (el apagado sí).' }
    $py = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $py) { Aviso 'No encontré Python: el panel no podrá arrancar solo.'; Start-Sleep 8; exit 1 }
    $ajustes = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
        -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew
    $alIniciar = New-ScheduledTaskTrigger -AtStartup; $alIniciar.Delay = 'PT30S'
    # 1) Panel al encender, SIN iniciar sesión (S4U: no guarda contraseña; la PC se queda en la pantalla de bloqueo)
    $puerto = 8765
    $cfg = Get-Content (Join-Path $Raiz 'config.env') -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object { $_ -match '^MONITOR_PUERTO=(\d+)' }
    if ($cfg -and ($cfg -match '^MONITOR_PUERTO=(\d+)')) { $puerto = [int]$Matches[1] }
    $acc = New-ScheduledTaskAction -Execute 'cmd.exe' -WorkingDirectory $Raiz `
        -Argument ("/c `"`"$py`" -u scripts\monitor.py --puerto $puerto >> logs\monitor.out 2>&1`"")
    $p = New-ScheduledTaskPrincipal -UserId $usuario -LogonType S4U -RunLevel Limited
    Register-ScheduledTask -TaskPath $Carpeta -TaskName 'Panel' -Action $acc -Trigger $alIniciar -Principal $p -Settings $ajustes -Force `
        -Description 'Otero Realm: arranca el panel al encender la PC sin iniciar sesión (el horario del panel enciende el servidor).' | Out-Null
    Ok 'Tarea "Otero Realm\Panel": el panel arranca al encender, sin iniciar sesión'
    # 2) Sincronizar el BIOS con privilegios altos (el panel y los accesos directos la disparan sin pedir permiso)
    $acc2 = New-ScheduledTaskAction -Execute 'powershell.exe' -WorkingDirectory $Raiz `
        -Argument ("-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$PSCommandPath`" -Sincronizar")
    $p2 = New-ScheduledTaskPrincipal -UserId $usuario -LogonType S4U -RunLevel Highest
    Register-ScheduledTask -TaskPath $Carpeta -TaskName 'Energia' -Action $acc2 -Trigger (New-ScheduledTaskTrigger -AtStartup) -Principal $p2 -Settings $ajustes -Force `
        -Description 'Otero Realm: lleva la hora de encendido del modo servidor al BIOS (HP BIOS Power-On).' | Out-Null
    Ok 'Tarea "Otero Realm\Energia": sincroniza el BIOS sin pedir permiso cada vez'
    # 3) Sonido en la sesión abierta cuando el servidor empieza a encender (iniciar.sh -> schtasks /run)
    $pyw = Join-Path (Split-Path $py) 'pythonw.exe'
    if (Test-Path $pyw) {
        $acc3 = New-ScheduledTaskAction -Execute $pyw -Argument ('"' + (Join-Path $Raiz 'scripts\sonido.py') + '" encendiendo') -WorkingDirectory $Raiz
        $p3 = New-ScheduledTaskPrincipal -UserId $usuario -LogonType Interactive -RunLevel Limited
        $aj3 = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew
        Register-ScheduledTask -TaskPath $Carpeta -TaskName 'Sonido' -Action $acc3 -Principal $p3 -Settings $aj3 -Force `
            -Description 'Otero Realm: sonido en la PC cuando el servidor empieza a encender (en la sesión abierta).' | Out-Null
        Ok 'Tarea "Otero Realm\Sonido": aviso sonoro al encender el servidor'
    }
    New-Item -ItemType Directory -Force (Join-Path $Raiz 'logs') | Out-Null
    if (-not (Test-Path $Json)) { $d = Leer-Estado; $d.activo = $true; Guardar-Estado $d }
    Ok ('BIOS: ' + (Sincronizar-Bios))
    Mostrar-Estado
    Start-Sleep 10; exit 0
}

Mostrar-Estado; Start-Sleep 8
