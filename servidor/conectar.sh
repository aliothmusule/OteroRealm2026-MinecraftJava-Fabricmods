#!/usr/bin/env bash
# Conexion para amigos. Dos metodos listos (se eligen con CONEXION en config.env):
#   playit  -> tunel gratis playit.gg (sin tocar el router, sirve con CGNAT)
#   upnp    -> abre los puertos del router automaticamente (conexion directa, sin salto extra)
#   ambos   -> intenta los dos a la vez
#   ninguno -> no hace nada
# Uso: ./conectar.sh [info|upnp|cerrar|playit|playit-bg|playit-stop|direcciones|auto|parar]   (sin argumentos: menu)
source "$(dirname "${BASH_SOURCE[0]}")/scripts/comun.sh"
cargar_config

# IP de la red de casa: la del adaptador con puerta de enlace (evita adaptadores virtuales como vEthernet de Hyper-V o WSL).
ip_local(){
  local ip=
  if es_windows; then
    ip="$(powershell -NoProfile -Command "(Get-NetIPConfiguration | Where-Object { \$_.IPv4DefaultGateway -and \$_.NetAdapter.Status -eq 'Up' } | Select-Object -First 1).IPv4Address.IPAddress" 2>/dev/null | tr -d '\r' | head -1)"
    [ -n "$ip" ] || ip="$(ipconfig 2>/dev/null | tr -d '\r' | sed -n 's/.*IPv4[^:]*: *//p' | grep -E '^(192\.168|10\.)' | head -1)"
  else
    ip="$(ip route get 1.1.1.1 2>/dev/null | sed -n 's/.* src \([0-9.]*\).*/\1/p' | head -1)"
    [ -n "$ip" ] || ip="$(hostname -I 2>/dev/null | awk '{print $1}')"
  fi
  echo "$ip"
}
ip_publica(){ curl -s --max-time 6 https://api.ipify.org; }
playit_exe(){ if es_windows; then echo _playit/playit.exe; else echo _playit/playit; fi; }
playit_corriendo(){ if es_windows; then tasklist 2>/dev/null | grep -qi 'playit.exe'; else pgrep -x playit >/dev/null 2>&1; fi; }

bajar_playit(){
  local exe url; exe="$(playit_exe)"; mkdir -p _playit
  [ -f "$exe" ] && return 0
  if es_windows; then url=https://github.com/playit-cloud/playit-agent/releases/latest/download/playit-windows-x86_64-signed.exe
  else url=https://github.com/playit-cloud/playit-agent/releases/latest/download/playit-linux-amd64; fi
  info "Descargando playit.gg..."; curl -fL -s -o "$exe" "$url" && chmod +x "$exe"
}

cmd_info(){
  asegurar_java
  local loc pub; loc="$(ip_local)"; pub="$(ip_publica)"
  echo "${CB}IP en tu red (amigos en tu casa):${C0}  ${loc:-?}:$PUERTO"
  echo "${CB}IP publica (amigos por internet):${C0}  ${pub:-?}:$PUERTO   (voz UDP $PUERTO_VOZ)"
  local up; up="$("$JAVA" scripts/Upnp.java info 2>&1)"; echo "$up" | sed 's/^/  /'
  local wan; wan="$(echo "$up" | sed -n 's/^IP WAN del router: //p')"
  if [ -n "$wan" ] && [ "$wan" != "$pub" ]; then warn "La IP del router ($wan) NO coincide con tu IP publica ($pub): hay CGNAT. Usa playit."
  elif [ -n "$wan" ]; then ok "Sin CGNAT: UPnP o apertura manual de puertos deberia funcionar."
  else warn "UPnP no responde: activalo en el router (o abre TCP $PUERTO y UDP $PUERTO_VOZ a mano) o usa playit."; fi
}

cmd_upnp(){
  asegurar_java
  warn "Abre TCP $PUERTO y UDP $PUERTO_VOZ en tu router hacia esta PC (./conectar.sh cerrar lo revierte)."
  "$JAVA" scripts/Upnp.java open tcp:$PUERTO udp:$PUERTO_VOZ
}
cmd_cerrar(){ asegurar_java; "$JAVA" scripts/Upnp.java close tcp:$PUERTO udp:$PUERTO_VOZ; }

cmd_playit(){ # en primer plano (para vincular la cuenta la primera vez)
  bajar_playit
  cat <<EOT
${CB}Primera vez:${C0} vincula el agente con tu cuenta en playit.gg y crea 2 tuneles:
  - Minecraft Java (TCP $PUERTO)   - UDP personalizado ($PUERTO_VOZ)
Luego pon las direcciones en config.env (PLAYIT_JAVA y PLAYIT_VOZ). Deja esta ventana abierta mientras jueguen.
EOT
  "$(playit_exe)"
}
cmd_playit_bg(){ # en segundo plano (minimizado); requiere haber vinculado la cuenta antes
  bajar_playit
  if playit_corriendo; then ok "playit ya esta en ejecucion"; return 0; fi
  if es_windows; then
    powershell -NoProfile -Command "Start-Process -FilePath '$(pwd -W)/$(playit_exe)' -WorkingDirectory '$(pwd -W)/_playit' -WindowStyle Minimized" \
      && : > _playit/.propio
  else nohup "$(playit_exe)" >> logs/playit.out 2>&1 & : > _playit/.propio; fi
  sleep 3; playit_corriendo && ok "playit iniciado (minimizado)" || warn "playit no arranco: ejecuta ./conectar.sh playit para vincular tu cuenta"
}
cmd_playit_stop(){
  if es_windows; then taskkill //IM playit.exe //F >/dev/null 2>&1; else pkill -x playit; fi
  rm -f _playit/.propio; ok "playit detenido"
}

cmd_direcciones(){
  local pub loc; loc="$(ip_local)"
  echo "${CB}Direcciones para tus amigos (modo: $CONEXION)${C0}"
  case "$CONEXION" in playit|ambos)
    echo "  Minecraft (playit):  ${PLAYIT_JAVA:-<falta PLAYIT_JAVA en config.env>}"
    echo "  Voz (playit, UDP):   ${PLAYIT_VOZ:-<falta PLAYIT_VOZ>}   [el servidor la anuncia solo]";; esac
  case "$CONEXION" in upnp|ambos)
    pub="$(ip_publica)"
    echo "  Minecraft (directo): ${pub:-?}:$PUERTO   (tu IP publica puede cambiar si reinicias el modem)";; esac
  echo "  En tu casa (LAN):    ${loc:-?}:$PUERTO"
}

