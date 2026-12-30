@echo off
setlocal
title Horizon - Briefing diario
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Ambiente nao encontrado. Rode dentro da pasta do Horizon:
    echo     python -m uv sync
    pause
    exit /b 1
)

:menu
cls
echo ==========================================
echo    Horizon - Briefing diario
echo ==========================================
echo.
echo   [1] Abrir painel  ^(recomendado^)
echo   [2] Gerar briefing agora  ^(janela com progresso^)
echo   [3] Testar WhatsApp
echo   [4] Sair
echo.
set "OP="
set /p "OP=Escolha uma opcao [1]: "
if "%OP%"=="" set "OP=1"

if "%OP%"=="1" goto painel
if "%OP%"=="2" goto gerar
if "%OP%"=="3" goto whatsapp
if "%OP%"=="4" exit /b 0
goto menu

:painel
start "" ".venv\Scripts\pythonw.exe" "tools\dashboard.py"
exit /b 0

:gerar
if not exist "data\config.json" (
    echo Configuracao ainda nao criada: data\config.json
    pause
    goto menu
)
echo.
echo Gerando briefing com Horizon... isso pode levar alguns minutos.
echo.
".venv\Scripts\python.exe" tools\daily_runner.py
if errorlevel 1 (
    echo.
    echo Horizon terminou com erro.
    pause
    goto menu
)
echo.
echo Abrindo o site do briefing...
start "" "site\index.html"
echo Concluido. Resumos em: data\summaries
echo.
pause
goto menu

:whatsapp
echo.
echo Enviando mensagem de teste pelo CallMeBot...
echo ^(preencha WHATSAPP_PHONE e CALLMEBOT_APIKEY no arquivo .env antes^)
echo.
".venv\Scripts\python.exe" tools\whatsapp_relay.py --test "Teste do Horizon no WhatsApp: funcionando!"
echo.
pause
goto menu
