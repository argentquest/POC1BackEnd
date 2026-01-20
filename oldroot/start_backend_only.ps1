#!/usr/bin/env pwsh
# Start backend only (ignoring netstat stale entries)

Write-Host "Starting Backend Server..." -ForegroundColor Cyan

$backendPath = Join-Path $PSScriptRoot "backend"
$pythonExe = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

# Check if virtual environment exists
if (-not (Test-Path $pythonExe)) {
    Write-Host "Virtual environment not found at .venv" -ForegroundColor Red
    exit 1
}

Write-Host "Python: $pythonExe" -ForegroundColor Gray
Write-Host "Backend path: $backendPath" -ForegroundColor Gray
Write-Host ""

# Start backend
cd $backendPath
& $pythonExe -m uvicorn app.main:app --host 0.0.0.0 --port 8003 --reload --log-level debug
