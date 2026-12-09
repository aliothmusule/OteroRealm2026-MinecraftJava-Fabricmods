@echo off
set NOPAUSE=1
call "%~dp0scripts\_bash.bat" panel.sh start
rem Ventana ligera: Edge en modo aplicacion, con perfil propio y sin extensiones (gasta mucho menos que una pestana normal).
rem Cerrar esta ventana NO detiene el registro de datos: lo hace el panel en segundo plano.
set "EDGE=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" set "EDGE=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if exist "%EDGE%" (
  start "" "%EDGE%" --app=http://127.0.0.1:8765 --user-data-dir="%~dp0monitor\navegador" --no-first-run --disable-extensions --disable-sync --disable-background-networking --disable-component-update --window-size=1400,900
) else (
  start "" http://127.0.0.1:8765
)
