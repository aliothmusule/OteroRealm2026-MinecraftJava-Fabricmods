# Otero Realm - Java Edition 2026 :: instalador del cliente (Windows, sin Java ni Git)
# - Instala el perfil Fabric 1.20.1 en el launcher oficial / SKLauncher (usa .minecraft)
# - Descarga los mods verificando SHA-512, copia configs y crea el perfil con RAM recomendada
# Se configura en config-cliente.env. Doble clic en INSTALAR-CLIENTE.bat
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$MC = '1.20.1'; $LOADER = '0.19.3'; $VID = "fabric-loader-$LOADER-$MC"

function Paso($t) { Write-Host "`n>> $t" -ForegroundColor Cyan }
function Ok($t)   { Write-Host "   OK  $t" -ForegroundColor Green }
function Aviso($t){ Write-Host "   !   $t" -ForegroundColor Yellow }

# ---------- config ----------
$cfg = @{}
$cfgFile = if ($env:OTERO_CONFIG) { $env:OTERO_CONFIG } else { "$aqui\config-cliente.env" }
Get-Content $cfgFile -Encoding UTF8 | ForEach-Object {
    if ($_ -match '^\s*([A-Z_]+)\s*=\s*([^#]*)') { $cfg[$matches[1]] = $matches[2].Trim() }
}
$mcRoot  = if ($cfg.MINECRAFT_DIR) { $cfg.MINECRAFT_DIR } else { Join-Path $env:APPDATA '.minecraft' }
$game    = if ($cfg.CARPETA_JUEGO) { $cfg.CARPETA_JUEGO } else { Join-Path $mcRoot 'OteroRealm2026' }
$perfil  = if ($cfg.NOMBRE_PERFIL) { $cfg.NOMBRE_PERFIL } else { 'Otero Realm Java Edition 2026' }

# RAM: auto = segun la RAM de ESTA pc (deja memoria libre para Windows)
$totalGB = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1)
if (-not $cfg.RAM_CLIENTE -or $cfg.RAM_CLIENTE -eq 'auto') {
    $r = if ($totalGB -lt 6) { 3 } elseif ($totalGB -lt 9) { 4 } elseif ($totalGB -lt 12) { 5 } elseif ($totalGB -lt 20) { 6 } else { 8 }
    $ram = "${r}G"
} else { $ram = $cfg.RAM_CLIENTE }
Write-Host "`n  OTERO REALM - JAVA EDITION 2026 (cliente)" -ForegroundColor Magenta
Write-Host "  RAM de la PC: $totalGB GB  ->  RAM para Minecraft: $ram"
Write-Host "  Carpeta del juego: $game"

# ---------- Fabric ----------
Paso "Instalando Fabric Loader $LOADER para Minecraft $MC"
$vdir = Join-Path $mcRoot "versions\$VID"
New-Item -ItemType Directory -Force $vdir | Out-Null
Invoke-WebRequest "https://meta.fabricmc.net/v2/versions/loader/$MC/$LOADER/profile/json" -OutFile "$vdir\$VID.json" -UseBasicParsing
Ok "versions\$VID"

# ---------- archivos (mods, resourcepacks, ...) ----------
Paso "Descargando mods y recursos (la primera vez tarda varios minutos)"
New-Item -ItemType Directory -Force $game | Out-Null
$lista = Get-Content "$aqui\manifest.tsv" -Encoding UTF8 | Where-Object { $_.Trim() } | ForEach-Object {
    $p = $_.Split('|'); [pscustomobject]@{ Dest = $p[0]; Url = $p[1]; Hash = $p[2].ToLower() }
}
function Falta($f) {
    $dst = Join-Path $game $f.Dest
    if (-not (Test-Path -LiteralPath $dst)) { return $true }
    return ((Get-FileHash -LiteralPath $dst -Algorithm SHA512).Hash.ToLower() -ne $f.Hash)
}

