# Video Documentation Project - Deployment Package

## 🎯 Overview

Complete deployment package for the Video Documentation Project with:
- **Video Processing**: Extract screenshots, OCR text, and transcribe audio
- **Live Recorder**: Real-time screen and audio capture for meetings
- **Web GUI**: Streamlit-based user interface
- **Intel GPU Acceleration**: OpenVINO support for faster processing on Intel hardware
- **Offline Support**: Works without internet after initial setup

---

## 📋 Features

### Video Documentation
- 📷 Automatic screenshot capture at configurable intervals
- 📝 OCR text extraction (English, Hindi, Marathi)
- 🎤 Audio transcription using Whisper (offline)
- 📄 Professional DOCX output with embedded images
- 🔍 DevOps command detection

### Live Recorder
- 🖥️ Real-time screen recording
- 🎙️ Audio capture with transcription
- 📸 Smart screenshot detection
- 📝 Live document generation

### Additional
- 🌐 Web GUI (Streamlit)
- ⚙️ Configurable settings
- 📊 Batch processing support

---

## 🚀 Quick Start

### For Online Installation
```powershell
pip install -r requirements.txt
python main.py
```

### For Offline Installation (VM/Air-gapped)
See [OFFLINE_SETUP.md](OFFLINE_SETUP.md) for detailed instructions.

---

## 📁 Directory Structure

```
Video_Documentation_Project_Deploy/
├── main.py                        # CLI entry point
├── gui_web.py                     # Web GUI (Streamlit)
├── check_hardware.py              # Hardware verification
├── requirements.txt               # All dependencies
├── config/
│   └── settings.json              # Configuration
├── src/                           # Core processing modules
│   ├── documenter.py              # Main processor
│   ├── transcription.py           # Audio transcription
│   ├── ocr_utils.py               # Text extraction
│   └── ...
├── live_recorder/                 # Live recording module
│   ├── live_recorder_app.py       # Main recorder app
│   ├── recorder.py                # Recording logic
│   ├── realtime_transcription.py  # Live transcription
│   └── ...
├── inputs/                        # Place videos here
├── outputs/                       # Generated documents
└── logs/                          # Application logs
```

---

## ⚙️ Configuration

Edit `config/settings.json`:

```json
{
  "frame_interval_seconds": 60,
  "ocr_enabled": true,
  "ocr_languages": ["en"],
  "transcription": {
    "enabled": true,
    "engine": "whisper",
    "whisper_model": "base"
  }
}
```

---

## 🔧 Usage

### Process Videos (CLI)
```powershell
# Place videos in inputs/
python main.py
# Check outputs/
```

### Live Recorder
```powershell
run_live_recorder.bat
# Opens browser at http://localhost:8501
```

### Web GUI
```powershell
python gui_web.py
```

---

## 📊 System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| **OS** | Windows 10 | Windows 10/11 |
| **Python** | 3.10 | 3.10+ |
| **RAM** | 4 GB | 8+ GB |
| **Storage** | 2 GB | 10+ GB |
| **CPU** | 4 cores | 8+ cores (Intel preferred) |
| **GPU** | - | Intel integrated/discrete (for OpenVINO acceleration) |

### Intel GPU Acceleration (OpenVINO)

For best performance on Intel hardware:
- **Intel 6th Gen+** CPUs with integrated GPU
- **Intel Arc** discrete GPUs
- **Intel Data Center GPUs**

Run `python check_hardware.py` to verify GPU detection.

---

## 🆘 Troubleshooting

### "Module not found" error
```powershell
pip install -r requirements.txt
```

### Slow transcription
- Use smaller Whisper model: Change `"whisper_model": "tiny"` in settings.json

### FFmpeg not found
- Download FFmpeg and add to PATH

---

## 📝 License

For internal use only.
