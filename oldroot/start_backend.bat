@echo off
cd /d C:\Code2025\POC1\backend
if exist .venv\Scripts\activate.bat (
    echo Activating virtual environment...
    call .venv\Scripts\activate.bat
) else (
    echo No virtual environment found, using system Python
)
echo Starting backend server...
python -m uvicorn app.main:app --reload --port 8003 --host 0.0.0.0
