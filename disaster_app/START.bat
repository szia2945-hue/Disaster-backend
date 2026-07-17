@echo off
title Disaster AI - Starting...
color 0A

echo.
echo  ================================
echo   DISASTER AI - FYP PROJECT
echo   Starting all services...
echo  ================================
echo.

:: Terminal 1 - Flask Server
start "Flask Server" cmd /k "cd /d E:\Ai Disaster Response System && .venv-1\Scripts\activate && python app.py"

:: Wait 5 seconds for Flask to start
timeout /t 5 /nobreak > nul

:: Terminal 2 - ngrok Tunnel
start "ngrok Tunnel" cmd /k "ngrok http --domain=dispersed-stranger-unease.ngrok-free.dev 5000"

echo.
echo  ================================
echo   APP IS LIVE!
echo.  
echo   Local:  http://127.0.0.1:5000
echo   Public: https://dispersed-stranger-unease.ngrok-free.dev
echo   QR:     https://dispersed-stranger-unease.ngrok-free.dev/qr
echo  ================================
echo.
pause