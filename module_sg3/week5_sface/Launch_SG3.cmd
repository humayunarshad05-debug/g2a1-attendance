@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run the README Windows environment setup first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" scripts\launcher.py
if errorlevel 1 pause
