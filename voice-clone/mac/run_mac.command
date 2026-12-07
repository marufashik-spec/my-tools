#!/bin/bash
cd "$(dirname "$0")"
if [ ! -f venv/bin/activate ]; then echo "Run setup_mac.command first."; exit 1; fi
if [ -f tos_accepted.flag ]; then export COQUI_TOS_AGREED=1; fi
export PYTORCH_ENABLE_MPS_FALLBACK=1
source venv/bin/activate
python app.py
