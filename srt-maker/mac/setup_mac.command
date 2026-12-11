#!/bin/bash
cd "$(dirname "$0")"
echo "=== SRT Maker (Mac) setup ==="
# --- find a Python whose Tk works on macOS (python.org build, Tk 8.6.13 or newer) ---
tk_ok() { "$1" -c "import tkinter,sys; v=tkinter.Tcl().eval('info patchlevel'); p=[int(x) for x in v.split('.')[:3]]; sys.exit(0 if p>=[8,6,13] else 1)" >/dev/null 2>&1; }
PY=""
for c in /Library/Frameworks/Python.framework/Versions/3.1[0-9]/bin/python3 /opt/homebrew/bin/python3.1[0-9] /usr/local/bin/python3.1[0-9] python3.13 python3.12 python3.11 python3.10; do
  if command -v "$c" >/dev/null 2>&1 && tk_ok "$c"; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  echo "No Python with a working window library (Tk 8.6.13+) was found."
  echo "Apple's built-in python3 shows a blank black window on new macOS."
  echo "Fix: install Python 3.12 or 3.13 from https://www.python.org/downloads/macos/ (the macOS installer),"
  echo "then run this file again."
  read -p "Press Enter to close"; exit 1
fi
echo "Using: $PY  (Tk $("$PY" -c "import tkinter;print(tkinter.Tcl().eval('info patchlevel'))"))"
if [ -d venv ] && ! tk_ok venv/bin/python; then echo "Old setup used a Python with a broken window library. Rebuilding..."; rm -rf venv; fi
"$PY" -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install faster-whisper transformers accelerate
# PyTorch last, so nothing replaces it. On Apple Silicon the normal build already includes Apple GPU (MPS).
pip install --upgrade torch
echo
python -c "import torch,platform; m=torch.backends.mps.is_available(); print('Torch', torch.__version__, '|', 'Apple GPU (MPS): YES - Bangla will use the GPU' if m else 'Apple GPU (MPS): NO - will run on CPU (Intel Mac or old macOS)')"
echo
echo "Setup finished. Now open run_mac.command"
read -p "Press Enter to close"
