@echo off
title LoL Advisor - Stop
echo.
echo  Stopping LoL Advisor...
echo.

taskkill /F /FI "WINDOWTITLE eq LoL Advisor - Backend" /T >nul 2>&1

:: Also kill any stray uvicorn process on port 8000
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000 " ^| findstr "LISTENING"') do taskkill /F /PID %%a >nul 2>&1

echo  Done.
echo.
pause
