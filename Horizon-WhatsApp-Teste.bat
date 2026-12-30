@echo off
title Horizon - Teste WhatsApp
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Ambiente nao encontrado em: %CD%
    pause
    exit /b 1
)

echo Enviando mensagem de teste pelo CallMeBot...
echo (preencha WHATSAPP_PHONE e CALLMEBOT_APIKEY no arquivo .env antes)
echo.
".venv\Scripts\python.exe" tools\whatsapp_relay.py --test "Teste do Horizon no WhatsApp: funcionando!"
echo.
pause
