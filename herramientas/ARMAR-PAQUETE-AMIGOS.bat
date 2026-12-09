@echo off
rem Arma dist\OteroRealm2026-Amigos.zip (cliente para los jugadores) y dist\OteroRealm2026-Servidor.zip.
rem Antes: poner la direccion del servidor en cliente\config-cliente.env (SERVIDOR_IP=...). No se sube a GitHub.
cd /d "%~dp0.."
if not exist "cliente\config-cliente.env" copy "cliente\config-cliente.env.example" "cliente\config-cliente.env" >nul
findstr /r /c:"^SERVIDOR_IP=tu-tunel" /c:"^SERVIDOR_IP=$" "cliente\config-cliente.env" >nul && (
  echo Falta la direccion del servidor: abre cliente\config-cliente.env y pon SERVIDOR_IP=tu.ip.publica:25565
  start "" notepad "cliente\config-cliente.env"
  pause & exit /b 1
)
python herramientas\crear_paquetes.py --sin-mrpack
echo.
echo Listo: dist\OteroRealm2026-Amigos.zip  (compartelo solo con tus amigos: lleva la direccion del servidor)
explorer dist
pause
