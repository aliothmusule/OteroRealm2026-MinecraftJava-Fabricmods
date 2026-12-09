#!/usr/bin/env bash
# Funciones compartidas. Se carga con: source scripts/comun.sh
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$RAIZ" || exit 1

# --- colores ---
if [ -t 1 ] || [ -n "$FORCE_COLOR" ]; then
  C0=$'\e[0m'; CB=$'\e[1m'; CR=$'\e[31m'; CG=$'\e[32m'; CY=$'\e[33m'; CBL=$'\e[34m'; CM=$'\e[35m'; CC=$'\e[36m'
else C0=; CB=; CR=; CG=; CY=; CBL=; CM=; CC=; fi
ok(){ echo "${CG}✔${C0} $*"; }
info(){ echo "${CC}➜${C0} $*"; }
warn(){ echo "${CY}!${C0} $*"; }
err(){ echo "${CR}✘${C0} $*" >&2; }

# --- config.env (acepta CRLF de Windows y comentarios al final) ---
cargar_config(){
  [ -f config.env ] || { [ -f config.env.example ] && cp config.env.example config.env && warn "config.env no existia: se creo desde config.env.example. Editalo (JUGADORES, ADMINS, PLAYIT_*)."; }
  [ -f config.env ] || { err "Falta config.env"; exit 1; }
  while IFS= read -r l || [ -n "$l" ]; do
    l="${l%$'\r'}"
    case "$l" in ''|'#'*) continue;; esac
    k="${l%%=*}"; v="${l#*=}"
    v="${v%%  *}"; v="${v%%$'\t'*}"; v="${v%% #*}"
    export "$k=$v"
  done < config.env
}

buscar_python(){ # deja en PY el comando de Python 3 (python, python3 o py)
  local c
  for c in python python3 py; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c "import sys" >/dev/null 2>&1; then PY="$c"; return 0; fi
  done
  return 1
}

# Candado "modo servidor" (monitor/modo-servidor.json, lo escriben el panel y MODO-SERVIDOR.bat)
modo_servidor_activo(){ grep -Eq '"activo": *true' "$RAIZ/monitor/modo-servidor.json" 2>/dev/null; }

# Aviso sonoro en la PC (scripts/sonidos/<nombre>.wav) con SONIDOS=true. La tarea "Otero Realm\Sonido" lo reproduce en la sesión
# abierta de Windows, así suena aunque el servidor corra sin sesión; si no existe, se reproduce directo (sesión actual).
sonido(){
  es_windows && [ "${SONIDOS:-true}" = true ] || return 0
  schtasks //run //tn "\Otero Realm\Sonido" >/dev/null 2>&1 && return 0
  (pythonw scripts/sonido.py "${1:-encendiendo}" >/dev/null 2>&1 &)
}

es_windows(){ case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) return 0;; *) return 1;; esac; }

# Windows: desactiva QuickEdit en ESTA ventana de consola mientras corre el script (un clic dentro congelaria el servidor
# hasta pulsar una tecla). Se hace desde bash y no desde el .bat porque cmd.exe restaura el modo de la consola cada vez
# que termina un programa. El .exe se compila la primera vez con el csc.exe de .NET Framework (viene con Windows 10/11).
consola_sin_quickedit(){
  es_windows || return 0
  local src="$RAIZ/scripts/sin-quickedit.cs" exe="$RAIZ/scripts/sin-quickedit.exe" csc win
  win="$(cygpath -u "${WINDIR:-C:\\Windows}")"
  if [ ! -f "$exe" ] || [ "$src" -nt "$exe" ]; then
    for csc in "$win/Microsoft.NET/Framework64/v4.0.30319/csc.exe" "$win/Microsoft.NET/Framework/v4.0.30319/csc.exe"; do
      [ -f "$csc" ] && { "$csc" -nologo -optimize -target:exe "-out:$(cygpath -w "$exe")" "$(cygpath -w "$src")" >/dev/null 2>&1; break; }
    done
  fi
  [ -f "$exe" ] && "$exe" </dev/null >/dev/null 2>&1 && return 0
  warn "No se pudo desactivar QuickEdit: no hagas clic dentro de esta ventana (si el titulo dice 'Seleccionar', pulsa Esc)."
}

