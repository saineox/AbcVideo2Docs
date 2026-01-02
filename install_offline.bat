@echo off
REM ============================================================
REM Video Documentation Project - Offline Installation
REM Run this on the OFFLINE computer
REM ============================================================

echo ============================================================
echo Video Documentation Project - Offline Installer
echo ============================================================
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

REM ============================================================
echo Step 1: Installing pip packages
REM ============================================================
echo.

if exist "offline_packages" (
    echo Installing from offline_packages folder...
    pip install --no-index --find-links=offline_packages -r requirements.txt
    
    if errorlevel 1 (
        echo [WARNING] Some packages may have failed
        echo Trying individual installation...
        for %%f in (offline_packages\*.whl) do pip install --no-index --find-links=offline_packages "%%f"
    )
    echo [OK] Pip packages installed
) else (
    echo [ERROR] offline_packages folder not found!
    echo Please run download_all_dependencies.bat on a computer WITH internet first.
    pause
    exit /b 1
)

echo.
REM ============================================================
echo Step 2: Installing OCR models
REM ============================================================
echo.

if exist "offline_ocr_models" (
    echo Copying EasyOCR models...
    xcopy /E /I /Y "offline_ocr_models\*" "%USERPROFILE%\.EasyOCR\"
    echo [OK] OCR models installed
) else (
    echo [SKIP] offline_ocr_models not found - OCR will download on first use
)

echo.
REM ============================================================
echo Step 3: Installing Whisper models
REM ============================================================
echo.

if exist "offline_whisper_models" (
    echo Copying Whisper models...
    if not exist "%USERPROFILE%\.cache\huggingface" mkdir "%USERPROFILE%\.cache\huggingface"
    xcopy /E /I /Y "offline_whisper_models\*" "%USERPROFILE%\.cache\huggingface\"
    echo [OK] Whisper models installed
) else (
    echo [SKIP] offline_whisper_models not found - Whisper will download on first use
)

echo.
REM ============================================================
echo Step 4: Verifying installation
REM ============================================================
echo.

echo Checking core modules...
python -c "import cv2, easyocr, faster_whisper, streamlit, mss, sounddevice; print('[OK] Core modules installed')"

echo.
echo Checking Intel GPU support...
python -c "import openvino; print('[OK] OpenVINO installed')" 2>nul || echo [INFO] OpenVINO not installed (GPU acceleration unavailable)

echo.
echo Running full hardware check...
python check_hardware.py

echo.
echo ============================================================
echo INSTALLATION COMPLETE!
echo ============================================================
echo.
echo To start the application:
echo.
echo   Option 1 (Live Recorder):    run_live_recorder.bat
echo   Option 2 (Web GUI):          python gui_web.py
echo   Option 3 (CLI):              python main.py
echo.
echo Configuration: config\settings.json
echo.
echo For Intel GPU acceleration, ensure:
echo   - Intel GPU drivers are installed
echo   - settings.json has "use_openvino": true
echo.

pause
