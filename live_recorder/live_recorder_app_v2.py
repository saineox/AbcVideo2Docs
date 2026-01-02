import streamlit as st
import os
import sys
import json
import time
from datetime import datetime, timedelta
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Must be first Streamlit command
st.set_page_config(
    page_title="Live Meeting Recorder",
    page_icon="🎥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for modern aesthetic
st.markdown("""
<style>
    /* Modern color scheme */
    :root {
        --primary-color: #4A90E2;
        --success-color: #4CAF50;
        --danger-color: #FF5252;
        --bg-light: #F5F7FA;
    }
    
    /* Compact header */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 1rem;
        max-width: 100%;
    }
    
    /* Recording zone styling */
    .recording-zone {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 20px;
        padding: 3rem;
        text-align: center;
        box-shadow: 0 10px 40px rgba(0,0,0,0.1);
    }
    
    .recording-active {
        background: linear-gradient(135deg, #FF5252 0%, #FF1744 100%);
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.8; }
    }
    
    /* Stat cards */
    .stat-card {
        background: white;
        border-radius: 12px;
        padding: 1rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
        margin-bottom: 0.5rem;
    }
    
    /* Compact settings */
    .settings-compact {
        background: white;
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    }
    
    /* Button styling */
    .stButton > button {
        border-radius: 25px;
        font-weight: 600;
        padding: 0.75rem 2rem;
        border: none;
        transition: all 0.3s;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    
    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Compact spacing */
    .element-container {
        margin-bottom: 0.5rem;
    }
    
    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    
    .stTabs [data-baseweb="tab"] {
        padding: 12px 24px;
        border-radius: 10px 10px 0 0;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

def load_config():
    """Load configuration"""
    config_path = os.path.join(os.path.dirname(__file__), "config_live.json")
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except:
        return {}

def save_config(config):
    """Save configuration"""
    config_path = os.path.join(os.path.dirname(__file__), "config_live.json")
    try:
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=4)
        return True
    except:
        return False

def update_config_value(config, keys, value):
    """Update nested config value"""
    current = config
    for key in keys[:-1]:
        if key not in current:
            current[key] = {}
        current = current[key]
    current[keys[-1]] = value

# Load config
config = load_config()

# Initialize recorder in session state
if 'recorder' not in st.session_state:
    from recorder import LiveRecorder
    config_path = os.path.join(os.path.dirname(__file__), "config_live.json")
    st.session_state.recorder = LiveRecorder(config_path)

# Header
st.title("🎥 Live Meeting Recorder")
st.caption("Professional recording with live transcription & smart screenshots")
st.markdown("---")

# Main tabs
tab1, tab2, tab3 = st.tabs(["📹 Record", "📁 Files", "⚙️ Settings"])

with tab1:
    # 3-column layout
    col_left, col_center, col_right = st.columns([1, 1.5, 1])
    
    # LEFT: Quick Setup
    with col_left:
        st.markdown("### ⚡ Quick Setup")
        
        with st.container():
            st.markdown('<div class="settings-compact">', unsafe_allow_html=True)
            
            # Screen mode
            screen_mode = st.radio(
                "🖥️ Screen",
                ["Full Screen", "Window"],
                horizontal=True,
                label_visibility="collapsed"
            )
            
            # Window selection
            if screen_mode == "Window":
                try:
                    from window_selector import get_available_windows
                    windows = get_available_windows()
                    if windows:
                        selected = st.selectbox("Select Window", windows, label_visibility="collapsed")
                        st.session_state.selected_window = selected
                except:
                    st.caption("⚠️ Install pywin32")
            
            st.markdown("---")
            
            # Screenshot mode
            shot_mode = st.radio(
                "📸 Screenshots",
                ["Smart", "Interval", "Both"],
                horizontal=True,
                label_visibility="collapsed"
            )
            
            if shot_mode in ["Smart", "Both"]:
                sensitivity = st.slider("Sensitivity", 1, 20, 5, label_visibility="collapsed")
                st.session_state.smart_sensitivity = sensitivity
            
            st.markdown("---")
            
            # Transcription toggle
            transcribe = st.checkbox("📡 Live Transcription", value=True)
            
            if transcribe:
                mode = st.select_slider(
                    "Mode",
                    options=["Full", "Buffered", "Hybrid"],
                    value="Buffered",
                    label_visibility="collapsed"
                )
            
            st.markdown("---")
            
            # Output format
            format_choice = st.selectbox(
                "📄 Format",
                ["DOCX", "PDF", "HTML", "Markdown"],
                label_visibility="collapsed"
            )
            
            st.markdown('</div>', unsafe_allow_html=True)
    
    # CENTER: Recording Zone
    with col_center:
        status = st.session_state.recorder.get_status()
        
        # Recording zone with dynamic styling
        zone_class = "recording-active" if status["recording"] else "recording-zone"
        
        st.markdown(f'<div class="{zone_class}">', unsafe_allow_html=True)
        
        # Status indicator
        if status["recording"]:
            st.markdown("# 🔴 RECORDING")
            duration = int(status["duration"])
            st.markdown(f"## {str(timedelta(seconds=duration))}")
        else:
            st.markdown("# ⚪ READY")
            st.markdown("## Press to start")
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Control buttons
        st.markdown("")
        
        btn_col1, btn_col2, btn_col3 = st.columns(3)
        
        with btn_col1:
            if not status["recording"]:
                if st.button("▶️ START", type="primary", use_container_width=True):
                    window = st.session_state.get('selected_window', None)
                    st.session_state.recorder.start_recording(window_title=window)
                    st.rerun()
            else:
                st.button("▶️ START", disabled=True, use_container_width=True)
        
        with btn_col2:
            if status["recording"]:
                label = "⏸️ PAUSE" if not status["paused"] else "▶️ RESUME"
                if st.button(label, use_container_width=True):
                    st.session_state.recorder.pause_recording()
                    st.rerun()
            else:
                st.button("⏸️ PAUSE", disabled=True, use_container_width=True)
        
        with btn_col3:
            if status["recording"]:
                if st.button("⏹️ STOP", use_container_width=True):
                    result = st.session_state.recorder.stop_recording()
                    if result:
                        st.session_state.recording_result = result
                    st.rerun()
            else:
                st.button("⏹️ STOP", disabled=True, use_container_width=True)
    
    # RIGHT: Live Activity
    with col_right:
        st.markdown("### 📊 Live Activity")
        
        # Stats cards
        st.markdown('<div class="stat-card">', unsafe_allow_html=True)
        st.metric("⏱️ Duration", str(timedelta(seconds=int(status["duration"]))))
        st.markdown('</div>', unsafe_allow_html=True)
        
        st.markdown('<div class="stat-card">', unsafe_allow_html=True)
        st.metric("📸 Screenshots", status.get('screenshot_count', 0))
        st.markdown('</div>', unsafe_allow_html=True)
        
        st.markdown('<div class="stat-card">', unsafe_allow_html=True)
        audio_status = "✅ Active" if status.get("audio", False) else "⏹️ Stopped"
        st.metric("🎙️ Audio", audio_status)
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Live transcript
        if status["recording"] and transcribe:
            st.markdown("---")
            st.markdown("**📝 Live Transcript**")
            
            transcript = getattr(st.session_state, 'live_transcript', '')
            if transcript:
                st.text_area("", transcript, height=150, label_visibility="collapsed")
            else:
                st.caption("Waiting for speech...")

with tab2:
    st.markdown("### 📁 Your Files")
    
    file_tab1, file_tab2 = st.tabs(["📹 Recordings", "📄 Documents"])
    
    with file_tab1:
        recordings_dir = os.path.join(os.path.dirname(__file__), "recordings")
        if os.path.exists(recordings_dir):
            recordings = [f for f in os.listdir(recordings_dir) if f.endswith('.mp4')]
            
            if recordings:
                for recording in sorted(recordings, reverse=True)[:10]:
                    col1, col2, col3 = st.columns([3, 1, 1])
                    
                    with col1:
                        st.markdown(f"**{recording}**")
                    
                    with col2:
                        if st.button("▶️", key=f"play_{recording}"):
                            os.startfile(os.path.join(recordings_dir, recording))
                    
                    with col3:
                        if st.button("🚀", key=f"proc_{recording}"):
                            st.info("Processing...")
            else:
                st.info("No recordings yet")

with tab3:
    st.markdown("### ⚙️ Advanced Settings")
    
    with st.expander("🖥️ Screen Capture", expanded=False):
        st.slider("FPS", 5, 30, 10)
        st.selectbox("Quality", ["Low", "Medium", "High"])
    
    with st.expander("🎙️ Audio Settings", expanded=False):
        st.checkbox("System Audio", value=True)
        st.checkbox("Microphone", value=True)
    
    with st.expander("📡 Transcription", expanded=False):
        st.selectbox("Whisper Model", ["tiny", "base", "small", "medium"])
        st.slider("Chunk Duration", 5, 30, 10)
    
    with st.expander("📸 Screenshots", expanded=False):
        st.slider("Interval", 5, 60, 30)
        st.slider("Smart Threshold", 1, 20, 5)

# Footer
st.markdown("---")
st.caption("💡 Tip: Use keyboard shortcuts for faster control")
