@echo off
REM Genshin Live Manager launcher (Windows)
setlocal
cd /d "%~dp0.."
set GL_HOST=127.0.0.1
set GL_PORT=8000
start "" "http://127.0.0.1:%GL_PORT%/"
".venv\Scripts\python.exe" -m uvicorn app.main:app --host %GL_HOST% --port %GL_PORT%
endlocal