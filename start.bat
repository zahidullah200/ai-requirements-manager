@echo off
rem Sets up the project when needed, then starts the backend and the frontend.
setlocal
cd /d "%~dp0"

netstat -ano | findstr /r /c:":8000 .*LISTENING" >nul && (
    echo Port 8000 is already in use, so a backend may be running already.
    echo Close its window, then run start.bat again.
    goto :failed
)

where npm >nul 2>nul || (
    echo Node.js was not found. Install it from https://nodejs.org and run start.bat again.
    goto :failed
)

if not exist "backend\.venv\Scripts\python.exe" (
    echo Creating the Python environment. This happens only once.
    py -3 -m venv backend\.venv 2>nul || python -m venv backend\.venv || goto :failed
)

set "PY=%CD%\backend\.venv\Scripts\python.exe"
echo Checking packages...
"%PY%" -m pip install --quiet --disable-pip-version-check -r backend\requirements-dev.txt || goto :failed
"%PY%" backend\create_env.py || goto :failed
"%PY%" backend\manage.py migrate --verbosity 0 || goto :failed
call npm install --prefix frontend --no-fund --no-audit --loglevel=error || goto :failed
if "%~1"=="--setup-only" exit /b 0

start "Backend" /d "%CD%\backend" cmd /k ".venv\Scripts\python.exe manage.py runserver"
start "Frontend" /d "%CD%\frontend" cmd /k "npm run dev -- --open"

echo.
echo The app opens in your browser in a moment.
echo To stop it, close the Backend and Frontend windows.
timeout /t 8 >nul
exit /b 0

:failed
echo.
echo The app was not started.
pause
exit /b 1