# Barra de progreso en una sola linea (se redibuja con retorno de carro)
function Barra($hechos, $total, $texto) {
    $n = [int][math]::Floor(25 * $hechos / $total)
    $linea = "   [{0}{1}] {2,3}%  {3}" -f ('#' * $n), ('.' * (25 - $n)), [int][math]::Floor(100 * $hechos / $total), $texto
    Write-Host ("`r" + $linea.PadRight(78)) -NoNewline
}
# Devuelve los archivos que faltan o estan incompletos, mostrando el avance de la revision
function Revisar {
    $i = 0
    foreach ($f in $lista) {
        if (Falta $f) { $f }
        $i++
        if ($i % 5 -eq 0 -or $i -eq $lista.Count) { Barra $i $lista.Count "revisando $i de $($lista.Count)" }
    }
    Write-Host ''
}
# Descarga con curl en segundo plano y cuenta los archivos terminados mientras tanto
function Descargar($faltan) {
    $cfgCurl = Join-Path $env:TEMP 'otero-curl.cfg'
    $errores = Join-Path $env:TEMP 'otero-curl.err'
    # rutas relativas a la carpeta del juego: no fallan si el usuario de Windows tiene acentos
    $faltan | ForEach-Object { "url = `"$($_.Url)`"`noutput = `"$($_.Dest)`"" } | Set-Content $cfgCurl -Encoding ASCII
    $rutas = @($faltan | ForEach-Object { Join-Path $game $_.Dest })
    $rutas | Where-Object { Test-Path -LiteralPath $_ } | ForEach-Object { Remove-Item -LiteralPath $_ -Force }
    $listo = New-Object bool[] $rutas.Count
    $hechos = 0; $bytes = 0; $antes = 0; $vuelta = 0
    $reloj = [Diagnostics.Stopwatch]::StartNew()
    $p = Start-Process $curl -NoNewWindow -PassThru -WorkingDirectory $game -RedirectStandardError $errores `
        -ArgumentList "-L -s -S --fail --retry 3 --create-dirs --parallel --parallel-max 8 -K `"$cfgCurl`""
    do {
        $fin = $p.HasExited
        if (-not $fin) { Start-Sleep -Milliseconds 700 }
        $parcial = 0
        for ($k = 0; $k -lt $rutas.Count; $k++) {
            if ($listo[$k] -or -not [IO.File]::Exists($rutas[$k])) { continue }
            try {   # solo se puede abrir asi cuando curl ya cerro el archivo
                $s = [IO.File]::Open($rutas[$k], 'Open', 'Read', 'Read')
                $bytes += $s.Length; $s.Close(); $listo[$k] = $true; $hechos++
            } catch { try { $parcial += ([IO.FileInfo]$rutas[$k]).Length } catch {} }
        }
        $mb = ($bytes + $parcial) / 1MB
        $seg = $reloj.Elapsed.TotalSeconds
        $vel = if ($seg -gt 0) { [math]::Max(0, $mb - $antes) / 0.7 } else { 0 }
        $antes = $mb; $vuelta++
        Barra $hechos $rutas.Count ("{0}/{1}  {2:N0} MB  {3:N1} MB/s  {4:mm\:ss} {5}" -f $hechos, $rutas.Count, $mb, $vel, $reloj.Elapsed, '|/-\'[$vuelta % 4])
    } while (-not $fin)
    Write-Host ''
}

$curl = Join-Path $env:SystemRoot 'System32\curl.exe'
Write-Host "   Revisando lo que ya esta descargado..."
$faltan = @(Revisar)
for ($intento = 1; $intento -le 3 -and $faltan.Count; $intento++) {
    Write-Host "   intento $intento : descargando $($faltan.Count) archivos (no cierres la ventana)"
    Descargar $faltan
    Write-Host "   Verificando la descarga..."
    $faltan = @(Revisar)
}
$mal = $faltan
if ($mal.Count) { Aviso "No se pudieron bajar $($mal.Count) archivos: $($mal.Dest -join ', ')"; Aviso "Vuelve a ejecutar el instalador (es reanudable)." }
else { Ok "$($lista.Count) archivos verificados" }

# ---------- configs / mods extra incluidos ----------
Paso "Copiando configuracion del modpack"
if (Test-Path "$aqui\payload") {
    Get-ChildItem "$aqui\payload" | Where-Object { $_.Name -notin 'options.txt', 'icono-64.png' } |
        ForEach-Object { Copy-Item $_.FullName $game -Recurse -Force }
    if (-not (Test-Path "$game\options.txt")) { Copy-Item "$aqui\payload\options.txt" $game }
    Ok "configs, mods incluidos y resourcepacks"
}

# ---------- servers.dat (lista de servidores con icono) ----------
function Nbt-Str($bw, $s) { $b = [Text.Encoding]::UTF8.GetBytes($s); $bw.Write([byte]($b.Length -shr 8)); $bw.Write([byte]($b.Length -band 255)); $bw.Write($b) }
function Nbt-Tag($bw, $nombre, $valor) { $bw.Write([byte]8); Nbt-Str $bw $nombre; Nbt-Str $bw $valor }
if ($cfg.SERVIDOR_IP) {
    Paso "Agregando el servidor a la lista de Minecraft"
    $icon = [Convert]::ToBase64String([IO.File]::ReadAllBytes("$aqui\payload\icono-64.png"))
    $ips = @($cfg.SERVIDOR_IP -split '\s*,\s*' | Where-Object { $_ })   # varias direcciones separadas por coma
    $ms = New-Object IO.MemoryStream; $bw = New-Object IO.BinaryWriter($ms)
    $bw.Write([byte]10); Nbt-Str $bw ''
    $bw.Write([byte]9); Nbt-Str $bw 'servers'; $bw.Write([byte]10); $bw.Write([byte[]](0, 0, 0, $ips.Count))
    for ($i = 0; $i -lt $ips.Count; $i++) {
        $nombre = if ($i -eq 0) { 'Otero Realm Java Edition 2026' } else { 'Otero Realm (' + $ips[$i] + ')' }
        Nbt-Tag $bw 'ip' $ips[$i]; Nbt-Tag $bw 'name' $nombre; Nbt-Tag $bw 'icon' $icon
        $bw.Write([byte]0)
    }
    $bw.Write([byte]0); $bw.Flush()
    [IO.File]::WriteAllBytes("$game\servers.dat", $ms.ToArray())
    Ok "servidor(es): $($ips -join ', ')"
} else { Aviso "SERVIDOR_IP vacio en config-cliente.env: agrega el servidor a mano o rellenalo y vuelve a ejecutar." }

# ---------- perfil del launcher (nombre, icono, RAM) ----------
Paso "Creando el perfil '$perfil' en el launcher"
$lp = Join-Path $mcRoot 'launcher_profiles.json'
if (Test-Path $lp) { Copy-Item $lp "$lp.bak-otero" -Force; $j = Get-Content $lp -Raw -Encoding UTF8 | ConvertFrom-Json }
else { $j = [pscustomobject]@{ profiles = [pscustomobject]@{}; version = 3 } }
$iconoPerfil = 'data:image/png;base64,' + [Convert]::ToBase64String([IO.File]::ReadAllBytes("$aqui\payload\icono-64.png"))
$ini = [Math]::Min(2, [int]($ram -replace '\D', ''))
$jvmArgs = "-Xmx$ram -Xms${ini}G -XX:+UseG1GC -XX:+ParallelRefProcEnabled -XX:MaxGCPauseMillis=130 -XX:+UnlockExperimentalVMOptions -XX:+DisableExplicitGC -XX:G1NewSizePercent=20 -XX:G1ReservePercent=20 -XX:G1HeapRegionSize=16M"
$now = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ss.000Z')
$entrada = [pscustomobject]@{
    name = $perfil; type = 'custom'; created = $now; lastUsed = $now; icon = $iconoPerfil
    lastVersionId = $VID; gameDir = $game; javaArgs = $jvmArgs
}
if (-not $j.profiles) { $j | Add-Member -NotePropertyName profiles -NotePropertyValue ([pscustomobject]@{}) -Force }
$j.profiles | Add-Member -NotePropertyName 'otero-realm-2026' -NotePropertyValue $entrada -Force
[IO.File]::WriteAllText($lp, ($j | ConvertTo-Json -Depth 20), (New-Object Text.UTF8Encoding($false)))
Ok "perfil creado (RAM $ram)"

Write-Host "`nLISTO. Abre tu launcher (oficial o SKLauncher), elige el perfil '$perfil' y juega." -ForegroundColor Green
Write-Host "Si usas SKLauncher/otro: elige la version '$VID' y como carpeta del juego: $game" -ForegroundColor Gray
