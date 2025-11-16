@echo off
setlocal ENABLEDELAYEDEXPANSION

:: ============================================================================
::    Learning Pipeline MVP - Auto Launcher (Relative Path, Clean Exit)
:: ============================================================================

:: automatically detect project directory (folder of this BAT file)
set "PROJECT_DIR=%~dp0"
set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"

:: name of your venv folder
set "VENV_DIR=venv"

cls
echo ============================================================
echo   Starting Learning Pipeline MVP
echo ============================================================
echo PROJECT DIRECTORY: %PROJECT_DIR%
echo.

:: ----------------------------------------------------------------------------
:: Check if venv exists
:: ----------------------------------------------------------------------------
if not exist "%PROJECT_DIR%\%VENV_DIR%\Scripts\activate.bat" (
    echo [ERROR] Virtual environment not found at:
    echo        "%PROJECT_DIR%\%VENV_DIR%\Scripts\activate.bat"
    echo.
    echo Please create it first:
    echo     python -m venv venv
    echo     venv\Scripts\activate
    echo     pip install -r requirements.txt
    pause
    goto :eof
)

:: ----------------------------------------------------------------------------
:: Activate venv
:: ----------------------------------------------------------------------------
echo Activating virtual environment...
call "%PROJECT_DIR%\%VENV_DIR%\Scripts\activate.bat"

:: ----------------------------------------------------------------------------
:: Initialize DB once
:: ----------------------------------------------------------------------------
echo Initializing database (if needed)...
python -c "from app import db; db.init_db(); print('DB initialized')"
echo.

:: --- Start backend only once ---
echo == Starting Backend API on port 8000 ==
start "LP_BACKEND" /min cmd /c "cd /d %PROJECT_DIR% && call %VENV_DIR%\Scripts\activate.bat && uvicorn app.main:app --reload --port 8000"
echo Backend running in background...
echo.

set "LEARNER_STARTED=0"
set "ADMIN_STARTED=0"

:menu
cls
echo *********************************************
echo   Welcome to Learning System !!
echo *********************************************
echo.
echo   Select an option:
echo.
echo     1. Student   - Take Quiz
echo     2. Admin     - View Dashboard
echo     3. Exit      - Stop all services and close
echo.

set "choice="
set /p choice="Enter choice (1-3): "

if "%choice%"=="1" (
    echo.
    if "!LEARNER_STARTED!"=="0" (
        echo Starting Learner UI...
        start "LP_LEARNER" /min cmd /c "cd /d %PROJECT_DIR% && call %VENV_DIR%\Scripts\activate.bat && streamlit run streamlit_app.py --server.port 8501 --server.headless true"
        set "LEARNER_STARTED=1"
        timeout /t 1 >nul
    ) else (
        echo Learner UI already running.
    )
    echo Opening Learner UI in browser...
    start "" "http://localhost:8501"
    timeout /t 1 >nul
    goto menu
)

if "%choice%"=="2" (
    echo.
    if "!ADMIN_STARTED!"=="0" (
        echo Starting Admin UI...
        start "LP_ADMIN"   /min cmd /c "cd /d %PROJECT_DIR% && call %VENV_DIR%\Scripts\activate.bat && streamlit run admin_dashboard.py --server.port 8502 --server.headless true"
        set "ADMIN_STARTED=1"
        timeout /t 1 >nul
    ) else (
        echo Admin UI already running.
    )
    echo Opening Admin Dashboard in browser...
    start "" "http://localhost:8502"
    timeout /t 1 >nul
    goto menu
)

if "%choice%"=="3" (
    echo.
    echo Stopping all services...

    rem Kill backend window + its child processes (uvicorn/python)
    taskkill /F /T /FI "WINDOWTITLE eq LP_BACKEND"  >nul 2>&1

    rem Kill learner Streamlit window + child python
    taskkill /F /T /FI "WINDOWTITLE eq LP_LEARNER"  >nul 2>&1

    rem Kill admin Streamlit window + child python
    taskkill /F /T /FI "WINDOWTITLE eq LP_ADMIN"    >nul 2>&1

    echo All services requested to stop. Goodbye!
    timeout /t 1 >nul
    goto end
)

echo Invalid choice.
pause
goto menu

:end
endlocal
exit /b 0
