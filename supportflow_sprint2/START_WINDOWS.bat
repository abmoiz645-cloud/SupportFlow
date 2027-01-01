@echo off
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Install Python 3.10 or newer and select Add Python to PATH.
  pause
  exit /b 1
)
echo Open http://127.0.0.1:8000 in Chrome or Edge once the server starts.
python server.py
pause
