#!/usr/bin/env bash
# Respaldo del mundo (apaga el servidor antes, o se guardara a medias).
source "$(dirname "${BASH_SOURCE[0]}")/scripts/comun.sh"
cargar_config
[ -d "$NOMBRE_MUNDO" ] || { err "No existe la carpeta del mundo '$NOMBRE_MUNDO'"; exit 1; }
mkdir -p respaldos
f="respaldos/${NOMBRE_MUNDO}_$(date +%Y%m%d_%H%M%S).zip"
if command -v zip >/dev/null 2>&1; then zip -qr "$f" "$NOMBRE_MUNDO"; else tar -a -cf "$f" "$NOMBRE_MUNDO"; fi
ok "Respaldo creado: $f"
