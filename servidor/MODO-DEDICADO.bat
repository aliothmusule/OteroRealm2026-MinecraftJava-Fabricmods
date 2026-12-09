@echo off
rem Modo dedicado: deja Windows enfocado en el servidor (pide permisos de administrador).
rem   MODO-DEDICADO.bat            aplica los ajustes
rem   MODO-DEDICADO.bat revertir   los deshace
if /i "%~1"=="revertir" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\modo-dedicado.ps1" -Revertir
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\modo-dedicado.ps1"
)
