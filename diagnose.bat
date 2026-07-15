@echo off
title NasCortex Diagnose Tool
color 0E

:: Switch to script directory
cd /d "%~dp0"

echo ==========================================
echo   NasCortex Diagnose Tool
echo   Log will be saved to error.log
echo ==========================================
echo.

set LOGFILE=error.log
echo [DIAG START] %date% %time% > %LOGFILE%
echo ========================================== >> %LOGFILE%

:: Step 1: Check Python
echo [1/5] Checking Python...
echo [1/5] Checking Python... >> %LOGFILE%
python --version >> %LOGFILE% 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found! >> %LOGFILE%
    echo [ERROR] Python not installed! Please run auto_setup.bat first.
    pause
    exit /b 1
)
echo [1/5] Python OK >> %LOGFILE%
echo       Python OK
echo.

:: Step 2: Copy config
echo [2/5] Setting up config...
if exist .env.local copy /Y .env.local .env >nul 2>&1
echo       Done.
echo.

:: Step 3: Create workspace
echo [3/5] Creating workspace...
if not exist workspace_data mkdir workspace_data
echo       Done.
echo.

:: Step 4: Install dependencies
echo [4/5] Installing dependencies (may take a few minutes)...
echo [4/5] Installing dependencies... >> %LOGFILE%
echo pip install -r requirements.txt >> %LOGFILE%
pip install -r requirements.txt >> %LOGFILE% 2>&1
if errorlevel 1 (
    echo.
    echo [ERROR] Dependency install failed!
    echo [ERROR] Details saved to error.log
    echo.
    echo Please send error.log to support.
    echo.
    notepad error.log
    pause
    exit /b 1
)
echo [4/5] Dependencies OK >> %LOGFILE%
echo       Dependencies OK
echo.

:: Step 5: Start
echo [5/5] Starting NasCortex...
echo [5/5] Starting... >> %LOGFILE%
echo.
echo ==========================================
echo   NasCortex is running!
echo   Open browser: http://127.0.0.1:8000
echo   Close this window to stop.
echo ==========================================
echo.

start "" http://127.0.0.1:8000
python main.py >> %LOGFILE% 2>&1

if errorlevel 1 (
    echo.
    echo [ERROR] Startup failed!
    echo [ERROR] Details saved to error.log
    echo.
    notepad error.log
    pause
)
