#!/usr/bin/env bash
# Compila Otero Registro y copia el .jar a servidor/mods-incluidos (solo servidor: no va en el paquete de los jugadores).
# Se compila contra el .jar del servidor con nombres "intermediary" (el que deja Fabric en servidor/.fabric al arrancar una vez),
# Brigadier, Fabric Loader y el módulo de eventos de Fabric API. Uso (Git Bash): ./construir.sh
set -e
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$AQUI/../.." && pwd)"
S="$REPO/servidor"
cd "$AQUI"
JDK="$(ls -d "$S"/_java/jdk17-* 2>/dev/null | head -1)"
MC="$(ls "$S"/.fabric/remappedJars/minecraft-1.20.1-*/server-intermediary.jar 2>/dev/null | head -1)"
FAPI="$(ls "$S"/mods/fabric-api-*.jar 2>/dev/null | head -1)"
[ -n "$JDK" ] && [ -n "$MC" ] && [ -n "$FAPI" ] || { echo "Falta Java 17, el servidor arrancado una vez (.fabric) o Fabric API"; exit 1; }
mkdir -p build/libs
( cd build/libs && "$JDK/bin/jar" xf "$FAPI" META-INF/jars )
CP="$MC;$(ls "$S"/libraries/com/mojang/brigadier/*/brigadier-*.jar);$(ls "$S"/libraries/net/fabricmc/fabric-loader/*/fabric-loader-*.jar | head -1);$(ls "$S"/libraries/org/slf4j/slf4j-api/*/slf4j-api-*.jar | head -1)"
for m in fabric-lifecycle-events-v1 fabric-api-base; do CP="$CP;$(ls "$AQUI"/build/libs/META-INF/jars/$m-*.jar | head -1)"; done
command -v cygpath >/dev/null && CP="$(cygpath -w -p "$(echo "$CP" | tr ';' ':')")"   # Git Bash: javac quiere rutas de Windows
VERSION="$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' recursos/fabric.mod.json | head -1)"
SALIDA=build/clases-$VERSION
rm -rf "$SALIDA"; mkdir -p "$SALIDA"
"$JDK/bin/javac" --release 17 -encoding UTF-8 -proc:none -cp "$CP" -d "$SALIDA" src/mx/oterorealm/registro/*.java
cp recursos/fabric.mod.json "$SALIDA/"
JAR="otero-registro-1.20.1-$VERSION.jar"
"$JDK/bin/jar" --create --file "build/$JAR" -C "$SALIDA" .
cp "build/$JAR" "$REPO/servidor/mods-incluidos/"
echo "Listo: $JAR en servidor/mods-incluidos"
