# 🎥 Video Documentation Project - Live Meeting Recorder

A professional-grade application for recording meetings with smart screenshots, live transcription, and automatic document generation.

## ✨ Features

### 📹 Live Recording
- **Full Screen / Window Recording** - Record entire screen or specific windows
- **Smart Screenshots** - AI-powered change detection captures meaningful moments
- **Interval Screenshots** - Configurable time-based capture
- **Live Transcription** - Real-time speech-to-text during recording

### 📄 Document Generation
- **DOCX Output** - Professional Word documents with embedded screenshots
- **PDF, HTML, Markdown** - Multiple format support
- **Synchronized Content** - Screenshots aligned with transcription timestamps

### ⚙️ Configuration
- **Collapsible Settings** - Facebook-style compact UI
- **Auto-save** - All settings persist automatically
- **Multiple Modes** - Buffered, Real-time, and Offline transcription

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- FFmpeg (for video processing)
- PyWin32 (for window capture on Windows)

### Installation

```bash
# Clone repository
git clone https://github.com/yourusername/Video_Documentation_Project.git
cd Video_Documentation_Project

# Install dependencies
pip install -r live_recorder/requirements_live.txt

# Run the application
streamlit run live_recorder/live_recorder_app_clean.py
```

### Docker Installation

```bash
# Build and run with Docker Compose
docker-compose up -d

# Access at http://localhost:8501
```

## 📁 Project Structure

```
Video_Documentation_Project/
├── live_recorder/              # Live recording module
│   ├── live_recorder_app_clean.py  # Main UI (production)
│   ├── recorder.py             # Recording engine
│   ├── realtime_transcription.py   # Live transcription
│   ├── window_selector.py      # Window capture
│   ├── smart_screenshot.py     # AI change detection
│   ├── config_live.json        # Configuration
│   └── requirements_live.txt   # Dependencies
│
├── src/                        # Processing modules
│   ├── documenter.py           # Document generator
│   ├── transcriber.py          # Audio transcription
│   └── image_utils.py          # Image processing
│
├── config/                     # Settings
│   └── settings.json           # Main configuration
│
├── docker-compose.yml          # Docker setup
├── Dockerfile                  # Container config
└── README.md                   # This file
```

## 🎛️ UI Layout

```
┌────────────────────────────────────────────────────┐
│              🎥 Live Meeting Recorder              │
├────────────────────────────┬───────────────────────┤
│     Recording Controls     │      Settings         │
│                            │                       │
│  📊 Duration | Screenshots │  🖥️ Screen Capture   │
│     00:05:23 |     12      │  📸 Screenshot Mode   │
│                            │  📡 Transcription     │
│  ┌──────────────────────┐  │  📄 Output Format     │
│  │   🔴 RECORDING       │  │  📁 File Management   │
│  │      00:05:23        │  │                       │
│  └──────────────────────┘  │                       │
│                            │                       │
│  [START] [PAUSE] [STOP]    │                       │
│                            │                       │
│  📊 Live Activity          │                       │
│  📝 Listening...           │                       │
└────────────────────────────┴───────────────────────┘
```

## ⚙️ Configuration Options

### Screenshot Modes
- **Smart** - Captures when screen content changes (AI-based)
- **Interval** - Captures at fixed time intervals
- **Both** - Combined approach for maximum coverage

### Transcription Modes
- **Buffered** - 30-second delay, balanced CPU usage (recommended)
- **Real-time** - 5-10 second delay, higher CPU
- **Offline** - Process at end, minimal CPU during recording

### Output Formats
- **DOCX** - Best quality, ~500 KB
- **PDF** - Portable, ~150 KB
- **HTML** - Web-friendly, ~50 KB
- **Markdown** - Minimal, ~25 KB

## 🔧 Troubleshooting

### FFmpeg Errors
- Ensure FFmpeg is installed and in PATH
- For corrupted videos: Recording wasn't properly finalized

### Audio Not Recording
- Check microphone permissions
- Verify audio device in settings

### Window Recording Issues
- Install: `pip install pywin32`
- Restart application after installation

## 📋 Requirements

```
streamlit>=1.20.0
opencv-python>=4.5.0
mss>=6.0.0
sounddevice>=0.4.0
soundfile>=0.10.0
numpy>=1.21.0
faster-whisper>=0.9.0
imagehash>=4.3.0
pywin32>=300;platform_system=="Windows"
python-docx>=0.8.11
```

## 🐳 Docker Support

### Build Image
```bash
docker build -t video-doc-live .
```

### Run Container
```bash
docker run -p 8501:8501 video-doc-live
```

### Docker Compose
```bash
docker-compose up -d
```

## 📄 License

MIT License - See LICENSE file for details.

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/NewFeature`)
3. Commit changes (`git commit -m 'Add NewFeature'`)
4. Push to branch (`git push origin feature/NewFeature`)
5. Open Pull Request

## 📧 Support

For issues or questions, please open a GitHub issue.
