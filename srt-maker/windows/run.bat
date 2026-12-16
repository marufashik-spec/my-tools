@echo off
cd /d "%~dp0"
if not exist venv\Scripts\python.exe (
  echo First time: running setup...
  call setup.bat
  if not exist venv\Scripts\python.exe exit /b
)
call :gpucheck
if /i "%~1"=="/checkonly" exit /b
start "" venv\Scripts\pythonw.exe srt_maker.py
exit /b

:gpucheck
rem --- Make sure the NVIDIA GPU version of PyTorch is installed. Repairs itself, no separate fixer. ---
where nvidia-smi >nul 2>&1 || exit /b
venv\Scripts\python.exe -c "import torch,sys; sys.exit(0 if torch.cuda.is_available() else 1)" >nul 2>&1 && goto gpu_ok
echo.
echo GPU version of PyTorch is missing. Installing it automatically (one time, about 3 GB)...
venv\Scripts\python.exe -m pip --isolated uninstall -y torch
for %%C in (cu130 cu128 cu126 cu118) do (
  venv\Scripts\python.exe -m pip --isolated install torch --index-url https://download.pytorch.org/whl/%%C
  venv\Scripts\python.exe -c "import torch,sys; sys.exit(0 if torch.cuda.is_available() else 1)" >nul 2>&1 && goto gpu_ok
  venv\Scripts\python.exe -m pip --isolated uninstall -y torch
)
echo Could not install the GPU version. Update the NVIDIA driver (NVIDIA App). Using CPU for now.
venv\Scripts\python.exe -m pip --isolated install torch
exit /b
:gpu_ok
rem Lock this torch so no later "pip install" can swap it for the CPU version again.
for /f "delims=" %%V in ('venv\Scripts\python.exe -c "import torch;print(torch.__version__)"') do set TV=%%V
> venv\torch-lock.txt echo torch==%TV%
> venv\pip.ini echo [install]
>> venv\pip.ini echo constraint = %~dp0venv\torch-lock.txt
echo GPU OK: PyTorch %TV%
exit /b
