#!/usr/bin/env pwsh
# Start All Services - Kills processes, verifies ports, starts backend and frontend

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "ArchSync Manager - Start All Services" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

$ErrorActionPreference = "SilentlyContinue"

# ============================================================
# Step 1: Kill all processes on ports 8003 and 5173
# ============================================================
Write-Host "Step 1: Killing processes on ports 8003 and 5173..." -ForegroundColor Yellow
Write-Host ""

$ports = @(8003, 5173)
$killedAny = $false

foreach ($port in $ports) {
    Write-Host "  Checking port $port..." -ForegroundColor White

    # Get all processes listening on the port
    $connections = netstat -ano | Select-String ":$port\s" | Select-String "LISTENING"

    if ($connections) {
        # Extract PIDs from netstat output
        $pids = $connections | ForEach-Object {
            $line = $_.ToString().Trim()
            $parts = $line -split '\s+' | Where-Object { $_ -ne '' }
            $parts[-1]
        } | Select-Object -Unique

        foreach ($processId in $pids) {
            try {
                $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
                if ($process) {
                    Write-Host "    Killing $($process.ProcessName) (PID: $processId)" -ForegroundColor White
                    Stop-Process -Id $processId -Force -ErrorAction Stop
                    Write-Host "    ✓ Killed PID $processId" -ForegroundColor Green
                    $killedAny = $true
                }
            }
            catch {
                Write-Host "    ✗ Failed to kill PID $processId" -ForegroundColor Red
            }
        }
    }
    else {
        Write-Host "    No processes found on port $port" -ForegroundColor Gray
    }
}

Write-Host ""

# ============================================================
# Step 2: Wait and verify ports are free
# ============================================================
Write-Host "Step 2: Waiting for ports to be released..." -ForegroundColor Yellow
Start-Sleep -Seconds 3
Write-Host ""

$allPortsFree = $true

foreach ($port in $ports) {
    $connections = netstat -ano | Select-String ":$port\s" | Select-String "LISTENING"

    if ($connections) {
        Write-Host "  ✗ Port $port is still in use!" -ForegroundColor Red
        $allPortsFree = $false
    }
    else {
        Write-Host "  ✓ Port $port is free" -ForegroundColor Green
    }
}

Write-Host ""

if (-not $allPortsFree) {
    Write-Host "ERROR: Some ports are still in use. Please run kill_ports.ps1 first." -ForegroundColor Red
    Write-Host "Press any key to exit..."
    $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
    exit 1
}

# ============================================================
# Step 3: Verify MongoDB is running
# ============================================================
Write-Host "Step 3: Checking MongoDB..." -ForegroundColor Yellow

$mongoRunning = docker ps --filter "name=mongodb" --filter "status=running" -q

if (-not $mongoRunning) {
    Write-Host "  ✗ MongoDB container is not running!" -ForegroundColor Red
    Write-Host "  Starting MongoDB container..." -ForegroundColor Yellow

    docker start mongodb 2>$null

    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ✓ MongoDB started successfully" -ForegroundColor Green
        Start-Sleep -Seconds 3
    }
    else {
        Write-Host "  ✗ Failed to start MongoDB. Please check Docker." -ForegroundColor Red
        Write-Host "Press any key to exit..."
        $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
        exit 1
    }
}
else {
    Write-Host "  ✓ MongoDB is running" -ForegroundColor Green
}

Write-Host ""

# ============================================================
# Step 4: Start Backend in new terminal
# ============================================================
Write-Host "Step 4: Starting Backend server..." -ForegroundColor Yellow

$backendPath = Join-Path $PSScriptRoot "backend"
$pythonExe = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

# Check if virtual environment exists
if (-not (Test-Path $pythonExe)) {
    Write-Host "  ✗ Virtual environment not found at .venv" -ForegroundColor Red
    Write-Host "  Please create virtual environment first:" -ForegroundColor Yellow
    Write-Host "    python -m venv .venv" -ForegroundColor White
    Write-Host "    .venv\Scripts\pip install -r backend\requirements.txt" -ForegroundColor White
    Write-Host "Press any key to exit..."
    $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
    exit 1
}

# Start backend in new PowerShell window with debug mode
$backendCmd = "cd '$backendPath'; Write-Host 'Starting Backend Server (DEBUG MODE)...' -ForegroundColor Cyan; Write-Host 'Reload: ENABLED | Log Level: DEBUG' -ForegroundColor Yellow; & '$pythonExe' -m uvicorn app.main:app --host 0.0.0.0 --port 8003 --reload --log-level debug; Write-Host 'Backend stopped. Press any key to exit...' -ForegroundColor Yellow; `$null = `$Host.UI.RawUI.ReadKey('NoEcho,IncludeKeyDown')"

Start-Process powershell -ArgumentList "-NoExit", "-Command", $backendCmd

Write-Host "  ✓ Backend server starting in new window" -ForegroundColor Green
Write-Host "    URL: http://localhost:8003" -ForegroundColor Cyan
Write-Host "    Docs: http://localhost:8003/docs" -ForegroundColor Cyan

Start-Sleep -Seconds 3

# ============================================================
# Step 5: Start Frontend in new terminal
# ============================================================
Write-Host ""
Write-Host "Step 5: Starting Frontend server..." -ForegroundColor Yellow

$frontendPath = Join-Path $PSScriptRoot "frontend"

# Check if node_modules exists
if (-not (Test-Path (Join-Path $frontendPath "node_modules"))) {
    Write-Host "  ⚠ node_modules not found. Running npm install first..." -ForegroundColor Yellow

    Push-Location $frontendPath
    npm install
    Pop-Location
}

# Start frontend in new PowerShell window
$frontendCmd = "cd '$frontendPath'; Write-Host 'Starting Frontend Server...' -ForegroundColor Cyan; npm run dev; Write-Host 'Frontend stopped. Press any key to exit...' -ForegroundColor Yellow; `$null = `$Host.UI.RawUI.ReadKey('NoEcho,IncludeKeyDown')"

Start-Process powershell -ArgumentList "-NoExit", "-Command", $frontendCmd

Write-Host "  ✓ Frontend server starting in new window" -ForegroundColor Green
Write-Host "    URL: http://localhost:5173" -ForegroundColor Cyan

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "All Services Started Successfully!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Services:" -ForegroundColor White
Write-Host "  • MongoDB:  docker ps | findstr mongodb" -ForegroundColor Gray
Write-Host "  • Backend:  http://localhost:8003" -ForegroundColor Gray
Write-Host "  • API Docs: http://localhost:8003/docs" -ForegroundColor Gray
Write-Host "  • Frontend: http://localhost:5173" -ForegroundColor Gray
Write-Host ""
Write-Host "To stop services:" -ForegroundColor White
Write-Host "  • Close the PowerShell windows or press Ctrl+C in each" -ForegroundColor Gray
Write-Host "  • Run: .\kill_ports.ps1" -ForegroundColor Gray
Write-Host ""
Write-Host "Press any key to exit this launcher..." -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
