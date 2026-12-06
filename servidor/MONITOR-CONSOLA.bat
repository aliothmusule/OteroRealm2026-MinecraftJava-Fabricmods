@echo off
title Otero Realm - monitor
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\monitor-consola.ps1" %*
