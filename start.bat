@echo off
title LoL Advisor
cd /d "%~dp0"

echo.
echo  =============================================
echo   LoL Advisor
echo  =============================================
echo.

:: Start backend in its own window (also serves the frontend)
echo  Starting backend on port 8000...
start "LoL Advisor - Backend" cmd /k "cd /d "%~dp0" && python -m uvicorn backend.main:app --port 8000 --log-level info"

:: Give backend a moment to bind
timeout /t 3 /nobreak >nul

:: Open the app in the default browser
start "" "http://localhost:8000"

echo.
echo  App running at http://localhost:8000
echo  Run stop.bat (or close the Backend window) to shut down.
echo.
timeout /t 10
