@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  start "Factoorno Server" cmd /k "py -3 app.py"
) else (
  start "Factoorno Server" cmd /k "python app.py"
)
timeout /t 2 /nobreak >nul
start "" "http://127.0.0.1:8765"
