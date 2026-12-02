#!/usr/bin/env bash
# QoS GUARDIAN: Environment Setup Script (macOS & Linux)
set -e

echo "=================================================================="
echo "🛡️  QoS GUARDIAN: Adaptive Network Simulator Setup"
echo "=================================================================="

# Check for Python 3.11 or 3.12
PYTHON_CMD=""
if command -v /usr/local/bin/python3.12 &> /dev/null; then
    PYTHON_CMD="/usr/local/bin/python3.12"
elif command -v python3.12 &> /dev/null; then
    PYTHON_CMD="python3.12"
elif command -v python3.11 &> /dev/null; then
    PYTHON_CMD="python3.11"
elif command -v python3 &> /dev/null; then
    PYTHON_CMD="python3"
else
    echo "[-] Error: Python 3 is not installed. Please install Python 3.11 or 3.12."
    exit 1
fi

echo "[+] Detected Python interpreter: $($PYTHON_CMD --version)"

# Create local virtual environment
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "[+] Creating virtual environment in $VENV_DIR..."
    $PYTHON_CMD -m venv "$VENV_DIR"
else
    echo "[+] Existing virtual environment found in $VENV_DIR."
fi

# Activate and install dependencies
echo "[+] Installing project dependencies from requirements.txt..."
source "$VENV_DIR/bin/activate"
pip install --upgrade pip --quiet
pip install -r "$SCRIPT_DIR/requirements.txt" --quiet

echo ""
echo "[✓] Setup completed successfully!"
echo "    To launch QoS Guardian, simply run: ./run.sh"
echo "=================================================================="