# --- Java 17: usa servidor/_java, luego el del sistema, luego lo descarga ---
buscar_java(){
  local j
  for j in _java/jdk17-*/bin/java.exe _java/jdk17-*/bin/java; do [ -x "$j" ] && { JAVA="$RAIZ/$j"; return 0; }; done
  if command -v java >/dev/null 2>&1 && java -version 2>&1 | grep -qE '"17\.'; then JAVA="$(command -v java)"; return 0; fi
  return 1
}
asegurar_java(){
  buscar_java && return 0
  info "Java 17 no encontrado. Descargando Temurin 17 (portable)..."
  local os arch ext
  if es_windows; then os=windows; ext=zip; else os=linux; ext=tar.gz; fi
  case "$(uname -m)" in x86_64|amd64) arch=x64;; aarch64|arm64) arch=aarch64;; *) arch=x64;; esac
  mkdir -p _java
  local url="https://api.adoptium.net/v3/binary/latest/17/ga/$os/$arch/jdk/hotspot/normal/eclipse"
  curl -fL --progress-bar -o "_java/jdk.$ext" "$url" || { err "No se pudo descargar Java"; exit 1; }
  local dir="_java/jdk17-$os"; mkdir -p "$dir"
  if [ "$ext" = zip ]; then
    # En Git Bash el tar de GNU no abre .zip: se usa unzip, o el tar de Windows (bsdtar), o PowerShell.
    local tmp="_java/_extraer"; rm -rf "$tmp"; mkdir -p "$tmp"
    if command -v unzip >/dev/null 2>&1; then unzip -q "_java/jdk.zip" -d "$tmp"
    elif [ -x /c/Windows/System32/tar.exe ]; then /c/Windows/System32/tar.exe -xf "_java/jdk.zip" -C "$tmp"
    else powershell -NoProfile -Command "Expand-Archive -Force -Path '$(pwd -W)/_java/jdk.zip' -DestinationPath '$(pwd -W)/$tmp'"; fi
    cp -r "$tmp"/*/. "$dir"/ && rm -rf "$tmp"
  else tar -xzf "_java/jdk.tar.gz" -C "$dir" --strip-components=1; fi
  rm -f _java/jdk.zip _java/jdk.tar.gz
  buscar_java || { err "Java quedo mal instalado"; exit 1; }
  ok "Java listo: $JAVA"
}

# --- escribe/actualiza un valor key=value en un archivo .properties ---
set_prop(){ # archivo clave valor
  local f="$1" k="$2" v="$3"
  [ -f "$f" ] || return 0
  if grep -q "^$k=" "$f"; then
    awk -v k="$k" -v v="$v" 'BEGIN{FS=OFS="="} $1==k{print k"="v; next} {print}' "$f" > "$f.tmp" && mv "$f.tmp" "$f"
  else printf '%s=%s\n' "$k" "$v" >> "$f"; fi
}

rcon_clave(){ # contrase#a RCON aleatoria, guardada en .rcon-pass (para comando.sh)
  [ -s .rcon-pass ] || head -c 24 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 24 > .rcon-pass
  cat .rcon-pass
}

escribir_propiedades(){
  local P=server.properties RCON; RCON="$(rcon_clave)"
  # server.properties lo maneja config.env: se regenera cada inicio.
  cat > $P <<EOP
#Generado por Otero Realm desde config.env (no edites a mano, edita config.env)
motd=\u00A7e\u00A7lOtero Realm \u00A76Java Edition 2026 \u00A77+Mods
server-port=${PUERTO}
online-mode=${ONLINE_MODE}
white-list=${WHITELIST}
enforce-whitelist=${WHITELIST}
max-players=${MAX_JUGADORES}
difficulty=${DIFICULTAD}
gamemode=${MODO_JUEGO}
pvp=${PVP}
enable-command-block=${COMMAND_BLOCKS}
view-distance=${VIEW_DISTANCE}
simulation-distance=${SIMULATION_DISTANCE}
level-name=${NOMBRE_MUNDO}
level-seed=${SEMILLA}
spawn-protection=0
allow-flight=true
enable-status=true
hide-online-players=false
prevent-proxy-connections=false
network-compression-threshold=256
sync-chunk-writes=false
max-tick-time=-1
op-permission-level=4
function-permission-level=2
enforce-secure-profile=false
require-resource-pack=false
use-native-transport=true
entity-broadcast-range-percentage=100
rate-limit=0
enable-rcon=${RCON_ACTIVO:-true}
rcon.port=${RCON_PUERTO:-25575}
rcon.password=${RCON}
broadcast-rcon-to-ops=false
EOP
}

preparar_voz(){
  local F=config/voicechat/voicechat-server.properties
  [ -f "$F" ] || return 0
  set_prop "$F" port "$PUERTO_VOZ"
  set_prop "$F" max_voice_distance "$VOZ_DISTANCIA"
  set_prop "$F" codec "$VOZ_CODEC"
  local vh="$VOZ_HOST"
  if [ -z "$vh" ]; then case "$CONEXION" in playit|ambos) vh="$PLAYIT_VOZ";; esac; fi
  set_prop "$F" voice_host "$vh"
  set_prop "$F" force_voice_chat false
  set_prop "$F" allow_recording true
}

preparar_jugadores(){
  # genera whitelist.json / ops.json con UUID offline (no premium)
  "$JAVA" scripts/Jugadores.java . "$ONLINE_MODE" "$JUGADORES" "$ADMINS" || warn "No se pudo actualizar whitelist/ops"
}

baner(){
  local t=("  ___  _____ _____ ____   ___    ____  _____    _    _     __  __ " " / _ \|_   _| ____|  _ \ / _ \  |  _ \| ____|  / \  | |   |  \/  |" "| | | | | | |  _| | |_) | | | | | |_) |  _|   / _ \ | |   | |\/| |" "| |_| | | | | |___|  _ <| |_| | |  _ <| |___ / ___ \| |___| |  | |" " \___/  |_| |_____|_| \_\\___/  |_| \_\_____/_/   \_\_____|_|  |_|")
  local cols=(226 220 220 214 214) i=0 l   # degradado amarillo -> dorado (256 colores)
  for l in "${t[@]}"; do printf '\e[1;38;5;%sm%s\e[0m\n' "${cols[$((i%5))]}" "$l"; i=$((i+1)); sleep 0.08 2>/dev/null; done
  printf '\e[1;38;5;178m   ✦ Java Edition 2026 · +mods · Simple Voice Chat ✦\e[0m\n\n'
}

# Firma corta de los mods del servidor (nombre + tamano de cada jar). Si cambia un mod, cambia la firma.
# El panel (monitor.py) calcula lo mismo: debe dar el mismo resultado.
# lista_mods: una linea "nombre tamano" por jar, ordenada; es lo que resume la firma y lo que se guarda al pre-generar.
lista_mods(){ ( cd "$RAIZ/mods" 2>/dev/null && for f in *.jar; do [ -f "$f" ] && echo "$f $(stat -c %s "$f")"; done | LC_ALL=C sort ); }
firma_mods(){ [ -d "$RAIZ/mods" ] || return 0; lista_mods | sha256sum | cut -c1-16; }
