@echo off
cd /d "%~dp0"
python "%~dp0engine\tools\port.py" build
if errorlevel 1 pause
