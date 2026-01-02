# Quick Start Guide

## 🚀 5-Minute Setup

### Online Installation (Internet Available)

```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run hardware check
python check_hardware.py

# 3. Start application
python main.py
```

---

### Offline Installation (No Internet)

**On machine WITH internet:**
```powershell
download_all_dependencies.bat
```

**Copy entire folder to target machine**

**On offline machine:**
```powershell
install_offline.bat
```

---

## 🎮 Running the Application

| Mode | Command | Description |
|------|---------|-------------|
| **Live Recorder** | `run_live_recorder.bat` | Screen + audio recording |
| **CLI** | `python main.py` | Process videos in `inputs/` |
| **Web GUI** | `python gui_web.py` | Browser-based interface |

---

## 📁 Where to Put Videos

```
inputs/
├── TrainingVideo1.mp4
├── TrainingVideo2.mp4
└── ...
```

---

## 📄 Where to Find Output

```
outputs/
├── TrainingVideo1.docx
├── TrainingVideo2.docx
└── ...
```

---

## ⚙️ Quick Configuration

Edit `config/settings.json`:

| Setting | Default | Description |
|---------|---------|-------------|
| `frame_interval_seconds` | 60 | Screenshot every N seconds |
| `ocr_languages` | ["en"] | Add "hi", "mr" for Hindi/Marathi |
| `whisper_model` | "base" | tiny/base/small/medium/large |

---

**Ready to go! 🎉**
