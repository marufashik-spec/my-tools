@echo off
cd /d "%~dp0"
echo === SRT Maker setup ===
set PY=
for %%V in (3.11 3.10 3.12) do (
  if not defined PY ( py -%%V -c "1" >nul 2>&1 && set PY=py -%%V )
)
if not defined PY ( echo Python 3.10-3.12 not found. & pause & exit /b )
if not exist venv\Scripts\python.exe %PY% -m venv venv
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install faster-whisper transformers accelerate
echo Installing NVIDIA libraries for GPU speed (about 1 GB)...
venv\Scripts\python.exe -m pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
echo Checking the GPU version of PyTorch...
call run.bat /checkonly
echo.
echo Setup finished. From now on just double-click run.bat
pause
