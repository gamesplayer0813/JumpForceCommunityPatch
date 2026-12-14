@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
"%PYTHON%" -m jfcp battle run --variant B --case pressure --wait-for-lock --timeout 420
set "STATUS=%ERRORLEVEL%"
pause
exit /b %STATUS%
