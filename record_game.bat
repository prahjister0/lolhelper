@echo off
title LoL Game Recorder
cd /d "%~dp0"
echo.
echo  LoL Game Data Recorder
echo  ----------------------
echo  Run this BEFORE starting your game.
echo  It will auto-detect when the game begins.
echo.

python record_game.py
echo.
pause
