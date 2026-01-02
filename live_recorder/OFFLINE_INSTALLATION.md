# Live Meeting Recorder - Offline Installation Guide

## 📦 Offline Installation

This guide explains how to install and use the Live Meeting Recorder on machines **without internet access**.

---

## 🎯 Overview

**Two-Step Process:**
1. **Download** packages on a machine WITH internet
2. **Install** packages on offline machine

---

## ✅ Prerequisites

### **Both Machines Need:**
- Windows 10/11 (or Linux/Mac)
- Python 3.10 or higher
- FFmpeg installed

### **Machine WITH Internet:**
- Internet connection
- Git (optional, to clone repository)

---

## 📥 Step 1: Download Packages (Online Machine)

### **1.1 Get the Project**

```bash
# Option A: Clone repository
git clone <repository-url>
cd Video_Documentation_Project

# Option B: Download ZIP and extract
```

### **1.2 Run Download Script**

**Windows:**
```cmd
download_live_recorder_offline.bat
```

**Linux/Mac:**
```bash
python live_recorder/download_offline_packages.py
```

### **1.3 What Gets Downloaded**

The script downloads ~500 MB of packages:
- Python libraries (mss, sounddevice, opencv, etc.)
- Streamlit and dependencies
- Image processing libraries
- Model management tools

**Output folder:** `live_recorder_offline/`

---

## 💾 Step 2: Transfer to Offline Machine

Copy the **entire project folder** to offline machine:
- USB drive
- Network transfer
- CD/DVD

**Include:**
✅ All source files  
✅ `live_recorder_offline/` folder  
✅ Installation scripts  

---

## 🔧 Step 3: Install on Offline Machine

### **3.1 Run Installation**

**Windows:**
```cmd
install_live_recorder_offline.bat
```

**Linux/Mac:**
```bash
pip install --no-index --find-links=live_recorder_offline -r live_recorder/requirements_live.txt
pip install --no-index --find-links=live_recorder_offline -r requirements.txt
```

### **3.2 Verification**

```bash
# Test import
python -c "import streamlit, mss, sounddevice; print('✅ All dependencies installed')"
```

---

## 🚀 Step 4: Launch Application

**Windows:**
```cmd
run_live_recorder.bat
```

**Manual:**
```bash
cd Video_Documentation_Project
python -m streamlit run live_recorder/live_recorder_app.py
```

**Access:** Open browser at `http://localhost:8501`

---

## 🤖 Whisper Models (Optional)

### **Option A: Download Later (Requires Internet)**
- Use the UI model downloader when internet is available
- Models will be cached for future use

### **Option B: Pre-Download (Recommended)**

On machine WITH internet:

```python
from huggingface_hub import snapshot_download

# Download desired models
snapshot_download("Systran/faster-whisper-tiny")
snapshot_download("Systran/faster-whisper-base")
snapshot_download("Systran/faster-whisper-small")
```

Copy cached models to offline machine:
- **Windows:** `C:\Users\<username>\.cache\huggingface\hub\`
- **Linux/Mac:** `~/.cache/huggingface/hub/`

---

## 📋 Features Available Offline

### **✅ Works Offline:**
- Live screen recording
- Audio capture
- Smart screenshot detection
- Upload video processing
- Document generation
- File browser
- All UI features

### **❌ Requires Internet:**
- Downloading new Whisper models
- Software updates
- File transfer to remote servers

---

## 🔄 Update Process

### **To Update Software:**

1. Download new version on online machine
2. Run `download_live_recorder_offline.bat`
3. Transfer to offline machine
4. Run `install_live_recorder_offline.bat` again

---

## 🐛 Troubleshooting

### **"Package not found" errors:**
```bash
# Re-download packages
download_live_recorder_offline.bat
```

### **Import errors after installation:**
```bash
# Check Python version
python --version  # Should be 3.10+

# Reinstall specific package
pip install --no-index --find-links=live_recorder_offline <package-name>
```

### **FFmpeg not found:**
- Download FFmpeg from official site
- Extract to `C:\ffmpeg\`
- Add to PATH: `C:\ffmpeg\bin`

### **Permission denied:**
- Run Command Prompt as Administrator
- Or use `--user` flag: `pip install --user --no-index ...`

---

## 📊 Disk Space Requirements

### **Download Phase (Online Machine):**
- Packages: ~500 MB
- Temporary files: ~200 MB
- **Total:** ~700 MB

### **Installation (Offline Machine):**
- Python packages: ~500 MB
- Application files: ~50 MB
- **Total:** ~550 MB

### **Runtime:**
- Recordings: ~100 MB per 10 minutes
- Screenshots: ~50 MB per recording
- Documents: ~5 MB each
- Logs: ~10 MB
- **Recommended free space:** 10 GB+

---

## 📁 File Structure

```
Video_Documentation_Project/
├── live_recorder_offline/         ← Downloaded packages
│   ├── streamlit-1.28.0-py3...whl
│   ├── mss-9.0.1-py3-none-any.whl
│   └── ... (all packages)
├── live_recorder/
│   ├── live_recorder_app.py
│   ├── recorder.py
│   ├── requirements_live.txt
│   └── ...
├── download_live_recorder_offline.bat
├── install_live_recorder_offline.bat
└── run_live_recorder.bat
```

---

## ✅ Complete Offline Checklist

- [ ] Python 3.10+ installed
- [ ] FFmpeg installed  
- [ ] Downloaded packages with `download_live_recorder_offline.bat`
- [ ] Copied to offline machine
- [ ] Installed with `install_live_recorder_offline.bat`
- [ ] Tested launch with `run_live_recorder.bat`
- [ ] (Optional) Pre-downloaded Whisper models

---

## 💡 Best Practices

1. **Version Control:**
   - Keep download timestamp
   - Document Python version used
   - Track  Whisper models included

2. **Testing:**
   - Test on similar offline machine first
   - Verify all features work
   - Check logs for errors

3. **Documentation:**
   - Keep this guide with installation
   - Note any custom configurations
   - Document network paths (if applicable)

---

## 🆘 Support

**If installation fails:**
1. Check `logs/live_recorder_activity.log`
2. Verify Python version matches
3. Ensure FFmpeg is accessible
4. Try reinstalling individual packages

---

**Ready for offline deployment!** 🚀
