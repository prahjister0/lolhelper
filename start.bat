@echo off
title LoL Advisor
cd /d "%~dp0"

echo.
echo  =============================================
echo   LoL Advisor
echo  =============================================
echo.

:: Resolve Python interpreter.
:: Run setup-python.bat once to pick your interpreter; the choice is saved to .python_path.
:: Without that file, falls back to whichever 'python' is first on PATH.
set "PYTHON_EXE=python"
if exist "%~dp0.python_path" set /p PYTHON_EXE=<"%~dp0.python_path"

:: Start backend in its own window (also serves the frontend)
echo  Starting backend on port 8000...
start "LoL Advisor - Backend" cmd /k "cd /d "%~dp0" && "%PYTHON_EXE%" -m uvicorn backend.main:app --port 8000 --log-level info"

:: Give backend a moment to bind
timeout /t 3 /nobreak >nul

:: Open the app in the default browser
start "" "http://localhost:8000"

echo.
echo  App running at http://localhost:8000
echo  Run stop.bat (or close the Backend window) to shut down.
echo.
timeout /t 10
