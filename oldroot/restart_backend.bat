@echo off
echo ================================================
echo Restarting ArchSync Backend Server
echo ================================================
echo.
echo Step 1: Killing any existing backend processes...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8003 ^| findstr LISTENING') do (
    echo Killing process %%a
    taskkill /PID %%a /F 2>nul
)
echo.
echo Step 2: Waiting for port to be released...
timeout /t 3 /nobreak >nul
echo.
echo Step 3: Starting backend server...
echo MongoDB: mongodb://admin:password1234@localhost:27017
echo API URL: http://localhost:8003
echo Docs: http://localhost:8003/docs
echo.
cd /d "%~dp0backend"
python -m uvicorn app.main:app --reload --port 8003 --host 0.0.0.0
