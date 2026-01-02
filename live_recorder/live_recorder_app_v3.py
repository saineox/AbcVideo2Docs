import streamlit as st
import os
import sys
import json
from datetime import timedelta

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Page config
st.set_page_config(
    page_title="Live Recorder",
    page_icon="🎥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Ultra-modern CSS
st.markdown("""
<style>
    /* Dark theme colors */
    :root {
        --primary: #2563eb;
        --bg-dark: #0f172a;
        --bg-card: #1e293b;
        --text: #f1f5f9;
        --accent: #10b981;
        --danger: #ef4444;
    }
    
    /* Global styles */
    .main {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        color: var(--text);
    }
    
    .main .block-container {
        padding: 2rem 3rem;
        max-width: 1400px;
    }
    
    /* Hide Streamlit UI */
    #MainMenu, footer, header {visibility: hidden;}
    
    /* Recording button - HUGE */
    .rec-button {
        background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
        border-radius: 50%;
        width: 200px;
        height: 200px;
        margin: 2rem auto;
        display: flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        box-shadow: 0 20px 60px rgba(239, 68, 68, 0.4);
        transition: all 0.3s;
    }
    
    .rec-button:hover {
        transform: scale(1.05);
        box-shadow: 0 30px 80px rgba(239, 68, 68, 0.6);
    }
    
    .rec-button.active {
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0%, 100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.7); }
        50% { box-shadow: 0 0 0 30px rgba(239, 68, 68, 0); }
    }
    
    /* Control buttons */
    div[data-testid="stButton"] > button {
        background: var(--bg-card);
        color: var(--text);
        border: 2px solid rgba(255,255,255,0.1);
        border-radius: 15px;
        padding: 1.5rem 2rem;
        font-size: 1.2rem;
        font-weight: 700;
        transition: all 0.3s;
    }
    
    div[data-testid="stButton"] > button:hover {
        background: var(--primary);
        border-color: var(--primary);
        transform: translateY(-3px);
        box-shadow: 0 10px 30px rgba(37, 99, 235, 0.3);
    }
    
    /* Stat cards */
    .stat-box {
        background: var(--bg-card);
        border-radius: 20px;
        padding: 2rem;
        text-align: center;
        border: 1px solid rgba(255,255,255,0.05);
    }
    
    .stat-value {
        font-size: 3rem;
        font-weight: 800;
        background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0.5rem 0;
    }
    
    .stat-label {
        font-size: 0.9rem;
        color: rgba(241, 245, 249, 0.6);
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    /* Settings sidebar */
    .settings-panel {
        background: var(--bg-card);
        border-radius: 20px;
        padding: 1.5rem;
        border: 1px solid rgba(255,255,255,0.05);
    }
    
    /* Radio buttons */
    div[role="radiogroup"] {
        background: rgba(255,255,255,0.03);
        border-radius: 10px;
        padding: 0.5rem;
    }
    
    /* Typography */
    h1 {
        background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.5rem !important;
        font-weight: 900 !important;
    }
    
    .subtitle {
        color: rgba(241, 245, 249, 0.7);
        font-size: 1.1rem;
    }
</style>
""", unsafe_allow_html=True)

# Helper functions
def load_config():
    config_path = os.path.join(os.path.dirname(__file__), "config_live.json")
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except:
        return {}

# Initialize
config = load_config()
if 'recorder' not in st.session_state:
    from recorder import LiveRecorder
    config_path = os.path.join(os.path.dirname(__file__), "config_live.json")
    st.session_state.recorder = LiveRecorder(config_path)

status = st.session_state.recorder.get_status()

# Header
st.title("🎥 LIVE RECORDER")
st.markdown('<p class="subtitle">Professional meeting recorder with AI transcription</p>', unsafe_allow_html=True)
st.markdown("---")

# Main layout: Sidebar settings + Center recording
col_sidebar, col_main = st.columns([1, 2.5])

# LEFT: Compact Settings
with col_sidebar:
    with st.container():
        st.markdown('<div class="settings-panel">', unsafe_allow_html=True)
        
        st.markdown("### ⚙️ Quick Settings")
        st.markdown("")
        
        # Screen capture
        capture_type = st.radio(
            "📺 Capture",
            ["🖥️ Full Screen", "🪟 Specific Window"],
            horizontal=False
        )
        
        if "Window" in capture_type:
            try:
                from window_selector import get_available_windows
                windows = get_available_windows()
                if windows:
                    win = st.selectbox("", windows, label_visibility="collapsed")
                    st.session_state.selected_window = win
            except:
                st.caption("⚠️ pywin32 needed")
        
        st.markdown("---")
        
        # Screenshots
        st.markdown("📸 **Screenshots**")
        shot = st.radio("", ["Smart", "Every 30s", "Both"], horizontal=True, label_visibility="collapsed")
        
        st.markdown("---")
        
        # Transcription
        st.markdown("📡 **Transcription**")
        trans = st.toggle("Enable", value=True)
        
        if trans:
            mode = st.selectbox("", ["Buffered", "Real-time", "Offline"], label_visibility="collapsed")
        
        st.markdown("---")
        
        # Output
        st.markdown("📄 **Output**")
        fmt = st.selectbox("", ["DOCX", "PDF", "Markdown"], label_visibility="collapsed")
        
        st.markdown('</div>', unsafe_allow_html=True)

# CENTER: Recording Zone
with col_main:
    # Stats row
    stat_col1, stat_col2, stat_col3 = st.columns(3)
    
    with stat_col1:
        st.markdown(f'''
        <div class="stat-box">
            <div class="stat-label">Duration</div>
            <div class="stat-value">{str(timedelta(seconds=int(status["duration"])))}</div>
        </div>
        ''', unsafe_allow_html=True)
    
    with stat_col2:
        st.markdown(f'''
        <div class="stat-box">
            <div class="stat-label">Screenshots</div>
            <div class="stat-value">{status.get("screenshot_count", 0)}</div>
        </div>
        ''', unsafe_allow_html=True)
    
    with stat_col3:
        state_text = "🔴 REC" if status["recording"] else "⚪ READY"
        st.markdown(f'''
        <div class="stat-box">
            <div class="stat-label">Status</div>
            <div class="stat-value">{state_text}</div>
        </div>
        ''', unsafe_allow_html=True)
    
    st.markdown("")
    st.markdown("")
    
    # Huge recording button
    if status["recording"]:
        st.markdown('<div class="rec-button active"><h1 style="color: white; margin: 0;">🔴</h1></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="rec-button"><h1 style="color: white; margin: 0;">⚪</h1></div>', unsafe_allow_html=True)
    
    st.markdown("")
    
    # Control buttons - LARGE
    btn1, btn2, btn3, btn4 = st.columns(4)
    
    with btn1:
        if not status["recording"]:
            if st.button("▶️ START", type="primary", use_container_width=True):
                window = st.session_state.get('selected_window', None)
                st.session_state.recorder.start_recording(window_title=window)
                st.rerun()
        else:
            st.button("▶️ START", disabled=True, use_container_width=True)
    
    with btn2:
        if status["recording"]:
            label = "⏸️ PAUSE" if not status.get("paused") else "▶️ RESUME"
            if st.button(label, use_container_width=True):
                st.session_state.recorder.pause_recording()
                st.rerun()
        else:
            st.button("⏸️ PAUSE", disabled=True, use_container_width=True)
    
    with btn3:
        if status["recording"]:
            if st.button("⏹️ STOP", use_container_width=True):
                result = st.session_state.recorder.stop_recording()
                st.rerun()
        else:
            st.button("⏹️ STOP", disabled=True, use_container_width=True)
    
    with btn4:
        if st.button("📁 FILES", use_container_width=True):
            recordings_dir = os.path.join(os.path.dirname(__file__), "recordings")
            if os.path.exists(recordings_dir):
                os.startfile(recordings_dir)
    
    # Live transcript area
    if status["recording"] and trans:
        st.markdown("")
        st.markdown("---")
        st.markdown("### 📝 Live Transcript")
        
        transcript = getattr(st.session_state, 'live_transcript', '')
        if transcript:
            st.text_area("", transcript, height=200, label_visibility="collapsed")
        else:
            st.info("🎤 Waiting for speech...")
