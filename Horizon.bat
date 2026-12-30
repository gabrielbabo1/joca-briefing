@echo off
title Horizon - Briefing diario
cd /d "%~dp0"

if not exist ".venv\Scripts\horizon.exe" (
    echo Ambiente nao encontrado. Rode dentro da pasta do Horizon:
    echo     python -m uv sync
    pause
    exit /b 1
)

if not exist "data\config.json" (
    echo Configuracao ainda nao criada: data\config.json
    echo Rode o assistente na pasta do Horizon:
    echo     python -m uv run horizon-wizard
    pause
    exit /b 1
)

echo Gerando briefing com Horizon...
echo.
".venv\Scripts\python.exe" tools\daily_runner.py %*
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" (
    echo Horizon terminou com erro ^(codigo %RC%^).
    pause
    exit /b %RC%
)

echo Abrindo o site do briefing...
start "" "site\index.html"
echo Concluido. Resumos em: data\summaries
pause
exit /b 0
