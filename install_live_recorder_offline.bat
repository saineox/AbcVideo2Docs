@echo off
REM Live Meeting Recorder - Offline Installation Script
REM Run this on offline machine after downloading packages

echo ========================================
echo Live Meeting Recorder
echo Offline Installation
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found!
    echo Please install Python 3.10 or higher first
    pause
    exit /b 1
)

REM Check offline packages
if not exist "live_recorder_offline\" (
    echo ERROR: Offline packages not found!
    echo Please run download_live_recorder_offline.bat first
    echo on a machine with internet
    pause
    exit /b 1
)

echo Step 1: Installing Live Recorder dependencies...
pip install --no-index --find-links=live_recorder_offline -r live_recorder\requirements_live.txt

if errorlevel 1 (
    echo.
    echo ERROR: Installation failed!
    pause
    exit /b 1
)

echo.
echo Step 2: Installing main app dependencies...
pip install --no-index --find-links=live_recorder_offline -r requirements.txt

if errorlevel 1 (
    echo.
    echo WARNING: Some main dependencies may have failed
    echo Live Recorder should still work
)

echo.
echo ========================================
echo Installation Complete!
echo ========================================
echo.
echo To launch Live Meeting Recorder:
echo   run_live_recorder.bat
echo.
echo Note: Whisper models can be downloaded later
echo via the UI when internet is available
echo.
pause
