@echo off
REM ============================================================
REM Video Documentation Project - Download All Dependencies
REM Run this on a computer WITH internet connection
REM Includes: Intel GPU (OpenVINO) support for Windows 10
REM ============================================================

echo ============================================================
echo Video Documentation Project - Offline Package Downloader
echo ============================================================
echo.
echo Includes Intel GPU acceleration via OpenVINO
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.10 or higher
    pause
    exit /b 1
)

echo [OK] Python found
python --version
echo.

REM Create offline packages folder
if not exist "offline_packages" mkdir offline_packages

echo ============================================================
echo Step 1: Downloading pip packages (~1.3 GB with OpenVINO)
echo ============================================================
echo.

pip download -r requirements.txt -d offline_packages --prefer-binary

if errorlevel 1 (
    echo [WARNING] Some packages may have failed to download
    echo Trying with --no-deps option...
    pip download -r requirements.txt -d offline_packages --prefer-binary --no-deps
)

echo.
echo ============================================================
echo Step 2: Downloading EasyOCR models
echo ============================================================
echo.

python download_ocr_models.py

echo.
echo ============================================================
echo Step 3: Downloading Whisper models
echo ============================================================
echo.

python download_whisper_models.py

echo.
echo ============================================================
echo DOWNLOAD COMPLETE!
echo ============================================================
echo.
echo Package location: %CD%\offline_packages
echo OCR models: %CD%\offline_ocr_models
echo Whisper models: %CD%\offline_whisper_models
echo.
echo NEXT STEPS:
echo 1. Copy this ENTIRE folder to USB drive
echo 2. Transfer to offline computer
echo 3. Run: install_offline.bat
echo.

pause
