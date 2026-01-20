#!/usr/bin/env pwsh
# Force kill process on port 8003

Write-Host "Checking port 8003..." -ForegroundColor Yellow

$connections = netstat -ano | Select-String ":8003 " | Select-String "LISTENING"

if ($connections) {
    $line = $connections[0].ToString().Trim()
    $parts = $line -split '\s+' | Where-Object { $_ -ne '' }
    $processId = $parts[-1]

    Write-Host "Found process PID: $processId" -ForegroundColor White
    Write-Host "Attempting to kill..." -ForegroundColor Yellow

    # Try taskkill
    cmd /c "taskkill /PID $processId /F" 2>&1 | Out-Host

    Start-Sleep -Seconds 2

    # Check if still there
    $stillThere = netstat -ano | Select-String ":8003 " | Select-String "LISTENING"
    if ($stillThere) {
        Write-Host ""
        Write-Host "Port 8003 is still in use!" -ForegroundColor Red
        Write-Host "Try running PowerShell as Administrator and run this script again" -ForegroundColor Yellow
    }
    else {
        Write-Host ""
        Write-Host "Port 8003 is now free!" -ForegroundColor Green
    }
}
else {
    Write-Host "No process found on port 8003" -ForegroundColor Green
}
