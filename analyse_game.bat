@echo off
title LoL Game Analyser
cd /d "%~dp0"

if "%~1"=="" (
    echo.
    echo  Usage: analyse_game.bat ^<session_id^>
    echo  Example: analyse_game.bat 5
    echo.
    set /p SESSION_ID="Enter session ID: "
) else (
    set SESSION_ID=%~1
)

echo.
python analyse_game.py --session %SESSION_ID%
pause
