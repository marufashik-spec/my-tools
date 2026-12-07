@echo off
cd /d "%~dp0"
if not exist venv ( echo Run setup.bat first. & pause & exit /b )
start "" venv\Scripts\pythonw.exe srt_maker.py
