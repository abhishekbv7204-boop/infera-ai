@echo off
title INFERA Unified Launcher
echo ========================================================
echo  Starting INFERA (CognivueAI) Full Stack
echo ========================================================

:: 0. Free stale ports 8000 and 3001 if occupied
powershell -NoProfile -Command "$ports=@(8000,3001); foreach($p in $ports){ $c=Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue; if($c){ Stop-Process -Id $c.OwningProcess -Force -ErrorAction SilentlyContinue } }"

:: 1. Start Backend
echo [1/2] Starting FastAPI Backend on port 8000...
start "INFERA - FastAPI Backend" cmd /k "cd /d %~dp0backend && .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

:: 2. Start Frontend
echo [2/2] Starting Frontend on port 3001...
start "INFERA - Next.js Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

:: 3. Launch Browser
timeout /t 3 /nobreak >nul
start http://localhost:3001

echo.
echo ========================================================
echo  All services started!
echo  - Frontend Web UI:     http://localhost:3001
echo  - Backend API Docs:    http://127.0.0.1:8000/docs
echo  - Training Studio:     http://localhost:3001/training
echo  - Default Login:       admin@infera.ai / admin123
echo ========================================================
