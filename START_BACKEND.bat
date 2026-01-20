@echo off
echo ================================================
echo ArchSync Backend Server
echo ================================================
echo.
echo Killing any existing processes on port 8003...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8003 ^| findstr LISTENING') do (
    taskkill /PID %%a /F 2>nul
)
echo.
echo Waiting 2 seconds...
ping 127.0.0.1 -n 3 > nul
echo.
echo Starting server...
echo MongoDB: mongodb://admin:password1234@localhost:27017
echo API Docs: http://localhost:8003/docs
echo API Health: http://localhost:8003/api/health
echo.
echo Press Ctrl+C to stop the server
echo ================================================
echo.

cd /d "%~dp0"
"%~dp0..\.venv\Scripts\python.exe" -m uvicorn app.main:app --reload --port 8003 --host 0.0.0.0 2>error.log
if %errorlevel% neq 0 (
    echo.
    echo ERROR: Failed to start server. Trying system Python...
    python -m uvicorn app.main:app --reload --port 8003 --host 0.0.0.0
)
