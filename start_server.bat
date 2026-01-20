@echo off
echo ================================================
echo Starting ArchSync Backend Server
echo ================================================
echo.
echo Checking MongoDB connection...
echo MongoDB should be running on port 27017
echo.
echo Starting FastAPI server on http://localhost:8003
echo API Documentation: http://localhost:8003/docs
echo.
echo Press Ctrl+C to stop the server
echo ================================================
echo.

cd /d "%~dp0"
python -m uvicorn app.main:app --reload --port 8003 --host 0.0.0.0
