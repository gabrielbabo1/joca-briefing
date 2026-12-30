@echo off
title Horizon - Abrir site do briefing
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Ambiente nao encontrado em: %CD%
    pause
    exit /b 1
)

".venv\Scripts\python.exe" tools\build_site.py --open
if errorlevel 1 (
    echo Nao foi possivel gerar o site.
    pause
    exit /b 1
)
timeout /t 3 >nul
exit /b 0
