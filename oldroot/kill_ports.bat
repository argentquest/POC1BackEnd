@echo off
echo ================================================
echo Killing Processes on Ports 8003 and 5173
echo ================================================
echo.

echo Checking port 8003...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8003 ^| findstr LISTENING') do (
    echo   Killing PID %%a
    taskkill /PID %%a /F 2>nul
)

echo.
echo Checking port 5173...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5173 ^| findstr LISTENING') do (
    echo   Killing PID %%a
    taskkill /PID %%a /F 2>nul
)

echo.
echo ================================================
echo Process cleanup complete!
echo ================================================
echo.
echo Ports are now free. You can start your servers.
pause
