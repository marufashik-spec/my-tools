#!/bin/bash
# Mac setup (Apple Silicon / Intel). Run:  bash setup_mac.command
cd "$(dirname "$0")"
PY=""
for v in python3.11 python3.10 python3.12; do
  if command -v $v >/dev/null 2>&1; then PY=$v; break; fi
done
if [ -z "$PY" ]; then
  echo "Python 3.10-3.12 not found. Install Python 3.11 from python.org (or: brew install python@3.11), then run again."
  exit 1
fi
echo "Using: $PY"
echo
echo "XTTS-v2 uses the Coqui Public Model License (CPML) - NON-COMMERCIAL only. Read: https://coqui.ai/cpml"
read -p "Do you accept this license? Type Y to continue: " ACCEPT
if [ "$ACCEPT" != "Y" ] && [ "$ACCEPT" != "y" ]; then echo "Cancelled."; exit 1; fi
echo accepted > tos_accepted.flag
$PY -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install torch torchaudio
pip install coqui-tts gradio noisereduce pyloudnorm soundfile scipy
echo
echo "Setup done. Now run:  bash run_mac.command"
