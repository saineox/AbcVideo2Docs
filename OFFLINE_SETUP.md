# Offline Installation Guide

## 🎯 Overview

This guide explains how to install the Video Documentation Project on a machine **without internet access**.

**Two-Step Process:**
1. **Download** packages on a machine WITH internet
2. **Install** packages on the offline machine

---

## ✅ Prerequisites

### Both Machines Need:
- Windows 10/11
- Python 3.10 or higher
- FFmpeg installed

---

## 📥 Step 1: Download (Online Machine)

### 1.1 Run Download Script

```powershell
download_all_dependencies.bat
```

This downloads:
- 📦 All pip packages (~800 MB)
- 🔤 EasyOCR models (~200 MB)
- 🎤 Whisper models (~150 MB - 3 GB, you choose)

### 1.2 What Gets Created

```
Video_Documentation_Project_Deploy/
├── offline_packages/          # Pip packages
├── offline_ocr_models/        # EasyOCR models
└── offline_whisper_models/    # Whisper models
```

---

## 💾 Step 2: Transfer to Offline Machine

Copy the **entire** `Video_Documentation_Project_Deploy` folder to:
- USB drive
- Network share
- Any transfer method

**Include:**
✅ All source files  
✅ `offline_packages/` folder  
✅ `offline_ocr_models/` folder  
✅ `offline_whisper_models/` folder  

---

## 🔧 Step 3: Install on Offline Machine

### 3.1 Run Installation

```powershell
install_offline.bat
```

This will:
1. Install all pip packages from `offline_packages/`
2. Copy OCR models to `%USERPROFILE%\.EasyOCR\`
3. Copy Whisper models to `%USERPROFILE%\.cache\huggingface\`
4. Verify installation

### 3.2 Manual Installation (if needed)

```powershell
# Pip packages
pip install --no-index --find-links=offline_packages -r requirements.txt

# OCR models
xcopy /E /I "offline_ocr_models\*" "%USERPROFILE%\.EasyOCR\"

# Whisper models
xcopy /E /I "offline_whisper_models\*" "%USERPROFILE%\.cache\huggingface\"
```

---

## 🚀 Step 4: Launch Application

### Option 1: Live Recorder
```powershell
run_live_recorder.bat
```

### Option 2: CLI Processing
```powershell
python main.py
```

### Option 3: Web GUI
```powershell
python gui_web.py
```

---

## 📊 Disk Space Requirements

| Phase | Space Needed |
|-------|--------------|
| **Download** | ~1.5 - 4 GB |
| **Installation** | ~1.5 GB |
| **Runtime** | ~10 GB (for recordings) |

---

## 🎤 Whisper Model Sizes

| Model | Size | Accuracy | Speed |
|-------|------|----------|-------|
| `tiny` | 75 MB | Good | Fastest |
| `base` | 150 MB | Better ⭐ | Fast |
| `small` | 500 MB | Very Good | Medium |
| `medium` | 1.5 GB | Excellent | Slow |
| `large` | 3 GB | Best | Slowest |

**Recommendation:** Use `base` for most cases

---

## 🔤 OCR Language Support

| Language | Code | Model Size |
|----------|------|------------|
| English | `en` | ~100 MB |
| Hindi | `hi` | ~100 MB |
| Marathi | `mr` | ~100 MB |

---

## 🐛 Troubleshooting

### "Package not found" errors
```powershell
# Re-download specific package (online machine)
pip download <package-name> -d offline_packages
```

### "Python not found"
- Install Python 3.10+
- Add Python to PATH during installation

### "FFmpeg not found"
1. Download from: https://ffmpeg.org/download.html
2. Extract to `C:\ffmpeg\`
3. Add `C:\ffmpeg\bin` to PATH

### Models not loading
```powershell
# Verify model locations
dir "%USERPROFILE%\.EasyOCR\model\"
dir "%USERPROFILE%\.cache\huggingface\hub\"
```

---

## ✅ Complete Checklist

- [ ] Python 3.10+ installed on both machines
- [ ] FFmpeg installed on target machine
- [ ] Downloaded all packages with `download_all_dependencies.bat`
- [ ] Copied entire folder to offline machine
- [ ] Installed with `install_offline.bat`
- [ ] Tested with `python check_hardware.py`
- [ ] Launched application successfully

---

**Ready for offline deployment!** 🚀
