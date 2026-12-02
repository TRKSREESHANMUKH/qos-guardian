@echo off
REM QoS GUARDIAN: Windows Launcher
echo ==================================================================
echo   QoS GUARDIAN: Adaptive Network Simulator (Windows)
echo ==================================================================

IF NOT EXIST ".venv" (
    echo [*] Creating virtual environment...
    python -m venv .venv
    call .venv\Scripts\activate
    python -m pip install --upgrade pip
    pip install -r requirements.txt
) ELSE (
    call .venv\Scripts\activate
)

echo [*] Launching Streamlit Application...
streamlit run app.py
pause
