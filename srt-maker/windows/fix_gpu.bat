@echo off
cd /d "%~dp0"
if not exist venv ( echo Run setup.bat first. & pause & exit /b )
call venv\Scripts\activate
echo === Switching PyTorch from CPU to NVIDIA GPU (CUDA) ===
echo This downloads about 2.5-3 GB. Please wait...
pip uninstall -y torch
for %%C in (cu130 cu128 cu126 cu118) do (
  echo.
  echo --- Trying %%C ---
  pip install torch --index-url https://download.pytorch.org/whl/%%C
  python -c "import torch,sys; sys.exit(0 if torch.cuda.is_available() else 1)" && goto ok
  pip uninstall -y torch
)
echo.
echo GPU version could not be installed. Update your NVIDIA driver (NVIDIA App) and run this again.
echo Installing CPU version back so the tool still works...
pip install torch
pause
exit /b
:ok
echo.
python -c "import torch; print('OK! Torch', torch.__version__, '| GPU:', torch.cuda.get_device_name(0))"
echo Done. Now run run.bat - Bangla will use the GPU.
pause
