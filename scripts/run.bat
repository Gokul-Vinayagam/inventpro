@echo off
title InventPro - Offline Inventory & Billing POS
cd /d "%~dp0.."

echo.
echo ============================================
echo   InventPro - Inventory Management System
echo   Powered by Gokul
echo ============================================
echo.
echo Starting local server...
echo Browser will open at http://127.0.0.1:5000
echo.
echo Press Ctrl+C to stop the server.
echo.

if exist "venv\Scripts\python.exe" (
    "venv\Scripts\python.exe" app.py
) else (
    python app.py
)

pause
