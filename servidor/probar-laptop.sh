#!/usr/bin/env bash
# Otero Realm :: ¿aguanta esta computadora como servidor?   (Linux o Git Bash en Windows; no instala nada)
# Mide un hilo y todos los hilos del procesador, lo compara con la PC donde se midió el servidor real y da un veredicto
# con la configuración recomendada. Equivale a probar-laptop.ps1 / PROBAR-LAPTOP.bat (Windows).
# Uso: ./probar-laptop.sh        Durante la prueba (~20 s) no uses el equipo.
set -u

# ---- referencia medida en la PC principal (Athlon 3000G, 2 núcleos / 4 hilos, servidor real con ~280 mods) ----
# Unidades: millones de iteraciones por segundo de este mismo benchmark (awk).
REF_UNO=3.30
REF_TODOS=8.10
BOOT_REF=200            # s que tarda en cargar el servidor en la PC de referencia, sin otra carga
NUCLEOS_IDLE=0.15       # núcleos de la PC de referencia que usa el servidor en reposo (sin jugadores)
N=${PRUEBA_N:-2500000}  # iteraciones por hilo

hilos() { nproc 2>/dev/null || getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1; }
ahora() { date +%s.%N; }
carga() { awk -v n="$N" 'BEGIN{x=12345;a=0;for(i=0;i<n;i++){x=(x*1664525+1013904223)%4294967296;a+=sqrt((x%65536)+1)}print a}' > /dev/null; }

# Mide con k procesos a la vez y devuelve millones de iteraciones por segundo (total).
medir() {
  local k=$1 t0 t1 i
  t0=$(ahora)
  for ((i = 0; i < k; i++)); do carga & done
  wait
  t1=$(ahora)
  awk -v n="$N" -v k="$k" -v a="$t0" -v b="$t1" 'BEGIN{printf "%.2f", n*k/(b-a)/1e6}'
}
mejor3() { printf '%s\n' "$1" "$2" "$3" | sort -n | tail -1; }   # el mejor de 3: el menos afectado por otros programas

modelo_cpu() {
  if [ -r /proc/cpuinfo ] && grep -q 'model name' /proc/cpuinfo; then grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | sed 's/^ *//'
  elif command -v powershell >/dev/null 2>&1; then powershell -NoProfile -Command "(Get-CimInstance Win32_Processor | Select-Object -First 1).Name" 2>/dev/null | tr -d '\r'
  else echo desconocido; fi
}
ram_gb() {
  if [ -r /proc/meminfo ]; then awk '/MemTotal/{printf "%.1f", $2/1048576}' /proc/meminfo
  else echo 0; fi
}
bateria() { ls /sys/class/power_supply/BAT* >/dev/null 2>&1 && echo 1 || echo 0; }

H=$(hilos); RAM=$(ram_gb); CPU=$(modelo_cpu)
echo
echo "=== Esta computadora ==="
echo "Procesador : $CPU"
echo "Hilos      : $H"
echo "RAM        : $RAM GB"
echo
echo "Midiendo en 2 fases: rápida (~15 s) y sostenida (~25 s). En total ~40 s; no uses el equipo…"
medir 1 > /dev/null                                  # calentar
u1=$(medir 1); u2=$(medir 1); u3=$(medir 1); UNO=$(mejor3 "$u1" "$u2" "$u3")
t1=$(medir "$H"); t2=$(medir "$H"); t3=$(medir "$H"); TODOS=$(mejor3 "$t1" "$t2" "$t3")
R_UNO=$(awk -v a="$UNO" -v b="$REF_UNO" 'BEGIN{printf "%.3f", a/b}')
R_TODOS=$(awk -v a="$TODOS" -v b="$REF_TODOS" 'BEGIN{printf "%.3f", a/b}')
pct() { awk -v r="$1" 'BEGIN{printf "%d %%", r*100+0.5}'; }
echo
echo "Un hilo   : $UNO   ($(pct "$R_UNO") de la PC principal)"
echo "Todos     : $TODOS   ($(pct "$R_TODOS") de la PC principal)"

