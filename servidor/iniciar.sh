#!/usr/bin/env bash
# Otero Realm - Java Edition 2026 :: inicia el servidor
# Uso:  ./iniciar.sh              arranque normal (con auto-reinicio si se cae) + panel web
#       ./iniciar.sh --consola    CONSOLA PURA: sin panel, sin Python, sin RCON; escribes los comandos aqui mismo
#       ./iniciar.sh --pregen [R] [--forzar]  pre-genera el mapa con Chunky (radio R) y apaga solo. Tiene CANDADO (ver MODPACK_CERRADO en config.env)
source "$(dirname "${BASH_SOURCE[0]}")/scripts/comun.sh"
cargar_config
[ -z "$NO_BANER" ] && baner

PREGEN=0; PREGEN_R="$PREGEN_RADIO"; FORZAR=0
for a in "$@"; do [ "$a" = "--forzar" ] && FORZAR=1; done
if [ "$1" = "--pregen" ]; then PREGEN=1; [ -n "$2" ] && [ "$2" != "--forzar" ] && PREGEN_R="$2"; fi

# ---- CANDADO de la pre-generacion ----
# Pre-generar "congela" el terreno con los mods de ESE momento (biomas, estructuras...). Si despues cambias mods, lo ya generado no los tiene.
# 1) Cerrado (MODPACK_CERRADO=false): PREGENERAR se niega.  2) Abierto: registra la firma de los mods en monitor/pregen.txt.
# 3) Si los mods o el mundo cambian despues, avisa y no deja repetir sin --forzar.
PREGEN_FILE=monitor/pregen.txt
FIRMA="$(firma_mods)"
pregen_val(){ grep -m1 "^$1=" "$PREGEN_FILE" 2>/dev/null | cut -d= -f2- | tr -d '\r'; }
if [ "$PREGEN" = 1 ]; then
  if [ "$MODPACK_CERRADO" != "true" ] && [ "$FORZAR" != 1 ]; then
    err "CANDADO CERRADO: todavia estas cambiando mods."
    echo "  Pre-generar fija el terreno con los mods de HOY; si agregas mods despues, el mapa ya generado no los tendra."
    echo "  Cuando el modpack este definitivo pon MODPACK_CERRADO=true en config.env y vuelve a ejecutar."
    exit 3
  fi
  prev_firma="$(pregen_val firma)"; prev_radio="$(pregen_val radio)"; prev_mundo="$(pregen_val mundo)"
  if [ -n "$prev_firma" ] && [ "$prev_mundo" = "$NOMBRE_MUNDO" ] && [ "$FORZAR" != 1 ]; then
    if [ "$prev_firma" != "$FIRMA" ]; then
      err "Los mods CAMBIARON desde la ultima pre-generacion ($(pregen_val fecha), radio $prev_radio)."
      echo "  Lo ya generado no tiene los mods nuevos. Opciones: (a) respalda y borra la carpeta '$NOMBRE_MUNDO' para pre-generar de cero,"
      echo "  o (b) sigue sobre lo existente con:  ./pregenerar.sh --forzar   (mezcla terreno viejo y nuevo)."
      exit 4
    fi
    if [ "${prev_radio:-0}" -ge "$PREGEN_R" ] 2>/dev/null; then
      ok "Ya esta pre-generado (radio $prev_radio, $(pregen_val fecha)) con estos mismos mods: no hace falta repetirlo."
      exit 0
    fi
  fi
elif [ -f "$PREGEN_FILE" ] && [ "$(pregen_val mundo)" = "$NOMBRE_MUNDO" ] && [ "$(pregen_val firma)" != "$FIRMA" ]; then
  warn "La pre-generacion ($(pregen_val fecha)) quedo DESACTUALIZADA: los mods cambiaron. El terreno ya generado no incluye lo nuevo."
fi
# consola pura: sin panel ni RCON (nada extra escuchando). Tambien con MONITOR=false en config.env
SIN_PANEL=0; if [ "$1" = "--consola" ] || [ "${MONITOR:-true}" = "false" ]; then SIN_PANEL=1; fi
[ "$SIN_PANEL" = 1 ] && export RCON_ACTIVO=false

