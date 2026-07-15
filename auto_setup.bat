@echo off
title NasCortex v2.3 Auto Setup
color 0A

:: Switch to script directory
cd /d "%~dp0"

echo ==========================================
echo   NasCortex v2.3 - Auto Setup + Launch
echo   Path: %cd%
echo ==========================================
echo.

:: Check Python
echo [1/5] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo [WARN] Python not installed!
    echo Downloading Python 3.12...
    echo.
    curl -o python-installer.exe https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe
    echo Installing Python (please wait)...
    start /wait python-installer.exe /quiet InstallAllUsers=1 PrependPath=1 Include_test=0
    del python-installer.exe
    echo Python installed.
    echo PLEASE RESTART YOUR COMPUTER, then run this again.
    pause
    exit /b
)
python --version
echo.

:: Setup config
echo [2/5] Setting up config...
if exist .env.local copy /Y .env.local .env >nul
if not exist workspace_data mkdir workspace_data
echo       Done.
echo.

:: Install dependencies
echo [3/5] Installing Python packages...
if not exist requirements.txt (
    echo [ERROR] requirements.txt not found!
    echo Current path: %cd%
    echo.
    pause
    exit /b 1
)
pip install -r requirements.txt -q
echo       Done.
echo.

:: Check .env
echo [4/5] Checking API config...
if not exist .env (
    if exist .env.example (
        copy /Y .env.example .env >nul
        echo [WARN] .env created from template.
        echo        Please edit .env and fill in your API key!
        echo.
    ) else (
        echo [ERROR] No .env file found! Please create one.
        pause
        exit /b 1
    )
) else (
    echo       .env found. OK.
)
echo.

:: Start server
echo [5/5] Starting NasCortex...
echo.
echo ==========================================
echo   Open browser: http://127.0.0.1:8000
echo   Close this window to stop.
echo ==========================================
echo.

start "" http://127.0.0.1:8000
python main.py

if errorlevel 1 (
    echo.
    echo [ERROR] Startup failed.
    echo Please check the error above.
    pause
)
