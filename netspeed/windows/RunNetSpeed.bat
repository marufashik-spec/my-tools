@echo off
cd /d "%~dp0"
python -c "import psutil" >nul 2>&1 || py -3 -m pip install --quiet psutil
where pyw >nul 2>&1
if %errorlevel%==0 (
  start "" pyw -3 "%~dp0netspeed.py"
) else (
  start "" pythonw "%~dp0netspeed.py"
)
