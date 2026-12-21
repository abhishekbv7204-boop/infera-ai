# Infera (CognivueAI) Unified Launcher
$ErrorActionPreference = "SilentlyContinue"

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "       Starting INFERA (CognivueAI) Full Stack            " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

$Root = Split-Path -Parent $MyInvocation.MyCommand.Definition
if (-not $Root) { $Root = Get-Location }

# 1. Kill stale processes on ports 8000 and 3001 to prevent conflicts
Write-Host "`n[1/3] Checking and clearing ports 8000 and 3001..." -ForegroundColor Yellow
$ports = @(8000, 3001)
foreach ($port in $ports) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if ($conns) {
        foreach ($c in $conns) {
            Stop-Process -Id $c.OwningProcess -Force -ErrorAction SilentlyContinue
            Write-Host "  Freed port $port (PID: $($c.OwningProcess))" -ForegroundColor Gray
        }
    }
}

# 2. Start FastAPI Backend
Write-Host "[2/3] Launching FastAPI Backend on http://127.0.0.1:8000..." -ForegroundColor Yellow
$backendCmd = "cd '$Root\backend'; & '.\.venv\Scripts\python.exe' -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Write-Host 'INFERA FastAPI Backend Server' -ForegroundColor Green; $backendCmd"

# 3. Start Next.js Frontend
Write-Host "[3/3] Launching Next.js Frontend on http://localhost:3001..." -ForegroundColor Yellow
$frontendCmd = "cd '$Root\frontend'; npm run dev"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Write-Host 'INFERA Next.js Frontend' -ForegroundColor Cyan; $frontendCmd"

Start-Sleep -Seconds 3

# 4. Open Google Chrome
Write-Host "`nOpening Google Chrome to http://localhost:3001..." -ForegroundColor Green
Start-Process "http://localhost:3001"

Write-Host "`n==========================================================" -ForegroundColor Green
Write-Host "   INFERA Stack is now running!" -ForegroundColor Green
Write-Host "   - Frontend UI:        http://localhost:3001" -ForegroundColor White
Write-Host "   - Backend API Docs:   http://127.0.0.1:8000/docs" -ForegroundColor White
Write-Host "   - Training Studio:    http://localhost:3001/training" -ForegroundColor White
Write-Host "   - Default Login:      admin@infera.ai / admin123" -ForegroundColor Yellow
Write-Host "==========================================================" -ForegroundColor Green
a