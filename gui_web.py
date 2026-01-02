"""
Web GUI for Video Documentation Project using Streamlit
"""

import streamlit as st
import os
import json
import subprocess
import threading
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="Video Documentation Project",
    page_icon="🎬",
    layout="wide"
)

def load_settings():
    """Load settings from JSON file"""
    settings_path = "config/settings.json"
    if os.path.exists(settings_path):
        with open(settings_path, 'r') as f:
            return json.load(f)
    return {}

def save_settings(settings):
    """Save settings to JSON file"""
    settings_path = "config/settings.json"
    with open(settings_path, 'w') as f:
        json.dump(settings, f, indent=4)

def count_videos(input_dir):
    """Count video files in input directory"""
    extensions = ['.mp4', '.avi', '.mov', '.mkv', '.ts']
    count = 0
    for ext in extensions:
        count += len(list(Path(input_dir).glob(f'**/*{ext}')))
    return count

# Header
st.title("🎬 Video Documentation Project")
st.markdown("---")

# Sidebar for settings
with st.sidebar:
    st.header("⚙️ Settings")
    
    # Load current settings
    settings = load_settings()
    
    # Whisper model
    model_options = ["tiny", "base", "small", "medium", "large-v3"]
    current_model = settings.get("transcription", {}).get("whisper_model", "base")
    model = st.selectbox(
        "Whisper Model",
        model_options,
        index=model_options.index(current_model) if current_model in model_options else 1
    )
    
    # Transcription settings
    st.subheader("🎙️ Transcription")
    enable_transcription = st.checkbox(
        "Enable Transcription",
        value=settings.get("transcription", {}).get("enabled", True)
    )
    
    task_mode = st.radio(
        "Mode",
        ["transcribe", "translate"],
        index=0 if settings.get("transcription", {}).get("task", "transcribe") == "transcribe" else 1,
        help="Transcribe: Keep original language | Translate: Convert to English"
    )
    
    enable_diarization = st.checkbox(
        "Speaker Diarization",
        value=settings.get("transcription", {}).get("speaker_diarization", {}).get("enabled", False)
    )
    
    # OCR settings
    st.subheader("📝 OCR")
    enable_ocr = st.checkbox(
        "Enable OCR",
        value=settings.get("ocr_enabled", True)
    )
    
    # Performance
    st.subheader("⚡ Performance")
    max_workers = st.slider(
        "Parallel Workers",
        min_value=1,
        max_value=8,
        value=settings.get("max_workers", 6)
    )
    
    # Save button
    if st.button("💾 Save Settings"):
        # Update settings
        if "transcription" not in settings:
            settings["transcription"] = {}
        if "speaker_diarization" not in settings["transcription"]:
            settings["transcription"]["speaker_diarization"] = {}
        
        settings["transcription"]["enabled"] = enable_transcription
        settings["transcription"]["whisper_model"] = model
        settings["transcription"]["task"] = task_mode
        settings["transcription"]["speaker_diarization"]["enabled"] = enable_diarization
        settings["ocr_enabled"] = enable_ocr
        settings["max_workers"] = max_workers
        
        save_settings(settings)
        st.success("✅ Settings saved!")

# Main content
col1, col2 = st.columns([2, 1])

with col1:
    st.header("📁 Input/Output")
    
    # Display folders
    input_dir = settings.get("input_directory", "inputs")
    output_dir = settings.get("output_directory", "outputs")
    
    st.info(f"📥 Input: `{input_dir}`")
    st.info(f"📤 Output: `{output_dir}`")
    
    # Count videos
    video_count = count_videos(input_dir)
    st.metric("Videos Found", video_count)

with col2:
    st.header("🚀 Actions")
    
    if st.button("▶️ Start Processing", type="primary", use_container_width=True):
        st.info("🔄 Processing started...")
        st.info("💡 Check terminal/logs for progress")
        # Run in background
        subprocess.Popen(["python", "main.py"])
    
    if st.button("📂 Open Outputs", use_container_width=True):
        output_path = os.path.abspath(output_dir)
        if os.path.exists(output_path):
            os.startfile(output_path)
        else:
            st.warning("Output folder doesn't exist yet")

# Information section
st.markdown("---")
st.header("📊 Current Configuration")

config_col1, config_col2, config_col3 = st.columns(3)

with config_col1:
    st.subheader("🎙️ Transcription")
    st.write(f"**Model**: {settings.get('transcription', {}).get('whisper_model', 'base')}")
    st.write(f"**Mode**: {settings.get('transcription', {}).get('task', 'transcribe')}")
    st.write(f"**Diarization**: {'✅' if settings.get('transcription', {}).get('speaker_diarization', {}).get('enabled', False) else '❌'}")

with config_col2:
    st.subheader("📝 OCR")
    st.write(f"**Enabled**: {'✅' if settings.get('ocr_enabled', True) else '❌'}")
    st.write(f"**Languages**: {', '.join(settings.get('ocr_languages', ['en']))}")

with config_col3:
    st.subheader("⚡ Performance")
    st.write(f"**Workers**: {settings.get('max_workers', 6)}")
    st.write(f"**HW Accel**: {settings.get('hardware_acceleration', 'auto')}")

# Footer
st.markdown("---")
st.markdown("""
### 💡 Quick Guide

**CLI Mode (Terminal)**:
```bash
python main.py
```

**Docker Container**:
```bash
docker-compose run --rm video-doc-cli
```

**This Web Interface**:
- Adjust settings in the sidebar
- Save settings to persist changes
- Click "Start Processing" to begin
- Monitor progress in terminal/logs
""")
