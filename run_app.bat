@echo off
title Live Recorder
setlocal enabledelayedexpansion

echo ============================================================
echo    Live Recorder - Starting Application
echo ============================================================
echo.

REM Check if virtual environment exists
if not exist venv\Scripts\activate.bat (
    echo ERROR: Virtual environment not found!
    echo Please run setup_venv.bat first.
    pause
    exit /b 1
)

REM Activate virtual environment
call venv\Scripts\activate.bat

echo.
echo Running self-checks...
python tests/verify_config_separation.py
if errorlevel 1 (
    echo [WARNING] Configuration separation check FAILED.
    echo Please check logs/ or tests/.
    timeout /t 3
) else (
    echo [OK] Configuration separation verified.
)
echo.

:start
cls
echo ============================================================
echo    Live Recorder - Running
echo ============================================================
echo.
echo Visit: http://localhost:8501
echo.
echo Login: admin / cgi@123
echo.
echo [NOTE] To stop:
echo 1. Press Ctrl+C in this window
echo 2. If asked "Terminate batch job (Y/N)?", PRESS 'N'
echo    (Pressing 'N' allows you to Restart gracefully)
echo ============================================================
echo.

REM Using 'call' to run python allows the batch file to survive better
call python -m streamlit run live_recorder/live_recorder_app.py --server.headless true

echo.
echo ============================================================
echo    SERVER STOPPED
echo ============================================================
echo.
echo Press 'R' to RESTART the server
echo Press 'Q' to QUIT
echo.

choice /c RQ /n /m "Select Option [R/Q]: "
if errorlevel 2 goto end
if errorlevel 1 goto start

:end
echo.
echo Goodbye!
timeout /t 2 >nul
