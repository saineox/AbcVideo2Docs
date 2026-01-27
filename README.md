# Live Recorder - Deployment Package

A standalone screen and audio recording application with automatic transcription using Whisper AI.

## ⚠️ IMPORTANT: Python Version

> **Recommended: Python 3.10.x or 3.11.x**  
> - Python 3.11.x is the most tested and reliable option
> - Python 3.10.x also works well
> - Python 3.12.x works but some packages may require compilation
> - Python 3.13+ is NOT supported yet
>
> Download Python 3.11:
> - Windows: https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe
> - All platforms: https://www.python.org/downloads/windows/

---

## 🚀 Quick Start

### Step 1: Setup (First Time Only)
```batch
setup_venv.bat
```
This will:
- Check Python version (3.10.x or 3.11.x recommended)
- Create virtual environment
- Install all dependencies
- Download Whisper model

### Step 2: Run the Application
```batch
run_app.bat
```

### Step 3: Login
- **Username:** `admin`
- **Password:** `cgi@123`

---

## 📋 System Requirements

| Requirement | Version |
|-------------|---------|
| **Python** | **3.10.x or 3.11.x** (Recommended) |
| **RAM** | 8 GB recommended |
| **Storage** | 5 GB free |
| **FFmpeg** | Required for recording |

### Installing Python 3.11 (Recommended)

1. Download from: https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe
2. During installation, CHECK "Add Python to PATH"
3. Verify: `python --version` should show `Python 3.11.x`

### Installing FFmpeg (Required)

**Option 1: Chocolatey (Recommended)**
```batch
choco install ffmpeg
```

**Option 2: Manual**
1. Download from: https://ffmpeg.org/download.html
2. Extract to `C:\ffmpeg`
3. Add `C:\ffmpeg\bin` to PATH
4. Verify: `ffmpeg -version`

---

## ✨ Features

- **🎥 Live Screen Recording** - Capture screen with audio
- **🎤 Audio Capture** - System audio + microphone
- **📝 AI Transcription** - Whisper-based speech-to-text
- **📸 Smart Screenshots** - Automatic change detection
- **📄 Document Export** - DOCX, PDF, HTML, Markdown
- **🔐 Secure Login** - Session-based authentication

---

## 📁 Folder Structure

```
Live_Recorder_Deploy/
├── live_recorder/           # Main application
│   ├── live_recorder_app.py # Streamlit web UI
│   ├── recorder.py          # Screen/audio capture
│   ├── config_live.json     # Settings
│   └── recordings/          # Output folder
├── src/                     # Utilities
├── logs/                    # Application logs
├── venv/                    # Virtual environment (after setup)
├── requirements_frozen.txt  # Pinned dependencies
├── setup_venv.bat          # Setup script
├── run_app.bat             # Launch script
└── README.md               # This file
```

---

## 📦 Dependencies

Key packages installed by setup:
- `streamlit` - Web UI framework
- `faster-whisper` - AI transcription
- `easyocr` - OCR for screenshots
- `opencv-python` - Video processing
- `mss` - Screen capture
- `sounddevice` / `soundfile` - Audio capture

---

## 🔧 Troubleshooting

### "Wrong Python version"
Install Python 3.10.x or 3.11.x from https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe

### "... was unexpected at this time" error
This batch script syntax error is fixed in the current version. Re-download the deployment package.

### "FFmpeg not found"
See FFmpeg installation section above.

### "Module not found" errors
1. Delete the `venv` folder
2. Ensure you have Python 3.10.x or 3.11.x installed
3. Run `setup_venv.bat` again

### Recording has no audio
- Check Windows sound settings
- Ensure microphone permissions are granted

### Setup takes too long
- First-time setup downloads ~2GB of AI models
- Expect 10-15 minutes on fast internet
- Be patient!

---

## 🔒 Login Credentials

| Username | Password |
|----------|----------|
| admin | cgi@123 |

---

## 📝 Version History

- **v1.2** (2026-01-25): 
    - **OCR Optimized:** Reverted to original engine but defaulted to English-only to remove garbage output.
    - **UI Improvements:** Added permanent "Delete" and "Open Doc" buttons even after processing.
    - **UI Layout:** Unified all action buttons into a single clean row (no more double rows).
    - **Transcription:** Fixed model selection (Base/Medium/Large) and restored original audio engine.
    - **Bug Fixes:** Fixed "Document not found" error and vanishing buttons.
- **v1.1** (2026-01-25): Fixed batch script syntax, updated Python requirements
- **v1.0** (2026-01-22): Initial release

---

## 🌍 New Environment Deployment (Taste)

To deploy this application in a new environment:

1.  **Copy Files:** Copy the entire `Live_Recorder_Deploy` folder to the target machine.
2.  **Install Python:** Ensure **Python 3.11.x** is installed and added to PATH.
3.  **Install FFmpeg:** Run `choco install ffmpeg` or install manually.
4.  **Run Setup:** Double-click `setup_venv.bat` to install dependencies (internet required).
5.  **Start App:** Double-click `run_app.bat`.

**Note:** The first run will download ~2GB of AI models.

---

## 🛠️ Smart Deployment (Offline Mode)

The `setup_venv.bat` script includes **Smart Caching Logic** to support offline environments:

1.  **First Run (Online):** 
    - Installs dependencies from the internet.
    - **Automatically caches** all packages to `offline_packages/`.
    
2.  **Next Run / New Machine (Offline):**
    - Checks for `offline_packages/`.
    - If found, installs **100% offline** (no internet needed).
    - Prioritizes local files for faster setup.

**To reuse this logic in a new project:**
Simply copy the `setup_venv.bat` file. It is self-contained and handles:
- Python 3.11 check
- Venv creation
- Hybrid Online/Offline installation logic

---

## 📝 License

Internal use only.
