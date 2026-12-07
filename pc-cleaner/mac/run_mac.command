#!/bin/bash
cd "$(dirname "$0")"
PY=""
for v in 3.13 3.12 3.11 3.10 3; do
  if command -v python$v >/dev/null 2>&1 && python$v -c "import tkinter" >/dev/null 2>&1; then PY=python$v; break; fi
done
if [ -z "$PY" ]; then
  echo "Python with tkinter not found. Install Python from https://www.python.org/downloads/macos/"
  read -p "Press Enter to close"; exit 1
fi
$PY cleaner.py
