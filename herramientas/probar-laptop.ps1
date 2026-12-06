# Otero Realm :: ¿aguanta esta laptop como servidor?  (Windows, sin instalar nada: solo PowerShell)
# Mide un hilo y todos los hilos del procesador, lo compara con la PC donde se midio el servidor real y da un veredicto + config recomendada.
$ErrorActionPreference = 'SilentlyContinue'
# ---- referencia medida en la PC principal (Athlon 3000G, 2 nucleos / 4 hilos, servidor real con ~280 mods) ----
$RefUno = 336.4          # millones de operaciones/s, 1 hilo
$RefTodos = 803.6      # millones de operaciones/s, todos los hilos
$BootRef = 200                 # s que tarda en cargar el servidor en la PC de referencia sin otra carga
$NucleosIdle = 0.15        # nucleos de la PC de referencia que usa el servidor en reposo (sin jugadores)

Add-Type -TypeDefinition @"
using System; using System.Diagnostics; using System.Threading.Tasks;
public static class Bench {
  static double Uno(int ms) { var sw = Stopwatch.StartNew(); long n = 0; uint x = 12345; double acc = 0;
    while (sw.ElapsedMilliseconds < ms) { for (int i = 0; i < 100000; i++) { x = x * 1664525u + 1013904223u; acc += Math.Sqrt((x & 0xFFFF) + 1); n++; } }
    return n / (sw.Elapsed.TotalSeconds * 1e6); }
  public static double RunUno(int ms) { return Uno(ms); }
  public static double RunTodos(int ms, int hilos) { double total = 0; object l = new object();
    Parallel.For(0, hilos, new ParallelOptions { MaxDegreeOfParallelism = hilos }, i => { double r = Uno(ms); lock (l) total += r; }); return total; }
}
"@

$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$hilos = [Environment]::ProcessorCount
$ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1)
$disco = (Get-PhysicalDisk | Select-Object -First 1).MediaType
$bateria = [bool](Get-CimInstance Win32_Battery)
Write-Host "`n=== Esta laptop ===" -ForegroundColor Cyan
Write-Host ("Procesador : {0}" -f $cpu.Name.Trim())
Write-Host ("Nucleos/hilos: {0}/{1} | reloj max {2} MHz" -f $cpu.NumberOfCores, $hilos, $cpu.MaxClockSpeed)
Write-Host ("RAM        : {0} GB | Disco: {1}" -f $ram, $(if ($disco) { $disco } else { 'desconocido' }))
Write-Host "`nMidiendo en 2 fases: rapida (10 s) y sostenida (25 s). En total ~40 s; no uses la laptop..."
[void][Bench]::RunUno(500)                      # calentar
$uno = [Bench]::RunUno(3000)
$todos = [Bench]::RunTodos(3000, $hilos)
$rUno = $uno / $RefUno; $rTodos = $todos / $RefTodos
Write-Host ("`nUn hilo   : {0:N1}  ({1:P0} de la PC principal)" -f $uno, $rUno)
Write-Host ("Todos     : {0:N1}  ({1:P0} de la PC principal)" -f $todos, $rTodos)

# ---- prueba sostenida: una laptop delgada gasta su 'turbo' en segundos y luego baja el reloj por calor ----
Write-Host "`nPrueba sostenida (25 s mas)..."
$rondas = @(); 1..6 | ForEach-Object { $rondas += [Bench]::RunTodos(4000, $hilos) }
$sost = ($rondas[-2] + $rondas[-1]) / 2
$factor = [math]::Min(1, $sost / [math]::Max($todos, 0.1))
Write-Host ("Sostenido : {0:N1}  ({1:P0} de lo que dio al inicio)" -f $sost, $factor)
if ($factor -lt 0.85) { Write-Host "  -> Esta laptop baja su rendimiento al calentarse: las estimaciones de abajo ya lo descuentan." -ForegroundColor Yellow }
$rUno = $rUno * $factor      # de aqui en adelante se usa el rendimiento SOSTENIDO, que es el que importa para un servidor

# ---- estimaciones ----
$boot = [math]::Round($BootRef / [math]::Max($rUno, 0.05) / 60, 1)
$idleNucleos = $NucleosIdle / [math]::Max($rUno, 0.05)
$usoIdle = $idleNucleos / $hilos
Write-Host "`n=== Estimacion para el servidor Otero Realm ===" -ForegroundColor Cyan
Write-Host ("Carga del servidor : ~{0} min (en la PC principal ~{1:N1} min)" -f $boot, ($BootRef / 60))
Write-Host ("CPU en reposo      : ~{0:P0} de esta laptop (sin jugadores)" -f $usoIdle)
$ramServ = [math]::Max(6, [math]::Min([math]::Floor($ram - 5), 12))   # el pack necesita 6G como minimo (con menos, Java se queda sin memoria)
if ($ram -lt 10) { Write-Host ("`nRAM: con {0} GB el servidor (6G) deja a Windows con ~{1:N1} GB: funciona muy justo y puede ir lento. Con 16 GB queda comodo." -f $ram, ($ram - 6)) -ForegroundColor Yellow }
$veredicto = if ($rUno -ge 0.85) { 'SI en procesador (la prueba es corta y sintetica: confirmalo corriendo el servidor 15 min y mirando CPU y RAM).' }
             elseif ($rUno -ge 0.55) { 'SI, JUSTA: carga lenta y con 3-4 jugadores o explorando habra lag; usa distancias bajas y mundo pre-generado.' }
             elseif ($rUno -ge 0.35) { 'RIESGOSO: arranca, pero con jugadores explorando el servidor va a ir con lag. Recomendado quitar mods pesados.' }
             else { 'NO RECOMENDADO con este modpack: el procesador es demasiado lento. Mejor usarlo solo para respaldos/mundo chico o cambiar de equipo.' }
Write-Host "`nVEREDICTO: $veredicto" -ForegroundColor $(if ($rUno -ge 0.55) { 'Green' } elseif ($rUno -ge 0.35) { 'Yellow' } else { 'Red' })
Write-Host "`n=== config.env recomendada para esta laptop ===" -ForegroundColor Cyan
$vd = if ($rUno -ge 0.85) { '8' } elseif ($rUno -ge 0.55) { '6' } else { '5' }
$sd = if ($rUno -ge 0.85) { '5' } elseif ($rUno -ge 0.55) { '4' } else { '3' }
Write-Host ("RAM_MAX={0}G`nRAM_MIN={0}G`nVIEW_DISTANCE={1}`nSIMULATION_DISTANCE={2}`nMAX_JUGADORES={3}" -f $ramServ, $vd, $sd, $(if ($rUno -ge 0.85) { 10 } elseif ($rUno -ge 0.55) { 6 } else { 4 }))
Write-Host "`nConsejos: usa SSD, conectala al cargador con plan 'Alto rendimiento', cierra todo lo demas, y corre PREGENERAR.bat una noche antes de jugar."
if ($bateria) { Write-Host "(Tiene bateria: dejala siempre enchufada.)" }
Write-Host "`nCopia y pegale esto a Claude:" -ForegroundColor DarkGray
Write-Host ("CPU={0} | hilos={1} | RAM={2}GB | disco={3} | uno={4:N1} todos={5:N1} | ratio_uno={6:P0}" -f $cpu.Name.Trim(), $hilos, $ram, $disco, $uno, $todos, $rUno) -ForegroundColor DarkGray
