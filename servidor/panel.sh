#!/usr/bin/env bash
# Panel de administracion de Otero Realm (independiente del servidor de Minecraft).
#   ./panel.sh start    levanta el panel en segundo plano si no esta corriendo y abre la conexion (playit/UPnP segun CONEXION)
#   ./panel.sh stop     detiene el panel (y cierra UPnP / playit propio)
#   ./panel.sh status   dice si esta corriendo
#   ./panel.sh          lo deja en primer plano (Ctrl+C para cerrar)
source "$(dirname "${BASH_SOURCE[0]}")/scripts/comun.sh"
cargar_config
PUERTO_PANEL="${MONITOR_PUERTO:-8765}"
mkdir -p logs

buscar_python(){
  for c in python python3 py; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c "import sys" >/dev/null 2>&1; then PY="$c"; return 0; fi
  done
  return 1
}
corriendo(){ curl -s -o /dev/null --max-time 2 "http://127.0.0.1:$PUERTO_PANEL/api/estado"; }
cmd_python(){ "$PY" scripts/monitor.py --puerto "$PUERTO_PANEL" ${MONITOR_EXTERNO:+--externo "$MONITOR_EXTERNO"}; }

case "${1:-fg}" in
  status) corriendo && ok "Panel activo en http://127.0.0.1:$PUERTO_PANEL" || { warn "Panel apagado"; exit 1; } ;;
  stop)
    if es_windows; then
      powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { \$_.CommandLine -like '*scripts*monitor.py*' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }" >/dev/null 2>&1
    else pkill -f scripts/monitor.py; fi
    if es_windows; then taskkill //IM cerrado.exe //F >/dev/null 2>&1; else pkill -x cerrado >/dev/null 2>&1; pkill -f scripts/cerrado.py >/dev/null 2>&1; fi
    bash ./conectar.sh parar >/dev/null 2>&1; ok "Panel detenido" ;;
  start)
    corriendo && { ok "Panel ya activo: http://127.0.0.1:$PUERTO_PANEL"; exit 0; }
    buscar_python || { warn "Python 3 no encontrado: sin panel (instala Python para activarlo)"; exit 1; }
    bash ./conectar.sh auto >> logs/conexion.out 2>&1
    nohup bash -c "cd '$RAIZ' && $PY scripts/monitor.py --puerto $PUERTO_PANEL ${MONITOR_EXTERNO:+--externo $MONITOR_EXTERNO}" >> logs/monitor.out 2>&1 &
    for _ in 1 2 3 4 5 6 7 8 9 10; do corriendo && break; sleep 1; done
    corriendo && ok "Panel activo: http://127.0.0.1:$PUERTO_PANEL" || { err "El panel no arranco (ver logs/monitor.out)"; exit 1; } ;;
  *)
    buscar_python || { err "Python 3 no encontrado"; exit 1; }
    bash ./conectar.sh auto
    trap 'bash ./conectar.sh parar >/dev/null 2>&1' EXIT
    info "Panel en http://127.0.0.1:$PUERTO_PANEL  (Ctrl+C para cerrar)"
    cmd_python ;;
esac
