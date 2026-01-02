@echo off
REM Live Meeting Recorder - Offline Installation
REM Run this on a machine WITH internet to download packages

echo ========================================
echo Live Meeting Recorder
echo Offline Package Downloader
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found!
    echo Please install Python 3.10 or higher
    pause
    exit /b 1
)

echo Step 1: Downloading Python packages...
python live_recorder\download_offline_packages.py

if errorlevel 1 (
    echo.
    echo ERROR: Download failed!
    pause
    exit /b 1
)

echo.
echo ========================================
echo SUCCESS!
echo ========================================
echo.
echo Offline packages ready in: live_recorder_offline\
echo.
echo Next steps:
echo 1. Copy this entire folder to offline machine
echo 2. Run: install_live_recorder_offline.bat
echo.
pause
