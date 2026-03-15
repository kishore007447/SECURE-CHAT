# ============================================================
# start_server.bat  —  Windows convenience launcher
# ============================================================
@echo off
echo Starting Secure Chat Server...
cd /d "%~dp0"

if not exist "venv\Scripts\activate.bat" (
    echo Creating virtual environment...
    python -m venv venv
    call venv\Scripts\activate.bat
    pip install -r requirements.txt
) else (
    call venv\Scripts\activate.bat
)

if not exist "logs" mkdir logs

start "WebSocket Server" cmd /k "call venv\Scripts\activate.bat && python server\websocket_server.py"
timeout /t 2 >nul
start "Flask API" cmd /k "call venv\Scripts\activate.bat && python server\app.py"
echo Servers started. Press any key to exit...
pause
