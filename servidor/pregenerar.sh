#!/usr/bin/env bash
# Pre-genera el mapa con Chunky (hazlo de noche, sin jugadores). Uso: ./pregenerar.sh [radio]
exec "$(dirname "${BASH_SOURCE[0]}")/iniciar.sh" --pregen "$@"
