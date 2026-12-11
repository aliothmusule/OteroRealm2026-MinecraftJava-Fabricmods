#!/usr/bin/env bash
# Compila Otero Canales y copia el .jar a servidor/mods-incluidos (solo servidor: no va en el paquete de los jugadores).
# Usa el Java 17 del servidor y la API que trae el propio .jar de Simple Voice Chat. Uso (Git Bash): ./construir.sh
set -e
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$AQUI/../.." && pwd)"
cd "$AQUI"
JDK="$(ls -d "$REPO"/servidor/_java/jdk17-* 2>/dev/null | head -1)"
API="$(ls "$REPO"/servidor/mods/voicechat-fabric-1.20.1-*.jar 2>/dev/null | head -1)"
[ -n "$JDK" ] && [ -n "$API" ] || { echo "Falta Java 17 o Simple Voice Chat: ejecuta servidor/instalar.sh primero"; exit 1; }
VERSION="$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' recursos/fabric.mod.json | head -1)"
SALIDA=build/clases-$VERSION
mkdir -p "$SALIDA"
cp "$API" build/voicechat.jar
"$JDK/bin/javac" --release 17 -encoding UTF-8 -proc:none -cp build/voicechat.jar -d "$SALIDA" src/mx/oterorealm/canales/*.java
cp recursos/fabric.mod.json "$SALIDA/"
JAR="otero-canales-1.20.1-$VERSION.jar"
"$JDK/bin/jar" --create --file "build/$JAR" -C "$SALIDA" .
cp "build/$JAR" "$REPO/servidor/mods-incluidos/"
echo "Listo: $JAR en servidor/mods-incluidos"
