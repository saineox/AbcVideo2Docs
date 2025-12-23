# Video Documentation Project - Deployment Package

## 📦 Quick Start

This is a portable deployment package for the Video Documentation Project. Follow these steps to set it up on a new computer.

## 🔧 Prerequisites

- **Python 3.8 or higher**
- **Windows/Linux/macOS** (tested on Windows)
- **Hardware**: CPU with AVX support recommended for optimal performance

## 🚀 Installation Steps

### Step 1: Extract Package
Extract this entire folder to your desired location.

### Step 2: Install Python Dependencies

Open a terminal/command prompt in this directory and run:

**Windows (PowerShell):**
```powershell
pip install -r requirements.txt
```

**Linux/macOS:**
```bash
pip3 install -r requirements.txt
```

### Step 3: Verify Installation

```bash
python check_hardware.py
```

This will check if your GPU supports hardware acceleration and verify EasyOCR installation.

### Step 4: Configure Settings

Edit `config/settings.json` to customize:
- Frame capture interval (default: 60 seconds)
- OCR languages (default: English)
- Hardware acceleration settings
- Snapshot management options

### Step 5: Add Input Videos

Place your video files in the `inputs/` folder. Supported formats:
- MP4, AVI, MOV, MKV, TS

### Step 6: Run Documentation

```bash
python main.py
```

The tool will:
1. Process all videos in `inputs/`
2. Extract screenshots every 60 seconds (configurable)
3. Perform OCR on screenshots to extract terminal/code text
4. Transcribe audio using Whisper or Google API
5. Generate DOCX files in `outputs/`

## 📋 Features

### ✅ Core Features
- **Screenshot Capture**: Automatic frame extraction at configurable intervals
- **OCR Text Extraction**: Extract text from terminal/code regions
- **Audio Transcription**: Multi-language support (English, Hindi, Marathi)
- **Command Detection**: Automatically detect DevOps commands
- **Document Generation**: Professional DOCX output

### 🆕 Snapshot Management (NEW!)
- **State Tracking**: Track screen content between snapshots
- **Screen Clearing Detection**: Detect when terminal was cleared
- **Change Comparison**: See what changed between snapshots
- **Previous State Preservation**: Never lose terminal output

## 📁 Directory Structure

```
Video_Documentation_Deployment/
├── main.py                    # Main entry point
├── requirements.txt           # Python dependencies
├── config/
│   └── settings.json         # Configuration file
├── src/
│   ├── documenter.py         # Core processing logic
│   ├── ocr_utils.py          # OCR handling
│   ├── transcription.py      # Audio transcription
│   ├── snapshot_manager.py   # NEW: Snapshot state management
│   └── ...                   # Other utility modules
├── inputs/                    # Place video files here
├── outputs/                   # Generated DOCX files
└── logs/                      # Application logs
```

## ⚙️ Configuration

### Basic Settings

Edit `config/settings.json`:

```json
{
  "frame_interval_seconds": 60,     // Screenshot interval
  "max_workers": 4,                 // Parallel processing
  "hardware_acceleration": "auto",  // GPU acceleration
  "ocr_enabled": true,              // Enable OCR
  "ocr_languages": ["en"]           // OCR languages
}
```

### Snapshot Management

```json
{
  "snapshot_management": {
    "enabled": true,                // Enable snapshot tracking
    "detect_screen_clearing": true, // Detect terminal clearing
    "snapshot_comparison": true,    // Show changes between snapshots
    "max_snapshot_history": 3,      // Keep last N snapshots
    "clearing_threshold": 0.8       // Sensitivity (0.0-1.0)
  }
}
```

## 🔍 Troubleshooting

### Issue: ImportError for EasyOCR
**Solution:** Install EasyOCR manually:
```bash
pip install easyocr
```

### Issue: Slow Processing
**Solution:** 
1. Enable hardware acceleration in `settings.json`
2. Reduce `max_workers` if CPU is overloaded
3. Increase `frame_interval_seconds` to capture fewer frames

### Issue: No Audio Transcription
**Solution:**
1. Install Whisper: `pip install openai-whisper`
2. Or use Google API (requires internet)

### Issue: OCR Missing Text
**Solution:**
1. Enable selective OCR: `"selective_ocr": {"enabled": true}`
2. Add more languages: `"ocr_languages": ["en", "hi", "mr"]`

## 📊 Output Format

Generated DOCX files include:

**For each segment:**
- Screenshot image
- Snapshot Metadata (NEW!)
  - Change summary
  - Screen clearing detection
  - Previous state reference
- OCR Text (terminal/code content)
- Detected Commands (highlighted)
- Audio Transcription

**Summary Sections:**
- Executive Summary (duration, segments, commands)
- Command Reference Index

## 🏷️ Version Information

- **Version**: 2.0
- **Release**: December 2023
- **Features**: Snapshot Management, Selective OCR, Multi-language Support

## 📝 License

This tool is for internal use. Refer to your organization's software usage policy.

## 🆘 Support

For issues or questions:
1. Check the logs in `logs/app.log`
2. Review `LANGUAGE_SUPPORT.md` for language setup
3. Verify dependencies with `pip list`

## 🎯 Quick Example

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Add a video to inputs/
copy "C:\path\to\training_video.mp4" inputs\

# 3. Run processing
python main.py

# 4. Check output
# File will be in: outputs/training_video.docx
```

---

**Ready to use!** Place your videos in `inputs/` and run `python main.py`.
