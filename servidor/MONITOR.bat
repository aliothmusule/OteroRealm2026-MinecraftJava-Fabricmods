@echo off
set NOPAUSE=1
call "%~dp0scripts\_bash.bat" panel.sh start
start "" http://127.0.0.1:8765
