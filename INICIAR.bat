@echo off
title Rastreabilidade ATE

echo ============================================================
echo   Rastreabilidade ATE - Iniciando sistema...
echo ============================================================
echo.

echo [1/2] Iniciando vigia de pasta...
start "Vigia de Logs" cmd /k "cd /d %~dp0 && python watcher.py"

timeout /t 2 /nobreak > nul

echo [2/2] Iniciando site na rede local...
echo.
echo  Acesso local:   http://localhost:8501
echo  Acesso na rede: http://SEU-IP:8501
echo  (Para saber seu IP: abra outro cmd e digite ipconfig)
echo.

streamlit run app.py --server.address=0.0.0.0 --server.port=8501
