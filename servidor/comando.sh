#!/usr/bin/env bash
# Manda un comando a la consola del servidor encendido (RCON local).
# Ej: ./comando.sh gamemode creative NombreJugador     ./comando.sh say Hola     ./comando.sh whitelist reload
source "$(dirname "${BASH_SOURCE[0]}")/scripts/comun.sh"
cargar_config; asegurar_java
[ $# -eq 0 ] && { err "Uso: $0 <comando sin />"; exit 1; }
"$JAVA" scripts/Rcon.java "${RCON_PUERTO:-25575}" "$(cat .rcon-pass)" "$@"
