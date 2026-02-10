@echo off
echo Starting Digital Diet System...

:: 1. Start Flask App in a new window
start "Digital Diet Web App" cmd /k "cd digital_diet_project && title Flask App && python app.py"

:: 2. Start Live Monitor in a new window
start "Digital Diet Live Monitor" cmd /k "cd digital_diet_project && title Live Monitor && python monitor.py"

:: 3. Wait a moment for server to start, then open browser
timeout /t 5
start http://127.0.0.1:5000

echo System Started. You can close this window.
timeout /t 5
exit
