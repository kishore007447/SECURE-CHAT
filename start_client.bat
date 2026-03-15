# ============================================================
# start_client.bat  —  Windows client launcher
# ============================================================
@echo off
echo Starting Secure Chat Client...
cd /d "%~dp0"

if not exist "venv\Scripts\activate.bat" (
    echo Creating virtual environment...
    python -m venv venv
    call venv\Scripts\activate.bat
    pip install -r requirements.txt
) else (
    call venv\Scripts\activate.bat
)

python client\client_app.py
