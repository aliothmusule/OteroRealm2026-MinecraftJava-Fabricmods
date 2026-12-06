#!/usr/bin/env bash
# Prueba del modo CONSOLA PURA con Java real: sin panel, sin Python, sin RCON; los comandos entran por la consola.
# Requiere que el servidor y el panel esten apagados. Uso: bash herramientas/probar_consola.sh
cd "$(dirname "$0")/../servidor" || exit 1
fallos=0
chk(){ if [ "$1" = ok ]; then echo "OK    $2"; else echo "FALLA $2"; fallos=$((fallos+1)); fi; }
curl -s -o /dev/null --max-time 2 http://127.0.0.1:8765/api/estado && { echo "El panel esta corriendo: apagalo primero (./panel.sh stop)"; exit 2; }
rm -f logs/latest.log logs/.fin ../servidor-consola.out
(
  until grep -q 'Done (' logs/latest.log 2>/dev/null; do sleep 3; done
  sleep 2
  # --- comprobaciones con el servidor ya encendido (se escriben a un archivo) ---
  { netstat -ano -p TCP | grep -E ":25565 .*LISTENING" >/dev/null && echo "P25565=si" || echo "P25565=no"
    netstat -ano -p TCP | grep -E ":25575 .*LISTENING" >/dev/null && echo "P25575=si" || echo "P25575=no"
    curl -s -o /dev/null --max-time 2 http://127.0.0.1:8765/api/estado && echo "PANEL=si" || echo "PANEL=no"
    powershell -NoProfile -c "(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { \$_.CommandLine -like '*monitor.py*' } | Measure-Object).Count" | sed 's/^/PYMON=/'
  } > ../servidor-consola.chk
  echo "list"; sleep 3
  echo "say probando consola pura"; sleep 3
  echo "stop"
) | NO_BANER=1 bash ./iniciar.sh --consola > ../servidor-consola.out 2>&1
code=$?
sleep 2
echo "codigo de salida: $code"
chk "$([ "$code" = 0 ] && echo ok)" "el servidor arranca y se detiene limpio desde la consola"
grep -q "Modo CONSOLA PURA" ../servidor-consola.out && chk ok "el script anuncia el modo consola pura" || chk no "anuncio del modo consola"
grep -q "There are 0 of a max" ../servidor-consola.out && chk ok "el comando 'list' escrito en consola fue ejecutado" || chk no "comando list por consola"
grep -q "probando consola pura" logs/latest.log && chk ok "el comando 'say' se ejecuto (aparece en el registro)" || chk no "comando say por consola"
grep -q "P25565=si" ../servidor-consola.chk && chk ok "Minecraft escuchaba en 25565" || chk no "puerto 25565"
grep -q "P25575=no" ../servidor-consola.chk && chk ok "RCON NO estaba abierto (nada extra escuchando)" || chk no "RCON cerrado"
grep -q "PANEL=no" ../servidor-consola.chk && chk ok "no habia panel web" || chk no "sin panel"
grep -q "PYMON=0" ../servidor-consola.chk && chk ok "no habia ningun proceso de Python del panel" || chk no "sin python monitor"
n=$(powershell -NoProfile -c "(Get-CimInstance Win32_Process -Filter \"Name='java.exe'\" | Where-Object { \$_.CommandLine -like '*fabric-server-launch*' } | Measure-Object).Count")
[ "$n" = 0 ] && chk ok "Java salio (no quedo colgado)" || chk no "Java sigue vivo ($n)"
echo; [ "$fallos" = 0 ] && echo "RESULTADO: todo bien" || echo "RESULTADO: $fallos fallo(s)"
