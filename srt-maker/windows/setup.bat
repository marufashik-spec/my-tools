@echo off
cd /d "%~dp0"
echo === SRT Maker setup ===
set PY=
for %%V in (3.11 3.10 3.12) do (
  if not defined PY ( py -%%V -c "1" >nul 2>&1 && set PY=py -%%V )
)
if not defined PY ( echo Python 3.10-3.12 not found. & pause & exit /b )
%PY% -m venv venv
call venv\Scripts\activate
python -m pip install --upgrade pip
pip install faster-whisper transformers accelerate
echo Installing NVIDIA libraries for GPU speed (about 1 GB)...
pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
echo Installing GPU version of PyTorch (last, so nothing replaces it)...
call fix_gpu.bat
echo.
echo Setup finished. Now double-click run.bat
pause
