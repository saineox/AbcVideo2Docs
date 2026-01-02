import streamlit as st
import os
import sys
import json
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Page config
st.set_page_config(
    page_title="Live Meeting Recorder",
    page_icon="🎥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Clean modern CSS - Facebook style
st.markdown("""
<style>
    /* Clean spacing */
    .main .block-container {
        padding-top: 1.5rem;
        max-width: 1200px;
    }
    
    /* Hide Streamlit branding */
    #MainMenu, footer {visibility: hidden;}
    
    /* Compact expanders */
    .streamlit-expanderHeader {
        background-color: #f0f2f5;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.75rem 1rem;
    }
    
    /* Control buttons */
    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
        padding: 0.6rem 1.5rem;
        transition: all 0.2s;
    }
    
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }
    
    /* Recording card */
    .recording-card {
        background: white;
        border: 1px solid #e4e6eb;
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        text-align: center;
    }
    
    /* Stats */
    .stat-row {
        display: flex;
        gap: 1rem;
        margin-bottom: 1rem;
    }
    
    .stat-card {
        flex: 1;
        background: #f0f2f5;
        border-radius: 8px;
        padding: 1rem;
        text-align: center;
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

def save_config(config):
    config_path = os.path.join(os.path.dirname(__file__), "config_live.json")
    try:
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=4)
        return True
    except:
        return False

def update_config_value(config, keys, value):
    current = config
    for key in keys[:-1]:
        if key not in current:
            current[key] = {}
        current = current[key]
    current[keys[-1]] = value

# Load config
config = load_config()

# Initialize recorder
if 'recorder' not in st.session_state:
    from recorder import LiveRecorder
    config_path = os.path.join(os.path.dirname(__file__), "config_live.json")
    st.session_state.recorder = LiveRecorder(config_path)

# Get status
status = st.session_state.recorder.get_status()

# Header
st.title("🎥 Live Meeting Recorder")
st.caption("Record meetings with smart screenshots and live transcription")
st.markdown("---")

# Main layout: Recording on LEFT, Settings on RIGHT
col_recording, col_settings = st.columns([2, 1.2])

# LEFT COLUMN: Recording Controls & Live Activity
with col_recording:
    # Stats cards
    st.markdown('<div class="stat-row">', unsafe_allow_html=True)
    
    stat_col1, stat_col2, stat_col3 = st.columns(3)
    
    with stat_col1:
        st.markdown(f'''
        <div class="stat-card">
            <div style="font-size: 0.8rem; color: #65676b;">Duration</div>
            <div style="font-size: 1.5rem; font-weight: 700; margin-top: 0.3rem;">
                {str(timedelta(seconds=int(status["duration"])))}
            </div>
        </div>
        ''', unsafe_allow_html=True)
    
    with stat_col2:
        st.markdown(f'''
        <div class="stat-card">
            <div style="font-size: 0.8rem; color: #65676b;">Screenshots</div>
            <div style="font-size: 1.5rem; font-weight: 700; margin-top: 0.3rem;">
                {status.get("screenshot_count", 0)}
            </div>
        </div>
        ''', unsafe_allow_html=True)
    
    with stat_col3:
        state_emoji = "🔴" if status["recording"] else "⚪"
        state_text = "Recording" if status["recording"] else "Ready"
        st.markdown(f'''
        <div class="stat-card">
            <div style="font-size: 0.8rem; color: #65676b;">Status</div>
            <div style="font-size: 1.5rem; font-weight: 700; margin-top: 0.3rem;">
                {state_emoji} {state_text}
            </div>
        </div>
        ''', unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown("")
    
    # Recording card
    st.markdown('<div class="recording-card">', unsafe_allow_html=True)
    
    if status["recording"]:
        st.markdown("## 🔴 Recording in Progress")
        st.markdown(f"**{str(timedelta(seconds=int(status['duration'])))}**")
    else:
        st.markdown("## ⚪ Ready to Record")
        st.markdown("Click START to begin")
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown("")
    
    # Control buttons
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
                if result:
                    st.session_state.recording_result = result
                st.rerun()
        else:
            st.button("⏹️ STOP", disabled=True, use_container_width=True)
    
    with btn4:
        if st.button("🔄 REFRESH", use_container_width=True):
            st.rerun()
    
    # Live Activity Section
    st.markdown("---")
    st.markdown("### 📊 Live Activity")
    
    # Live transcript
    if status["recording"]:
        transcript = getattr(st.session_state, 'live_transcript', '')
        if transcript:
            st.text_area("📝 Transcript", transcript, height=200)
        else:
            st.info("🎤 Listening... Start speaking")
    else:
        st.info("💤 No active recording")

# RIGHT COLUMN: All Settings (Collapsible)
with col_settings:
    st.markdown("### ⚙️ Settings")
    
    # Screen Capture Settings
    with st.expander("🖥️ Screen Capture", expanded=True):
        capture_mode = st.radio(
            "Mode",
            ["Full Screen", "Select Window"],
            horizontal=True
        )
        
        if capture_mode == "Select Window":
            try:
                from window_selector import get_available_windows
                windows = get_available_windows()
                if windows:
                    selected = st.selectbox("Window", windows)
                    st.session_state.selected_window = selected
                    st.success(f"📺 {selected}")
            except:
                st.warning("Install pywin32")
        
        fps = st.slider("FPS", 5, 30, 10, help="Frame rate")
    
    # Screenshot Settings
    with st.expander("📸 Screenshot Mode", expanded=True):
        shot_mode = st.radio(
            "Capture Type",
            ["🧠 Smart", "⏱️ Interval", "🔄 Both"],
            horizontal=True
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            if shot_mode in ["🧠 Smart", "🔄 Both"]:
                sensitivity = st.slider("Sensitivity", 1, 20, 5)
                st.session_state.smart_sensitivity = sensitivity
        
        with col2:
            if shot_mode in ["⏱️ Interval", "🔄 Both"]:
                interval = st.slider("Interval (s)", 5, 60, 30)
                st.session_state.interval_seconds = interval
    
    # Transcription Settings
    with st.expander("📡 Live Transcription", expanded=True):
        trans_enabled = st.checkbox("Enable", value=True)
        
        if trans_enabled:
            trans_mode = st.selectbox(
                "Mode",
                ["Buffered (Recommended)", "Real-time", "Offline"]
            )
            st.info("🎤 Speak clearly for best results")
    
    # Output Settings
    with st.expander("📄 Output Format", expanded=True):
        output_format = st.selectbox(
            "Format",
            ["DOCX (Word)", "PDF", "HTML", "Markdown"]
        )
        
        format_map = {"DOCX (Word)": "docx", "PDF": "pdf", "HTML": "html", "Markdown": "markdown"}
        selected_fmt = format_map[output_format]
        st.session_state.output_format = selected_fmt
        
        # Show size estimate
        sizes = {"docx": "~500 KB", "pdf": "~150 KB", "html": "~50 KB", "markdown": "~25 KB"}
        st.caption(f"Estimated size: {sizes.get(selected_fmt, 'Unknown')}")
    
    # Quick Actions
    with st.expander("📁 File Management", expanded=False):
        col_a, col_b = st.columns(2)
        
        with col_a:
            if st.button("📂 Recordings", use_container_width=True):
                rec_dir = os.path.join(os.path.dirname(__file__), "recordings")
                if os.path.exists(rec_dir):
                    os.startfile(rec_dir)
        
        with col_b:
            if st.button("📄 Documents", use_container_width=True):
                doc_dir = os.path.join(os.path.dirname(__file__), "..", "outputs")
                if os.path.exists(doc_dir):
                    os.startfile(doc_dir)
        
        # Recent recordings with process button
        st.markdown("---")
        st.markdown("**Recent Recordings:**")
        
        rec_dir = os.path.join(os.path.dirname(__file__), "recordings")
        if os.path.exists(rec_dir):
            recordings = [f for f in os.listdir(rec_dir) if f.endswith('.mp4')]
            
            if recordings:
                # Show last 3 recordings
                for rec in sorted(recordings, reverse=True)[:3]:
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.caption(rec[:30] + "..." if len(rec) > 30 else rec)
                    with col2:
                        if st.button("🚀", key=f"proc_{rec}", help="Process to document"):
                            # Process the recording
                            import subprocess
                            rec_path = os.path.join(rec_dir, rec)
                            try:
                                # Call the main processor
                                result = subprocess.run(
                                    ["python", "gui_web.py", "--file", rec_path],
                                    capture_output=True,
                                    text=True,
                                    cwd=os.path.dirname(os.path.dirname(__file__))
                                )
                                if result.returncode == 0:
                                    st.success("✅ Processed!")
                                else:
                                    st.error("❌ Processing failed")
                            except Exception as e:
                                st.error(f"Error: {e}")
            else:
                st.caption("No recordings yet")
        else:
            st.caption("Recordings folder not found")

# Footer
st.markdown("---")
st.caption("💡 All settings auto-save to config file")
