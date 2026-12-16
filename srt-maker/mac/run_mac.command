#!/bin/bash
cd "$(dirname "$0")"
# First time: no environment yet -> run setup automatically
if [ ! -x venv/bin/python ]; then
  echo "First time: running setup..."
  bash setup_mac.command || exit 1
  [ -x venv/bin/python ] || exit 1
fi
PYV=venv/bin/python

# --- GPU check (Apple Silicon): make sure PyTorch with Apple GPU (MPS) works. Repairs itself, no separate fixer. ---
if [ "$(uname -m)" = "arm64" ]; then
  if ! "$PYV" -c "import torch,sys; sys.exit(0 if torch.backends.mps.is_available() else 1)" >/dev/null 2>&1; then
    echo "PyTorch with Apple GPU support is missing or broken. Installing it automatically (one time)..."
    "$PYV" -m pip --isolated install --upgrade --force-reinstall torch
  fi
  if "$PYV" -c "import torch,sys; sys.exit(0 if torch.backends.mps.is_available() else 1)" >/dev/null 2>&1; then
    # Lock this torch so no later "pip install" can replace it.
    TV=$("$PYV" -c "import torch;print(torch.__version__)")
    echo "torch==$TV" > venv/torch-lock.txt
    printf "[install]\nconstraint = %s\n" "$PWD/venv/torch-lock.txt" > venv/pip.conf
    echo "Apple GPU OK: PyTorch $TV"
  else
    echo "Apple GPU not available (old macOS?). Using CPU."
  fi
fi
[ "$1" = "--checkonly" ] && exit 0

export PYTORCH_ENABLE_MPS_FALLBACK=1
"$PYV" srt_maker.py
