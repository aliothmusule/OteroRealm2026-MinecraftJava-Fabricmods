#!/usr/bin/env bash
# Compila Otero Casa y corre sus pruebas. Con --instalar copia el .jar a servidor/mods-incluidos (solo servidor:
# no va en el paquete de los jugadores). Usa el Java 17 del servidor y el Gradle 8.7 de .herramientas/ (lo baja si falta).
# Uso (Git Bash): ./construir.sh [--instalar]
set -e
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$AQUI/../.." && pwd)"
JDK="$(ls -d "$REPO"/servidor/_java/jdk17-* 2>/dev/null | head -1)"
[ -n "$JDK" ] || { echo "Falta Java 17: ejecuta servidor/instalar.sh primero"; exit 1; }
export JAVA_HOME="$JDK"
GRADLE="$REPO/.herramientas/gradle-8.7/bin/gradle"
if [ ! -x "$GRADLE" ]; then
  mkdir -p "$REPO/.herramientas" && cd "$REPO/.herramientas"
  curl -fsSL -o gradle.zip https://services.gradle.org/distributions/gradle-8.7-bin.zip
  if command -v unzip >/dev/null; then unzip -q gradle.zip; else /c/Windows/System32/tar.exe -xf gradle.zip; fi
  rm -f gradle.zip
fi
cd "$AQUI"
"$GRADLE" --no-daemon build
JAR="$(ls build/libs/otero-casa-1.20.1-*.jar | grep -v -- '-sources' | head -1)"
if [ "$1" = "--instalar" ]; then
  rm -f "$REPO"/servidor/mods-incluidos/otero-casa-1.20.1-*.jar
  cp "$JAR" "$REPO/servidor/mods-incluidos/"
  echo "Listo: $(basename "$JAR") en servidor/mods-incluidos (se carga al reiniciar el servidor)"
else
  echo "Compilado: $JAR (no instalado; usa --instalar para copiarlo al servidor)"
fi