cmd_auto(){ # lo llama iniciar.sh al arrancar (y panel.sh con SIN_UPNP=1: el panel abre/cierra UPnP segun el servidor)
  if [ "${SIN_UPNP:-}" = 1 ]; then
    case "$CONEXION" in
      upnp)  info "UPnP: se abre al encender el servidor y se cierra al apagarlo (lo controla el panel)";;
      ambos) cmd_playit_bg; info "UPnP: se abre al encender el servidor y se cierra al apagarlo (lo controla el panel)";;
    esac
    case "$CONEXION" in upnp|ambos) cmd_direcciones; return 0;; esac
  fi
  case "$CONEXION" in
    upnp)   cmd_upnp || warn "UPnP fallo: activalo en el router o cambia CONEXION=playit";;
    playit) cmd_playit_bg;;
    ambos)  cmd_playit_bg; cmd_upnp || warn "UPnP fallo (sigue funcionando por playit)";;
    *)      info "CONEXION=$CONEXION: solo LAN/local";;
  esac
  cmd_direcciones
}
cmd_parar(){ # lo llama iniciar.sh al cerrar
  case "$CONEXION" in upnp|ambos) cmd_cerrar >/dev/null 2>&1;; esac
  [ -f _playit/.propio ] && cmd_playit_stop >/dev/null 2>&1
  return 0
}

menu(){
  echo "${CB}Otero Realm - conexion (modo actual: $CONEXION)${C0}"
  echo " 1) Ver IPs y revisar CGNAT/UPnP    4) Playit en primer plano (vincular cuenta)"
  echo " 2) Abrir puertos con UPnP          5) Direcciones para compartir"
  echo " 3) Cerrar puertos UPnP             6) Salir"
  read -rp "Opcion: " o
  case "$o" in 1) cmd_info;; 2) cmd_upnp;; 3) cmd_cerrar;; 4) cmd_playit;; 5) cmd_direcciones;; *) exit 0;; esac
}

case "${1:-}" in
  info) cmd_info;; upnp) cmd_upnp;; cerrar) cmd_cerrar;; playit) cmd_playit;; playit-bg) cmd_playit_bg;;
  playit-stop) cmd_playit_stop;; direcciones) cmd_direcciones;; auto) cmd_auto;; parar) cmd_parar;;
  "") menu;;
  *) err "Opcion desconocida"; exit 1;;
esac
