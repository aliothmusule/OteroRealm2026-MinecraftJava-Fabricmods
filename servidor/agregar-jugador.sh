#!/usr/bin/env bash
# Agrega jugadores NO premium a la whitelist (y opcionalmente como admin).
# Uso: ./agregar-jugador.sh Nombre1 Nombre2      |      ./agregar-jugador.sh --admin Nombre
source "$(dirname "${BASH_SOURCE[0]}")/scripts/comun.sh"
cargar_config; asegurar_java
admin=""; [ "$1" = "--admin" ] && { admin=1; shift; }
[ $# -eq 0 ] && { err "Uso: $0 [--admin] Nombre ..."; exit 1; }
lista="$(IFS=,; echo "$*")"
if [ -n "$admin" ]; then "$JAVA" scripts/Jugadores.java . false "$lista" "$lista"; else "$JAVA" scripts/Jugadores.java . false "$lista" ""; fi
ok "Agregado(s): $lista  (si el servidor esta encendido, escribe /whitelist reload en su consola)"
