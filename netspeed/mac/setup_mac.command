#!/bin/bash
cd "$(dirname "$0")"
echo "=== NetSpeed (Mac) setup ==="
PY=""
for v in 3.13 3.12 3.11 3.10 3; do
  if command -v python$v >/dev/null 2>&1; then PY=python$v; break; fi
done
if [ -z "$PY" ]; then
  echo "Python 3 not found. Install from https://www.python.org/downloads/macos/"
  read -p "Press Enter to close"; exit 1
fi
$PY -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install rumps psutil
echo
echo "Setup finished. Now run run_mac.command"
read -p "Press Enter to close"
