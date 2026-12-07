@echo off
cd /d "%~dp0"
echo ===== Voice Clone Setup =====
set PYCMD=
for %%V in (3.11 3.10 3.12) do (
  if not defined PYCMD (
    py -%%V --version >nul 2>&1 && set PYCMD=py -%%V
  )
)
if not defined PYCMD (
  echo Python 3.10-3.12 not found. Install Python 3.11 from python.org ^(tick "Add to PATH"^), then run setup.bat again.
  pause
  exit /b 1
)
echo Using: %PYCMD%
echo.
echo The XTTS-v2 model uses the Coqui Public Model License ^(CPML^).
echo It is for NON-COMMERCIAL use only. Read: https://coqui.ai/cpml
set /p ACCEPT=Do you accept this license? Type Y to continue: 
if /i not "%ACCEPT%"=="Y" (
  echo Cancelled.
  pause
  exit /b 1
)
echo accepted> tos_accepted.flag
%PYCMD% -m venv venv
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
echo Installing PyTorch with CUDA ^(big download^)...
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu121
pip install coqui-tts gradio noisereduce pyloudnorm soundfile scipy
echo.
python -c "import torch;print('CUDA available:',torch.cuda.is_available())"
echo.
echo Setup done. Now run run.bat
pause
