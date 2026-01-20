#!/usr/bin/env pwsh
# Kill all processes using ports 8003 (backend) and 5173 (frontend)

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Killing Processes on Ports 8003 and 5173" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

$ports = @(8003, 5173)
$killedAny = $false

foreach ($port in $ports) {
    Write-Host "Checking port $port..." -ForegroundColor Yellow

    # Get all processes listening on the port
    $connections = netstat -ano | Select-String ":$port\s" | Select-String "LISTENING"

    if ($connections) {
        # Extract PIDs from netstat output
        $pids = $connections | ForEach-Object {
            $line = $_.ToString().Trim()
            # Split by whitespace and get the last column (PID)
            $parts = $line -split '\s+' | Where-Object { $_ -ne '' }
            $parts[-1]
        } | Select-Object -Unique

        foreach ($processId in $pids) {
            try {
                $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
                if ($process) {
                    Write-Host "  Found process: $($process.ProcessName) (PID: $processId)" -ForegroundColor White
                    Stop-Process -Id $processId -Force -ErrorAction Stop
                    Write-Host "  ✓ Killed PID $processId" -ForegroundColor Green
                    $killedAny = $true
                }
            }
            catch {
                Write-Host "  ✗ Failed to kill PID $processId" -ForegroundColor Red
            }
        }
    }
    else {
        Write-Host "  No processes found on port $port" -ForegroundColor Gray
    }
    Write-Host ""
}

if ($killedAny) {
    Write-Host "================================================" -ForegroundColor Cyan
    Write-Host "Process cleanup complete!" -ForegroundColor Green
    Write-Host "================================================" -ForegroundColor Cyan
}
else {
    Write-Host "================================================" -ForegroundColor Cyan
    Write-Host "No processes to kill" -ForegroundColor Yellow
    Write-Host "================================================" -ForegroundColor Cyan
}

Write-Host ""
Write-Host "Ports are now free. You can start your servers." -ForegroundColor Cyan
