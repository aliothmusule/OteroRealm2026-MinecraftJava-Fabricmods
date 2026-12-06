#!/usr/bin/env bash
# Instala/repara lo necesario en una maquina nueva (ej. la laptop):
# Java 17 portable, Fabric server 1.20.1, los mods de mods-manifest.tsv (se descargan con SHA-512) y los de mods-incluidos/.
source "$(dirname "${BASH_SOURCE[0]}")/scripts/comun.sh"
cargar_config
asegurar_java
MC=1.20.1; LOADER=0.19.3
if [ ! -f fabric-server-launch.jar ] || [ ! -d libraries ]; then
  info "Instalando Fabric $LOADER para Minecraft $MC..."
  curl -fL -o fabric-installer.jar https://maven.fabricmc.net/net/fabricmc/fabric-installer/1.1.2/fabric-installer-1.1.2.jar \
    && "$JAVA" -jar fabric-installer.jar server -mcversion $MC -loader $LOADER -downloadMinecraft -dir . && rm -f fabric-installer.jar
fi
mkdir -p mods
if [ -f mods-manifest.tsv ]; then
  while IFS='|' read -r n u h; do
    n=$(printf %s "$n" | tr -d '\r'); h=$(printf %s "$h" | tr -d '\r')
    [ -z "$n" ] && continue
    if [ -f "mods/$n" ]; then continue; fi
    info "Descargando $n"
    curl -fsSL -o "mods/$n" "$u" || { err "Fallo $n"; continue; }
    if command -v sha512sum >/dev/null 2>&1 && [ "$(sha512sum "mods/$n" | cut -d' ' -f1)" != "$h" ]; then err "Hash incorrecto en $n (se borra)"; rm -f "mods/$n"; fi
  done < mods-manifest.tsv
fi
# Mods que el modpack original trae empaquetados (no tienen URL de descarga): vienen en mods-incluidos/
if [ -d mods-incluidos ]; then
  for f in mods-incluidos/*.jar; do
    [ -f "$f" ] && [ ! -f "mods/$(basename "$f")" ] && { info "Copiando $(basename "$f")"; cp "$f" mods/; }
  done
fi
# Mods que ya no estan en el manifest ni en mods-incluidos/ (quitados del modpack): se mueven a mods-retirados/.
# No se borran, por si alguno se agrego a mano; si es asi, basta con devolverlo a mods/.
if [ -f mods-manifest.tsv ]; then
  for f in mods/*.jar; do
    [ -f "$f" ] || continue
    b="$(basename "$f")"
    cut -d'|' -f1 mods-manifest.tsv | tr -d '\r' | grep -qxF "$b" && continue
    [ -f "mods-incluidos/$b" ] && continue
    mkdir -p mods-retirados; mv -f "$f" mods-retirados/ && warn "Retirado (ya no esta en el modpack): $b -> mods-retirados/"
  done
fi
ok "Listo: $(ls mods/*.jar 2>/dev/null | wc -l) mods. Ahora ejecuta ./iniciar.sh"
