@echo off
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python not found. Install Python, or serve this folder with any static server.
  pause
  exit /b 1
)
echo Starting http://localhost:8000 ...
start "word-server" /min cmd /c "python -m http.server 8000"
timeout /t 2 >nul
start "" "http://localhost:8000/"
exit /b 0
