@echo off
rem Arma dist\OteroRealm2026-Amigos.zip (cliente para los jugadores) y dist\OteroRealm2026-Servidor.zip.
rem La direccion del servidor (SERVIDOR_IP en cliente\config-cliente.env) es opcional: vacia, cada jugador agrega el servidor
rem a mano con la direccion que le pases aparte. Ese archivo no se sube a GitHub.
cd /d "%~dp0.."
if not exist "cliente\config-cliente.env" copy "cliente\config-cliente.env.example" "cliente\config-cliente.env" >nul
findstr /r /c:"^SERVIDOR_IP=tu-tunel" "cliente\config-cliente.env" >nul && (
  echo SERVIDOR_IP tiene la direccion de ejemplo: dejala vacia o pon la real en cliente\config-cliente.env
  start "" notepad "cliente\config-cliente.env"
  pause & exit /b 1
)
python herramientas\crear_paquetes.py --sin-mrpack
echo.
echo Listo: dist\OteroRealm2026-Amigos.zip  (compartelo solo con tus amigos)
echo dist\OteroRealm2026-Servidor.zip es solo para ti: lleva tu config.env con nombres de jugadores.
explorer dist
pause
