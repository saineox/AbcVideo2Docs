@echo off
REM Video Documentation Project - Windows Setup Script
REM Automatically installs dependencies and verifies setup

echo ================================================
echo Video Documentation Project - Setup
echo ================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://www.python.org/
    pause
    exit /b 1
)

echo [INFO] Python detected:
python --version
echo.

REM Upgrade pip
echo [INFO] Upgrading pip...
python -m pip install --upgrade pip
echo.

REM Install requirements
echo [INFO] Installing dependencies from requirements.txt...
pip install -r requirements.txt
echo.

REM Check hardware acceleration support
echo [INFO] Checking hardware acceleration support...
python check_hardware.py
echo.

REM Create necessary directories
echo [INFO] Creating directories...
if not exist "inputs" mkdir inputs
if not exist "outputs" mkdir outputs
if not exist "logs" mkdir logs
echo Created: inputs, outputs, logs
echo.

echo ================================================
echo Setup Complete!
echo ================================================
echo.
echo Next steps:
echo 1. Place your video files in the 'inputs' folder
echo 2. Edit 'config\settings.json' if needed
echo 3. Run: python main.py
echo.
pause
