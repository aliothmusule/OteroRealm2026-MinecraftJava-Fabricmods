#!/usr/bin/env bash
# Compila Otero Altavoz, corre sus pruebas y copia el .jar a servidor/mods-incluidos y cliente/payload/mods.
# Usa el Java 17 del servidor (servidor/_java) y descarga Gradle 8.7 en .herramientas/ si no está.
# Uso (Git Bash): ./construir.sh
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
JAR="$(ls build/libs/otero-altavoz-1.20.1-*.jar | grep -v -- '-sources' | head -1)"
for destino in "$REPO/servidor/mods-incluidos" "$REPO/cliente/payload/mods"; do
  rm -f "$destino"/otero-altavoz-1.20.1-*.jar
  cp "$JAR" "$destino/"
done
echo "Listo: $(basename "$JAR") en servidor/mods-incluidos y cliente/payload/mods"
