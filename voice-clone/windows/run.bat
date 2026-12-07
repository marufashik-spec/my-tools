@echo off
cd /d "%~dp0"
if not exist venv\Scripts\activate.bat (
  echo Run setup.bat first.
  pause
  exit /b 1
)
if exist tos_accepted.flag set COQUI_TOS_AGREED=1
call venv\Scripts\activate.bat
python app.py
pause
