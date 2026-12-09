@echo off
rem Modo servidor de Otero Realm: la PC se apaga sola tras el cierre y el BIOS la vuelve a encender.
rem   MODO-SERVIDOR.bat instalar      una sola vez (pide permisos de administrador)
rem   MODO-SERVIDOR.bat activar       candado ON: modo servidor
rem   MODO-SERVIDOR.bat desactivar    candado OFF: uso personal (no se apaga ni se enciende sola)
rem   MODO-SERVIDOR.bat               muestra el estado
rem   MODO-SERVIDOR.bat desinstalar   quita todo
title Otero Realm - Modo servidor
set "A=-Estado"
if /i "%~1"=="instalar" set "A=-Instalar"
if /i "%~1"=="activar" set "A=-Activar"
if /i "%~1"=="desactivar" set "A=-Desactivar"
if /i "%~1"=="desinstalar" set "A=-Desinstalar"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\modo-servidor.ps1" %A%
