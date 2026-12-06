@echo off
rem Ejecuta un .sh con Git Bash. Uso: _bash.bat script.sh [args]
chcp 65001 >nul
set "B="
for %%P in ("%ProgramFiles%\Git\bin\bash.exe" "%ProgramFiles(x86)%\Git\bin\bash.exe" "%LocalAppData%\Programs\Git\bin\bash.exe") do if exist %%P set "B=%%~P"
if not defined B for /f "delims=" %%P in ('where bash 2^>nul') do if not defined B set "B=%%P"
if not defined B (
  echo No encontre bash. Instala Git for Windows: https://git-scm.com/download/win
  pause & exit /b 1
)
cd /d "%~dp0.."
"%B%" "./%~1" %2 %3 %4 %5
echo.
if not defined NOPAUSE pause
