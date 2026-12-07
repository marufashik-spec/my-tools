#!/bin/bash
cd "$(dirname "$0")"
if [ ! -d venv ]; then echo "Run setup_mac.command first."; read -p "Press Enter"; exit 1; fi
nohup venv/bin/python netspeed_mac.py >/dev/null 2>&1 &
echo "NetSpeed started. Look at the top-right menu bar. You can close this Terminal window."
