@echo off
title Twitter Digest Agent

echo =====================================================
echo   Twitter Digest Agent — Startup
echo =====================================================
echo.

REM --- Check Python ---
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Please install Python 3.10+ from python.org
    pause & exit /b 1
)

REM --- Check Node ---
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js not found. Please install Node.js from nodejs.org
    pause & exit /b 1
)

echo [1/2] Starting FastAPI backend on http://localhost:8000 ...
cd /d "%~dp0"
start "Backend - FastAPI" cmd /k "poetry run uvicorn backend.main:app --reload --port 8000"

echo Waiting for backend to start...
timeout /t 3 /nobreak >nul

echo [2/2] Starting React frontend on http://localhost:3000 ...
cd /d "%~dp0frontend"
start "Frontend - React" cmd /k "npm run dev"

timeout /t 3 /nobreak >nul

echo.
echo =====================================================
echo   Both servers are running!
echo   Open your browser at: http://localhost:3000
echo =====================================================
echo.
start "" "http://localhost:3000"
pause