asegurar_java
if [ "$ACEPTO_EULA" != "true" ]; then err "Pon ACEPTO_EULA=true en config.env (https://aka.ms/MinecraftEULA)"; exit 1; fi
echo "eula=true" > eula.txt
[ -f fabric-server-launch.jar ] || { err "Falta fabric-server-launch.jar (corre instalar.sh)"; exit 1; }

escribir_propiedades
preparar_voz
preparar_jugadores

JVM=(-Xms"$RAM_MIN" -Xmx"$RAM_MAX" -Dfile.encoding=UTF-8
  -XX:+UseG1GC -XX:+ParallelRefProcEnabled -XX:MaxGCPauseMillis=200 -XX:+UnlockExperimentalVMOptions
  -XX:+DisableExplicitGC -XX:G1NewSizePercent=30 -XX:G1MaxNewSizePercent=40 -XX:G1HeapRegionSize=8M
  -XX:G1ReservePercent=20 -XX:G1HeapWastePercent=5 -XX:G1MixedGCCountTarget=4
  -XX:InitiatingHeapOccupancyPercent=15 -XX:G1MixedGCLiveThresholdPercent=90
  -XX:G1RSetUpdatingPauseTimePercent=5 -XX:SurvivorRatio=32 -XX:+PerfDisableSharedMem -XX:MaxTenuringThreshold=1)

info "RAM: min $RAM_MIN / max $RAM_MAX | puerto $PUERTO (TCP) + voz $PUERTO_VOZ (UDP) | online-mode=$ONLINE_MODE | whitelist=$WHITELIST"
mkdir -p logs

# El panel (scripts/monitor.py, PANEL.bat) es independiente del servidor y controla la energia y la conexion.
# Si el panel no esta corriendo y hay Python, se levanta aqui (queda vivo aunque el servidor se apague).
if [ "${MONITOR:-true}" = "true" ] && [ "$PREGEN" != 1 ] && [ "$SIN_PANEL" != 1 ]; then
  if ! bash ./panel.sh start >/dev/null 2>&1; then
    # Via sin Python: el panel no arranco (no hay Python 3 o fallo). El servidor sigue igual y este script
    # se encarga de abrir y cerrar la conexion, como en --consola.
    warn "Panel no disponible (requiere Python 3). Se continua sin panel: conexion controlada por este script."
    warn "Para ver el estado sin navegador: MONITOR-CONSOLA.bat"
    SIN_PANEL=1
  fi
fi

# sin panel nadie mas abre la conexion (playit/UPnP): este script lo hace y lo cierra al salir
if [ "$SIN_PANEL" = 1 ] && [ "$PREGEN" != 1 ]; then
  if curl -s -o /dev/null --max-time 2 "http://127.0.0.1:${MONITOR_PUERTO:-8765}/api/estado"; then
    warn "Hay un panel corriendo: usa el panel para controlar la conexion."
  else
    info "Modo CONSOLA PURA: sin panel. Los comandos se escriben aqui (ej: list, say Hola, stop)."
    bash ./conectar.sh auto
    trap 'bash ./conectar.sh parar >/dev/null 2>&1' EXIT
  fi
fi

# libera el puerto si el mini-servidor "Cerrado" lo estaba usando
liberar_puerto(){
  if es_windows; then taskkill //IM cerrado.exe //F >/dev/null 2>&1; else pkill -x cerrado >/dev/null 2>&1; pkill -f scripts/cerrado.py >/dev/null 2>&1; fi
  # cada sondeo con limite de 3 s: en Git Bash una conexion /dev/tcp puede quedarse en SYN_SENT sin fin y bloquear el arranque
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    timeout 3 bash -c "exec 3<>/dev/tcp/127.0.0.1/$PUERTO" 2>/dev/null && sleep 1 || break
  done
}

# Termina el proceso java (en Git Bash se usa el PID de Windows con taskkill).
matar_java(){
  local pid="$1" wp
  if es_windows && [ -r "/proc/$pid/winpid" ]; then wp="$(cat "/proc/$pid/winpid")"; taskkill //PID "$wp" //T //F >/dev/null 2>&1; fi
  kill -9 "$pid" 2>/dev/null
}