# ---- prueba sostenida: una laptop delgada gasta su turbo en segundos y luego baja el reloj por calor ----
echo; echo "Prueba sostenida (unos 25 s más)…"
RONDAS=(); for ((r = 0; r < 6; r++)); do RONDAS+=("$(medir "$H")"); done
SOST=$(awk -v a="${RONDAS[4]}" -v b="${RONDAS[5]}" 'BEGIN{printf "%.2f", (a+b)/2}')
FACTOR=$(awk -v s="$SOST" -v t="$TODOS" 'BEGIN{f=s/(t>0.01?t:0.01); if(f>1)f=1; printf "%.3f", f}')
echo "Sostenido : $SOST   ($(pct "$FACTOR") de lo que dio al inicio)"
awk -v f="$FACTOR" 'BEGIN{exit !(f<0.85)}' && echo "  -> Esta computadora baja su rendimiento al calentarse: las estimaciones de abajo ya lo descuentan."
R_UNO=$(awk -v r="$R_UNO" -v f="$FACTOR" 'BEGIN{printf "%.3f", r*f}')   # desde aquí se usa el rendimiento SOSTENIDO

BOOT=$(awk -v b="$BOOT_REF" -v r="$R_UNO" 'BEGIN{if(r<0.05)r=0.05; printf "%.1f", b/r/60}')
USO=$(awk -v n="$NUCLEOS_IDLE" -v r="$R_UNO" -v h="$H" 'BEGIN{if(r<0.05)r=0.05; printf "%d", n/r/h*100+0.5}')
echo
echo "=== Estimación para el servidor Otero Realm ==="
echo "Carga del servidor : ~$BOOT min (en la PC principal ~$(awk -v b=$BOOT_REF 'BEGIN{printf "%.1f", b/60}') min)"
echo "CPU en reposo      : ~$USO % de esta computadora (sin jugadores)"

nivel=$(awk -v r="$R_UNO" 'BEGIN{print (r>=0.85)?3:(r>=0.55)?2:(r>=0.35)?1:0}')
case $nivel in
  3) V='SÍ en procesador (la prueba es corta y sintética: confírmalo corriendo el servidor 15 min y mirando CPU y RAM).'; VD=8; SD=5; MJ=10;;
  2) V='SÍ, JUSTA: carga lenta y con 3-4 jugadores o explorando habrá lag; usa distancias bajas y mundo pre-generado.'; VD=6; SD=4; MJ=6;;
  1) V='RIESGOSO: arranca, pero con jugadores explorando va a ir con lag. Recomendado quitar mods pesados.'; VD=5; SD=3; MJ=4;;
  *) V='NO RECOMENDADO con este modpack: el procesador es demasiado lento. Úsala solo para respaldos o un mundo chico.'; VD=5; SD=3; MJ=4;;
esac
echo
echo "VEREDICTO: $V"
RAMSRV=$(awk -v r="$RAM" 'BEGIN{x=int(r-5); if(x>12)x=12; if(x<6)x=6; print x}')   # el pack necesita 6G como mínimo
awk -v r="$RAM" 'BEGIN{ if (r < 10) printf "\nRAM: con %.1f GB el servidor (6G) deja al sistema con ~%.1f GB: funciona muy justo y puede ir lento. Con 16 GB queda cómodo.\n", r, r-6 }'
echo
echo "=== config.env recomendada para esta computadora ==="
printf 'RAM_MAX=%sG\nRAM_MIN=%sG\nVIEW_DISTANCE=%s\nSIMULATION_DISTANCE=%s\nMAX_JUGADORES=%s\n' "$RAMSRV" "$RAMSRV" "$VD" "$SD" "$MJ"
awk -v r="$RAM" 'BEGIN{if (r < 8) print "(Ojo: con menos de 8 GB de RAM el pack no cabe cómodo; el mínimo práctico es RAM_MAX=6G.)"}'
echo
echo "Consejos: usa SSD, conéctala al cargador con plan de alto rendimiento, cierra todo lo demás y corre PREGENERAR.bat una noche antes de jugar."
[ "$(bateria)" = 1 ] && echo "(Tiene batería: déjala siempre enchufada.)"
echo
echo "Copia y pégale esto a Claude:"
echo "CPU=$CPU | hilos=$H | RAM=${RAM}GB | uno=$UNO todos=$TODOS | ratio_uno=$(pct "$R_UNO")"
