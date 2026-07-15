@echo off
cd /d "%~dp0"
echo Testing NasCortex API Connection...
echo.
echo ==========================================
echo   Test 1: Basic connection (with SSL)
echo ==========================================
python -c "import httpx; r = httpx.get('YOUR_API_URL/v1/models', headers={'Authorization': 'Bearer YOUR_API_KEY'}, timeout=15); print('Status:', r.status_code)" 2>&1
echo.
echo ==========================================
echo   Test 2: Skip SSL verify
echo ==========================================
python -c "import httpx; r = httpx.get('YOUR_API_URL/v1/models', headers={'Authorization': 'Bearer YOUR_API_KEY'}, timeout=15, verify=False); print('Status:', r.status_code)" 2>&1
echo.
echo ==========================================
echo   Test done. Press any key to close.
echo ==========================================
pause
