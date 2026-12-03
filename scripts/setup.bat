@echo off
REM First-run setup for Genshin Live Manager (Windows)
setlocal
cd /d "%~dp0.."

echo [1/5] Checking Python 3.12...
py -3.12 --version >nul 2>&1
if errorlevel 1 (
  echo Python 3.12 not found. Install with: winget install Python.Python.3.12
  exit /b 1
)

echo [2/5] Creating virtual environment...
if not exist ".venv" py -3.12 -m venv .venv

echo [3/5] Installing dependencies...
".venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt

echo [4/5] Preparing config and assets...
if not exist ".env" copy ".env.example" ".env" >nul
".venv\Scripts\python.exe" scripts\make_placeholder_assets.py

echo [5/5] Initializing database and running tests...
".venv\Scripts\python.exe" -c "from app.core import database as db; db.init_db(); print('DB ready')"
".venv\Scripts\python.exe" -m pytest tests\ -q

echo.
echo Setup complete. Launch with scripts\start.bat
endlocal