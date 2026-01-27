@echo off
setlocal enabledelayedexpansion
title Live Recorder - Offline Downloader

echo ============================================================
echo    Live Recorder - Offline Package Downloader
echo    ------------------------------------------
echo    This script will download all dependencies for
echo    offline installation.
echo ============================================================
echo.

REM Check for Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not detected!
    echo Please install Python 3.11.x from: https://www.python.org/downloads/
    pause
    exit /b 1
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do set "PY_VER=%%v"
echo Found: Python %PY_VER%
echo.

echo [1/2] Creating/Activating temporary environment...
if not exist "venv_downloader" (
    echo Creating temporary venv for downloader...
    python -m venv venv_downloader
)

call venv_downloader\Scripts\activate.bat
python -m pip install --upgrade pip --quiet

REM Install huggingface_hub for model downloading (optional in script, but good to have)
echo Installing helper tools...
python -m pip install huggingface_hub --quiet

echo.
echo [2/2] Starting Download Process...
echo.

REM Run the Python downloader script
python live_recorder/download_offline_packages.py %*

if errorlevel 1 (
    echo.
    echo [ERROR] Download process encountered errors.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo    DOWNLOAD COMPLETE
echo    -----------------
echo    Packages are in: offline_packages/
echo    Models are in:   models/
echo.
echo    You can now copy this entire folder to an offline machine.
echo ============================================================
echo.
pause
