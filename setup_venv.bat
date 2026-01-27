@echo off
setlocal enabledelayedexpansion
title Live Recorder Setup

:MainMenu
cls
echo ============================================================
echo    Live Recorder - Deployment Setup
echo    --------------------------------
echo    1. Full Clean Setup (Reinstall venv + Deps)
echo    2. Update Dependencies Only
echo    3. Download/Verify Whisper Models
echo    4. Exit
echo ============================================================
echo.
set /p CHOICE="Select an option (1-4): "

if "%CHOICE%"=="1" goto :CleanSetup
if "%CHOICE%"=="2" goto :UpdateDeps
if "%CHOICE%"=="3" goto :DownloadModels
if "%CHOICE%"=="4" goto :EOF

echo Invalid choice.
pause
goto :MainMenu

:CleanSetup
cls
echo [1/5] Verifying Python 3.11 Environment...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not detected!
    echo Please install Python 3.11.x from: https://www.python.org/downloads/
    pause
    goto :MainMenu
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do set "PY_VER=%%v"
echo Found: Python %PY_VER%
echo.

echo [2/5] Cleaning and Creating Virtual Environment...
if exist venv (
    echo Removing existing venv...
    rmdir /s /q venv
)
echo Creating new venv...
python -m venv venv
if errorlevel 1 (
    echo [ERROR] Failed to create venv.
    pause
    goto :MainMenu
)
echo OK: Environment created.
echo.

:UpdateDeps
echo [3/5] Installing Dependencies...
if not exist venv (
    echo [ERROR] venv not found! Please run 'Full Clean Setup' first.
    pause
    goto :MainMenu
)

call venv\Scripts\activate.bat
python -m pip install --upgrade pip --quiet

if exist "offline_packages" (
    echo Found 'offline_packages'. Attempting Offline Install...
    pip install --no-index --find-links=offline_packages -r requirements.txt
    if errorlevel 1 (
        echo [WARNING] Offline install failed. Trying Internet...
        goto :OnlineInstall
    ) else (
        echo OK: Installed from Offline Cache.
        goto :ModelPrep
    )
) else (
    goto :OnlineInstall
)

:OnlineInstall
echo [Update] Fetching dependencies using smart downloader...
python live_recorder/download_offline_packages.py
if errorlevel 1 (
    echo [WARNING] Smart download encountered errors.
    echo Attempting direct online install as fallback...
    pip install -r requirements.txt
) else (
    echo [Install] Installing from local 'offline_packages' cache...
    pip install --no-index --find-links=offline_packages -r requirements.txt
)

if errorlevel 1 (
    echo [ERROR] Installation failed.
    pause
    if "%CHOICE%"=="2" goto :MainMenu
    exit /b 1
)

echo OK: Dependencies installed and cached.

:ModelPrep
:DownloadModels
echo.
echo [4/5] Pre-loading Whisper AI Model...
if not exist "venv" (
    echo [ERROR] venv not found! Please run setup first.
    pause
    goto :MainMenu
)
if "%VIRTUAL_ENV%"=="" call venv\Scripts\activate.bat

echo Downloading/Verifying 'base' model to local 'models' folder...
python -c "import sys; sys.path.append('.'); from live_recorder.model_manager import WhisperModelManager; manager = WhisperModelManager(); success = manager.download_model('base'); sys.exit(0 if success else 1)"

if errorlevel 1 (
    echo [ERROR] Model download failed. Check internet or disk space.
) else (
    echo [SUCCESS] Model 'base' is ready in 'models/' folder.
)
echo.

if "%CHOICE%"=="3" (
    echo returning to menu...
    pause
    goto :MainMenu
)

REM 6. Validation
echo [5/5] Final System Check...
if not exist "live_recorder/recordings" mkdir "live_recorder/recordings"
if not exist "config" mkdir "config"

echo ============================================================
echo    SETUP COMPLETE
echo ============================================================
echo.
echo Usage:
echo   Run 'run_app.bat' to start the server.
echo.
pause
goto :EOF
