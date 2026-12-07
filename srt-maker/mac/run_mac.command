#!/bin/bash
cd "$(dirname "$0")"
if [ ! -d venv ]; then echo "Run setup_mac.command first."; read -p "Press Enter"; exit 1; fi
source venv/bin/activate
export PYTORCH_ENABLE_MPS_FALLBACK=1
python srt_maker.py
