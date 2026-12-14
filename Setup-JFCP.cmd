@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHON=.venv\Scripts\python.exe"
if exist "%PYTHON%" goto prepare
python -c "from jfcp.platforms import require_windows11; require_windows11()" || goto failed
python -m venv .venv || goto failed
:prepare
"%PYTHON%" -m jfcp setup || goto failed
"%PYTHON%" -c "import imageio_ffmpeg as v,lupa as l; from lupa import lua53; raise SystemExit((v.__version__, l.__version__) != ('0.6.0', '2.8'))" 2>nul && goto check
"%PYTHON%" -m pip --version >nul 2>&1 || "%PYTHON%" -m ensurepip || goto failed
"%PYTHON%" -m pip install -r requirements-menu.txt -r requirements-intro.txt || goto failed
:check
"%PYTHON%" -m jfcp doctor || goto failed
"%PYTHON%" -m jfcp menu inspect || goto failed
"%PYTHON%" -m jfcp gbc charge || goto failed
echo.
echo Launch-JFCP.cmd   /   Play-GBC.cmd
exit /b 0
:failed
pause
exit /b 1
