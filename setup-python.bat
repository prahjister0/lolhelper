@echo off
setlocal enabledelayedexpansion
title LoL Advisor — Select Python
cd /d "%~dp0"

echo.
echo  =============================================
echo   LoL Advisor — Select Python Interpreter
echo  =============================================
echo.
echo  Scanning for installed Pythons...
echo.

set "N=0"

:: ── Standard python.org installs (newest first = most common default) ─────────
for %%V in (313 312 311 310 39 38) do (
    set "_p=%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
    if exist "!_p!" (
        set /a N+=1
        set "PY_!N!=!_p!"
        set "LB_!N!=Standard install — Python%%V    !_p!"
    )
)

:: ── Miniforge3 (Conda-forge, common for data/ML) ─────────────────────────────
set "_p=%USERPROFILE%\miniforge3\python.exe"
if exist "!_p!" (
    set /a N+=1
    set "PY_!N!=!_p!"
    set "LB_!N!=Miniforge3           (Conda-forge)    !_p!"
)

:: ── Mambaforge ───────────────────────────────────────────────────────────────
set "_p=%USERPROFILE%\mambaforge\python.exe"
if exist "!_p!" (
    set /a N+=1
    set "PY_!N!=!_p!"
    set "LB_!N!=Mambaforge           (Conda-forge)    !_p!"
)

:: ── Miniconda ────────────────────────────────────────────────────────────────
set "_p=%USERPROFILE%\miniconda3\python.exe"
if exist "!_p!" (
    set /a N+=1
    set "PY_!N!=!_p!"
    set "LB_!N!=Miniconda3                            !_p!"
)

:: ── Anaconda ─────────────────────────────────────────────────────────────────
set "_p=%USERPROFILE%\anaconda3\python.exe"
if exist "!_p!" (
    set /a N+=1
    set "PY_!N!=!_p!"
    set "LB_!N!=Anaconda3                             !_p!"
)

:: ── Scoop ─────────────────────────────────────────────────────────────────────
set "_p=%USERPROFILE%\scoop\apps\python\current\python.exe"
if exist "!_p!" (
    set /a N+=1
    set "PY_!N!=!_p!"
    set "LB_!N!=Scoop Python                          !_p!"
)

:: ── Chocolatey ───────────────────────────────────────────────────────────────
set "_p=C:\Python312\python.exe"
if exist "!_p!" (
    set /a N+=1
    set "PY_!N!=!_p!"
    set "LB_!N!=Chocolatey Python312                  !_p!"
)
set "_p=C:\Python311\python.exe"
if exist "!_p!" (
    set /a N+=1
    set "PY_!N!=!_p!"
    set "LB_!N!=Chocolatey Python311                  !_p!"
)

:: ── PATH fallback — always last ───────────────────────────────────────────────
set /a N+=1
set "PY_!N!=python"
set "LB_!N!=System PATH             (first 'python' found on PATH)"

:: ── Build menu ────────────────────────────────────────────────────────────────
set "CHOICES="
for /l %%i in (1,1,%N%) do (
    echo    [%%i]  !LB_%%i!
    set "CHOICES=!CHOICES!%%i"
)

echo.
choice /C !CHOICES! /N /M "  Your choice: "

set "SEL=%ERRORLEVEL%"

set "CHOSEN_PY="
set "CHOSEN_LB="
for /l %%i in (1,1,%N%) do (
    if %%i==%SEL% (
        set "CHOSEN_PY=!PY_%%i!"
        set "CHOSEN_LB=!LB_%%i!"
    )
)

echo.
echo  Selected: !CHOSEN_LB!
echo.

>"%~dp0.python_path" echo !CHOSEN_PY!

echo  Saved to .python_path — start.bat will use this interpreter from now on.
echo  Run this script again any time to switch.
echo.
pause
