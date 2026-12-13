@echo off
chcp 65001 > nul
title Telegram Chat Parser

if not exist "*.session" (
    echo [!] Файл сессии не найден. Запускаю авторизацию по QR-коду...
    python qr_pars.py
)

echo [+] Запускаю парсер...
python parser1.py
pause
