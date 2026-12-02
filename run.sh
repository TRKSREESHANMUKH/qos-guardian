#!/usr/bin/env bash
# QoS GUARDIAN: Application Launch Script (macOS & Linux)
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "[-] Virtual environment not found. Running automated setup first..."
    bash "$SCRIPT_DIR/setup.sh"
fi

echo "=================================================================="
echo "🛡️  Launching QoS GUARDIAN Laboratory..."
echo "=================================================================="

source "$VENV_DIR/bin/activate"
cd "$SCRIPT_DIR"
streamlit run app.py
