@echo off
title Horizon - Painel
cd /d "%~dp0"

if not exist ".venv\Scripts\pythonw.exe" (
    echo Ambiente nao encontrado em: %CD%
    pause
    exit /b 1
)

start "" ".venv\Scripts\pythonw.exe" "tools\dashboard.py"
exit /b 0
