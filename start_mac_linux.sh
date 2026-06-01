#!/bin/bash
# TranscribeX — Mac/Linux Launcher

echo ""
echo "  🎙️  TranscribeX — Free Video to Text"
echo "  ─────────────────────────────────────"
echo ""

# Check Python
if ! command -v python3 &>/dev/null; then
    echo "❌ Python 3 not found."
    echo "   Install from: https://python.org"
    exit 1
fi

PYTHON=$(command -v python3)

# Create venv if not exists
if [ ! -d ".venv" ]; then
    echo "[Setup] Creating virtual environment..."
    $PYTHON -m venv .venv
fi

# Activate
source .venv/bin/activate

# Install deps
echo "[Setup] Checking dependencies..."
pip install -q -r requirements.txt

echo ""
echo "[Ready] Starting TranscribeX server..."
echo "[Ready] Open: http://localhost:5000"
echo "[Ready] Press Ctrl+C to stop"
echo ""

# Auto-open browser
if [[ "$OSTYPE" == "darwin"* ]]; then
    (sleep 2 && open "http://localhost:5000") &
elif command -v xdg-open &>/dev/null; then
    (sleep 2 && xdg-open "http://localhost:5000") &
fi

python server.py
