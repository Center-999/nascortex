@echo off
title NasCortex v2.3
color 0A

:: Switch to script directory
cd /d "%~dp0"

echo ==========================================
echo   NasCortex v2.3 Launcher
echo   Path: %cd%
echo ==========================================
echo.

:: Check Python
echo [1/4] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found!
    echo Please install Python 3.11+: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)
python --version
echo.

:: Setup config
echo [2/4] Setting up config...
if exist .env.local copy /Y .env.local .env >nul
if not exist workspace_data mkdir workspace_data
echo       Done.
echo.

:: Install dependencies
echo [3/4] Installing dependencies...
if not exist requirements.txt (
    echo [ERROR] requirements.txt not found!
    echo Current directory: %cd%
    dir /b
    echo.
    pause
    exit /b 1
)
pip install -r requirements.txt -q
echo       Done.
echo.

:: Start server
echo [4/4] Starting NasCortex...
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
    pause
)
