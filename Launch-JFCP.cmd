@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m jfcp menu play
) else (
    python -m jfcp menu play
)
if errorlevel 1 pause
