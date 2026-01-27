@echo off
setlocal enabledelayedexpansion
title Live Recorder Strict Setup

:MainMenu
cls
echo ============================================================
echo    Live Recorder - STRICT Environment Setup
echo    --------------------------------
echo    1. Full Strict Setup (venv_strict + requirements_strict.txt)
echo    2. Exit
echo ============================================================
echo.
set /p CHOICE="Select an option (1-2): "

if "%CHOICE%"=="1" goto :CleanSetup
if "%CHOICE%"=="2" goto :EOF

echo Invalid choice.
pause
goto :MainMenu

:CleanSetup
cls
echo [1/3] Verifying Python 3.11 Environment...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not detected!
    pause
    goto :MainMenu
)
for /f "tokens=2" %%v in ('python --version 2^>^&1') do set "PY_VER=%%v"
echo Found: Python %PY_VER%
echo.

echo [2/3] Creating 'venv_strict'...
if exist venv_strict (
    echo Removing existing venv_strict...
    rmdir /s /q venv_strict
)
python -m venv venv_strict
if errorlevel 1 (
    echo [ERROR] Failed to create venv_strict.
    pause
    goto :MainMenu
)
echo OK.

echo [3/3] Installing STRICT Dependencies...
call venv_strict\Scripts\activate.bat
python -m pip install --upgrade pip
echo Installing from requirements_strict.txt...
pip install -r requirements_strict.txt

if errorlevel 1 (
    echo [ERROR] Installation failed.
    pause
    goto :MainMenu
)

echo.
echo [Optional] Pre-loading Whisper AI Model...
python -c "import sys; sys.path.append('.'); from live_recorder.model_manager import WhisperModelManager; manager = WhisperModelManager(); success = manager.download_model('base'); sys.exit(0 if success else 1)"

echo ============================================================
echo    STRICT SETUP COMPLETE
echo ============================================================
echo To run using strict environment, activate 'venv_strict' manualy
echo or use 'venv_strict\Scripts\python.exe' in your commands.
echo.
pause
goto :EOF
