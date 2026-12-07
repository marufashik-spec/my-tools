#!/bin/bash
cd "$(dirname "$0")"
echo "=== SRT Maker (Mac) setup ==="
PY=""
for v in 3.11 3.12 3.10; do
  if command -v python$v >/dev/null 2>&1; then PY=python$v; break; fi
done
if [ -z "$PY" ]; then
  echo "Python 3.10-3.12 not found."
  echo "Install Python 3.11 from https://www.python.org/downloads/macos/ then run this again."
  read -p "Press Enter to close"; exit 1
fi
if ! $PY -c "import tkinter" >/dev/null 2>&1; then
  echo "tkinter (window library) missing. Use the python.org installer, not Homebrew Python."
  read -p "Press Enter to close"; exit 1
fi
$PY -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install torch faster-whisper transformers accelerate
echo
echo "Setup finished. Now open run_mac.command"
read -p "Press Enter to close"