# Algunos mods dejan hilos vivos y java no termina despues de guardar el mundo (0 % de CPU, indefinidamente).
# Si tras "Stopping server" + "All dimensions are saved" el proceso no sale en APAGADO_TIMEOUT s (60 por defecto),
# se termina y se cuenta como apagado normal: el mundo ya esta guardado.
vigilar_apagado(){
  local pid="$1" visto=0 limite="${APAGADO_TIMEOUT:-60}"
  while kill -0 "$pid" 2>/dev/null; do
    if [ "$visto" = 0 ]; then
      # solo el registro de ESTE arranque (latest.log se reemplaza al iniciar java)
      if [ logs/latest.log -nt logs/.lanzado ] && grep -q 'Stopping server' logs/latest.log 2>/dev/null \
         && grep -q 'All dimensions are saved' logs/latest.log 2>/dev/null; then visto=$SECONDS; fi
    elif [ $((SECONDS - visto)) -ge "$limite" ]; then
      warn "El mundo ya se guardo pero java no termino en ${limite} s: se cierra a la fuerza."
      : > logs/.forzado; matar_java "$pid"; return 0
    fi
    sleep 3
  done
}

lanzar(){
  rm -f logs/.fin logs/.forzado; liberar_puerto; : > logs/.arrancando; : > logs/.lanzado
  exec 3<&0     # java va en segundo plano; se le pasa la entrada de la consola (o del pipe de --pregen) por el fd 3
  "$JAVA" "${JVM[@]}" -jar fabric-server-launch.jar nogui <&3 &
  local pid=$! c
  vigilar_apagado "$pid" &
  local vig=$!
  wait "$pid"; c=$?
  kill "$vig" 2>/dev/null; wait "$vig" 2>/dev/null
  exec 3<&-
  [ -f logs/.forzado ] && c=0
  rm -f logs/.arrancando logs/.lanzado logs/.forzado; touch logs/.fin; return $c
}

if [ "$PREGEN" = 1 ]; then
  info "Pre-generando radio $PREGEN_R (mapa de $((PREGEN_R*2))x$((PREGEN_R*2))). Se apaga solo al terminar."
  rm -f logs/latest.log logs/.fin
  (
    until grep -q 'Done (' logs/latest.log 2>/dev/null; do [ -f logs/.fin ] && exit 1; sleep 2; done
    echo "chunky world minecraft:overworld"
    echo "chunky radius $PREGEN_R"
    echo "chunky start"
    until grep -q 'Task finished' logs/latest.log 2>/dev/null; do [ -f logs/.fin ] && exit 1; sleep 5; done
    sleep 3; echo "stop"
  ) | lanzar
  st="${PIPESTATUS[1]}"
  if [ "$st" = 0 ]; then
    mkdir -p monitor
    { echo "firma=$FIRMA"; echo "radio=$PREGEN_R"; echo "fecha=$(date '+%Y-%m-%d %H:%M')"; echo "mundo=$NOMBRE_MUNDO"; echo "mods=$(ls mods/*.jar | wc -l)"; } > "$PREGEN_FILE"
    ok "Pre-generacion terminada y registrada (monitor/pregen.txt)."
  else err "El servidor fallo durante la pre-generacion."; fi
  exit "$st"
fi

while true; do
  lanzar; code=$?
  if [ -f .reiniciar ]; then rm -f .reiniciar; info "Reiniciando por orden del panel..."; sleep 3; continue; fi
  if [ -f .apagar ]; then rm -f .apagar; info "Apagado pedido por el panel."; break; fi
  [ "$code" = 0 ] && break
  [ "$AUTO_REINICIO" != "true" ] && { err "El servidor se cerro (codigo $code)."; exit "$code"; }
  warn "El servidor se cayo (codigo $code). Reiniciando en 10 s... (Ctrl+C para cancelar)"
  sleep 10
done
ok "Servidor detenido."
