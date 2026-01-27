"""
Live Meeting Recorder - Streamlit Web UI
Standalone module for recording meetings and generating documentation
"""

import streamlit as st
import os
import json
import time
import sys
import hashlib
from datetime import datetime, timedelta
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

try:
    from live_recorder.recorder import LiveRecorder
except ImportError:
    st.error("⚠️ Missing dependencies. Install with: `pip install -r live_recorder/requirements_live.txt`")
    st.stop()

# Page config
st.set_page_config(
    page_title="Live Meeting Recorder",
    page_icon="🎥",
    layout="wide"
)

# ========================================
# LOGIN AUTHENTICATION
# ========================================

# Login credentials (can be extended for multiple users)
VALID_USERS = {
    "admin": "cgi@123"
}

# Session cookie file for persistence
COOKIE_FILE = os.path.join(os.path.dirname(__file__), ".session_cookie")

def hash_password(password):
    """Hash password for comparison"""
    return hashlib.sha256(password.encode()).hexdigest()

def save_session_cookie(username):
    """Save session cookie to file for persistence"""
    try:
        session_data = {
            "username": username,
            "token": hash_password(username + str(datetime.now().date())),
            "expires": (datetime.now() + timedelta(days=7)).isoformat()
        }
        with open(COOKIE_FILE, 'w') as f:
            json.dump(session_data, f)
        return True
    except:
        return False

def load_session_cookie():
    """Load and validate session cookie"""
    try:
        if os.path.exists(COOKIE_FILE):
            with open(COOKIE_FILE, 'r') as f:
                session_data = json.load(f)
            
            # Check if session expired
            expires = datetime.fromisoformat(session_data.get("expires", "2000-01-01"))
            if datetime.now() < expires:
                return session_data.get("username")
        return None
    except:
        return None

def clear_session_cookie():
    """Clear session cookie on logout"""
    try:
        if os.path.exists(COOKIE_FILE):
            os.remove(COOKIE_FILE)
    except:
        pass

def check_login():
    """Check if user is logged in"""
    # First check session state
    if st.session_state.get("authenticated", False):
        return True
    
    # Then check saved cookie
    saved_username = load_session_cookie()
    if saved_username:
        st.session_state.authenticated = True
        st.session_state.username = saved_username
        return True
    
    return False

def show_login_page():
    """Display login page"""
    st.markdown("""
    <style>
    .login-container {
        max-width: 400px;
        margin: 50px auto;
        padding: 30px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 15px;
        box-shadow: 0 10px 40px rgba(0,0,0,0.3);
    }
    </style>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.markdown("---")
        st.markdown("## 🎥 Live Meeting Recorder")
        st.markdown("### 🔐 Login Required")
        st.markdown("---")
        
        with st.form("login_form"):
            username = st.text_input("👤 Username", placeholder="Enter username")
            password = st.text_input("🔑 Password", type="password", placeholder="Enter password")
            
            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                remember_me = st.checkbox("Remember me", value=True)
            
            submit = st.form_submit_button("🚀 Login", use_container_width=True)
            
            if submit:
                if username in VALID_USERS and VALID_USERS[username] == password:
                    st.session_state.authenticated = True
                    st.session_state.username = username
                    
                    if remember_me:
                        save_session_cookie(username)
                    
                    st.success("✅ Login successful!")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error("❌ Invalid username or password")
        
        st.markdown("---")
        st.caption("💡 Contact administrator for access")

# Check if user is logged in
if not check_login():
    show_login_page()
    st.stop()

def load_config():
    """Load configuration from config_live.json"""
    config_path = os.path.join(os.path.dirname(__file__), "config_live.json")
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        st.error(f"❌ Configuration file not found: {config_path}")
        return {}
    except json.JSONDecodeError:
        st.error(f"❌ Invalid JSON in configuration file")
        return {}

def save_config(config):
    """Save configuration to config_live.json"""
    config_path = os.path.join(os.path.dirname(__file__), "config_live.json")
    try:
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=4)
        return True
    except Exception as e:
        st.error(f"❌ Failed to save config: {e}")
        return False

def update_config_value(config, keys, value):
    """Update nested config value
    
    Args:
        config: Config dictionary
        keys: List of keys for nested access (e.g., ['processing', 'output_format'])
        value: New value to set
    """
    current = config
    for key in keys[:-1]:
        if key not in current:
            current[key] = {}
        current = current[key]
    current[keys[-1]] = value

# Load config
config_path = os.path.join(os.path.dirname(__file__), "config_live.json")
try:
    with open(config_path, 'r') as f:
        config = json.load(f)
except (FileNotFoundError, json.JSONDecodeError):
    config = {}

# Ensure 'modes' structure exists
if "modes" not in config:
    config["modes"] = {}

# Ensure 'live_recording' mode exists
if "live_recording" not in config["modes"]:
    config["modes"]["live_recording"] = {
        "transcription": {"engine": "glue", "enabled": True}, 
        "ocr": {"enabled": True},
        "smart_screenshots": {"enabled": True}
    }

# Ensure 'offline_processing' mode exists
if "offline_processing" not in config["modes"]:
    config["modes"]["offline_processing"] = {
        "transcription": {"engine": "whisper", "enabled": True},
        "ocr": {"enabled": True},
        "smart_screenshots": {"enabled": True}
    }


# Initialize session state
if 'recorder' not in st.session_state:
    st.session_state.recorder = LiveRecorder(config_path)
if 'recording_status' not in st.session_state:
    st.session_state.recording_status = {"recording": False, "paused": False, "duration": 0}

# Header with user info and logout
header_col1, header_col2 = st.columns([4, 1])

with header_col1:
    st.title("🎥 Live Meeting Recorder")

with header_col2:
    st.markdown(f"👤 **{st.session_state.get('username', 'User')}**")
    if st.button("🚪 Logout", key="logout_btn", use_container_width=True):
        clear_session_cookie()
        st.session_state.authenticated = False
        st.session_state.username = None
        st.rerun()

# ========== RECORDING BAR AT TOP ==========
status = st.session_state.recorder.get_status()

# Status row
col_status1, col_status2, col_status3, col_status4 = st.columns([1, 1, 1, 1])

with col_status1:
    status_icon = "🔴" if status["recording"] and not status["paused"] else "⏸️" if status["paused"] else "⏹️"
    status_text = "Recording" if status["recording"] and not status["paused"] else "Paused" if status["paused"] else "Ready"
    st.metric("Status", f"{status_icon} {status_text}")

with col_status2:
    duration = int(status["duration"])
    duration_str = str(timedelta(seconds=duration))
    st.metric("Duration", duration_str)

with col_status3:
    st.metric("Screenshots", status.get('screenshot_count', 0))

with col_status4:
    st.metric("Output", "recordings/" if status["recording"] else "N/A")

# Control buttons row
col_btn1, col_btn2, col_btn3, col_btn4 = st.columns(4)

with col_btn1:
    if not status["recording"]:
        if st.button("▶️ Start Recording", type="primary", use_container_width=True, key="top_start"):
            selected_window = None
            if hasattr(st.session_state, 'selected_window') and st.session_state.selected_window:
                selected_window = st.session_state.selected_window
            
            # Update recorder config with latest settings
            st.session_state.recorder.update_config(config)
            
            if st.session_state.recorder.start_recording(window_title=selected_window):
                st.success("✅ Recording started!")
                st.rerun()
            else:
                st.error("❌ Failed to start recording")
    else:
        st.button("▶️ Start Recording", disabled=True, use_container_width=True, key="top_start_disabled")

with col_btn2:
    if status["recording"]:
        if st.button("⏸️ Pause" if not status["paused"] else "▶️ Resume", use_container_width=True, key="top_pause"):
            st.session_state.recorder.pause_recording()
            st.rerun()
    else:
        st.button("⏸️ Pause", disabled=True, use_container_width=True, key="top_pause_disabled")

with col_btn3:
    if status["recording"]:
        if st.button("⏹️ Stop Recording", use_container_width=True, key="top_stop"):
            with st.spinner("🔴 Stopping recording..."):
                result = st.session_state.recorder.stop_recording()
            if result and result.get('combined'):
                st.success(f"✅ Recording saved: {os.path.basename(result['combined'])}")
                st.session_state.recording_result = result
                st.rerun()
    else:
        st.button("⏹️ Stop Recording", disabled=True, use_container_width=True, key="top_stop_disabled")

with col_btn4:
    recordings_dir = os.path.join(os.path.dirname(__file__), "recordings")
    if st.button("📂 Open Recordings", use_container_width=True, key="top_open"):
        if os.path.exists(recordings_dir):
            os.startfile(recordings_dir)
        else:
            st.warning("No recordings folder yet")

st.markdown("---")

# Load saved UI state from config
saved_ui_state = config.get("ui_state", {})

# Initialize ALL session state keys from saved config BEFORE widgets render
# This is critical - Streamlit uses session_state values if the key exists
if "proc_output_format" not in st.session_state:
    st.session_state.proc_output_format = saved_ui_state.get("proc_output_format", "DOCX (Word)")
if "proc_whisper_model" not in st.session_state:
    st.session_state.proc_whisper_model = saved_ui_state.get("proc_whisper_model", "base")
if "proc_screenshot_mode" not in st.session_state:
    st.session_state.proc_screenshot_mode = saved_ui_state.get("proc_screenshot_mode", "🧠 Smart Only (Change Detection)")
if "proc_ocr_enabled" not in st.session_state:
    st.session_state.proc_ocr_enabled = saved_ui_state.get("proc_ocr_enabled", True)
if "proc_ocr_langs" not in st.session_state:
    st.session_state.proc_ocr_langs = saved_ui_state.get("proc_ocr_langs", ["en"])
if "proc_include_screenshots" not in st.session_state:
    st.session_state.proc_include_screenshots = saved_ui_state.get("proc_include_screenshots", True)
if "proc_gpu_mode" not in st.session_state:
    st.session_state.proc_gpu_mode = saved_ui_state.get("proc_gpu_mode", "auto")
if "proc_trans_engine" not in st.session_state:
    # Handle legacy values
    saved_engine = saved_ui_state.get("proc_engine", "Whisper (Offline)")
    if saved_engine == "whisper":
        saved_engine = "Whisper (Offline)"
    elif saved_engine == "google":
        saved_engine = "Google Speech (Cloud)"
    st.session_state.proc_trans_engine = saved_engine

# MIGRATION: Auto-fix OCR languages for existing users
# If user has the old noisy default ['en', 'hi', 'mr'], reset to just ['en']
current_langs = st.session_state.get("proc_ocr_langs", [])
if set(current_langs) == set(["en", "hi", "mr"]):
    st.session_state.proc_ocr_langs = ["en"]
    # Update config to persist the fix
    if "ui_state" not in config:
        config["ui_state"] = {}
    config["ui_state"]["proc_ocr_langs"] = ["en"]
    save_config(config)

# Tab names for navigation
tab_names = ["📹 Live & Files", "⚙️ Offline Settings", "📤 Upload MP4"]

if "selected_tab" not in st.session_state:
    saved_tab = saved_ui_state.get("selected_tab", "📹 Live & Files")
    # Handle legacy index values (0, 1, 2) -> convert to tab names
    if isinstance(saved_tab, int):
        saved_tab = tab_names[saved_tab] if saved_tab < len(tab_names) else tab_names[0]
    st.session_state.selected_tab = saved_tab

# Create tab-like navigation with buttons (supports persistence)

def switch_tab(tab_name):
    """Switch to a tab and save to config"""
    st.session_state.selected_tab = tab_name
    # Save to config
    if "ui_state" not in config:
        config["ui_state"] = {}
    config["ui_state"]["selected_tab"] = tab_name
    save_config(config)

# Use columns for better layout
nav_col1, nav_col2, nav_col3 = st.columns(3)

with nav_col1:
    if st.button("📹 Live & Files", use_container_width=True, 
                 type="primary" if st.session_state.selected_tab == "📹 Live & Files" else "secondary"):
        switch_tab("📹 Live & Files")
        st.rerun()

with nav_col2:
    if st.button("⚙️ Offline Settings", use_container_width=True,
                 type="primary" if st.session_state.selected_tab == "⚙️ Offline Settings" else "secondary"):
        switch_tab("⚙️ Offline Settings")
        st.rerun()

with nav_col3:
    if st.button("📤 Upload MP4", use_container_width=True,
                 type="primary" if st.session_state.selected_tab == "📤 Upload MP4" else "secondary"):
        switch_tab("📤 Upload MP4")
        st.rerun()

st.markdown("---")

# Function to save UI state
def save_ui_state():
    """Save current UI selections to config"""
    ui_state = {
        "selected_tab": st.session_state.get("selected_tab", "📹 Live & Files"),
        "proc_output_format": st.session_state.get("proc_output_format", "DOCX (Word)"),
        "proc_whisper_model": st.session_state.get("proc_whisper_model", "base"),
        "proc_screenshot_mode": st.session_state.get("proc_screenshot_mode", "🧠 Smart Only (Change Detection)"),
        "proc_ocr_enabled": st.session_state.get("proc_ocr_enabled", True),
        "proc_ocr_langs": st.session_state.get("proc_ocr_langs", ["en"]),
        "proc_include_screenshots": st.session_state.get("proc_include_screenshots", True),
        "proc_gpu_mode": st.session_state.get("proc_gpu_mode", "auto"),
        "proc_engine": st.session_state.get("proc_trans_engine", "Whisper (Offline)")
    }
    config["ui_state"] = ui_state
    save_config(config)

# ========================================
# TAB 1: LIVE RECORDING & FILES
# ========================================
if st.session_state.selected_tab == "📹 Live & Files":
    st.subheader("🎬 Live Screen Recording")
    st.info("Record your screen with audio and automatic screenshot capture")
    
    # Live Recording Settings
    with st.expander("⚙️ Live Recording Settings", expanded=False):
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📺 Screen Capture")
            
            # Monitor selection
            try:
                monitors = st.session_state.recorder.get_available_monitors()
                
                if len(monitors) > 1:
                    st.markdown("**Monitor Selection:**")
                    monitor_options = ["All Monitors"] + [f"Monitor {m['index']} ({m['width']}x{m['height']})" for m in monitors]
                    
                    selected_monitor_idx = st.selectbox(
                        "Select Monitor",
                        range(len(monitor_options)),
                        format_func=lambda x: monitor_options[x],
                        help="Choose which monitor to record"
                    )
                    
                    # Update recorder
                    st.session_state.recorder.set_monitor(selected_monitor_idx)
                    
                    if selected_monitor_idx == 0:
                        st.info("🖥️ Recording all monitors")
                    else:
                        st.success(f"🖥️ Recording Monitor {selected_monitor_idx}")
                else:
                    st.info("🖥️ Single monitor detected")
                    selected_monitor_idx = 1
            except Exception as e:
                st.warning(f"Monitor detection: {e}")
                selected_monitor_idx = 1
            
            screen_mode = st.radio(
                "Capture Mode",
                ["Full Screen", "Select Window"],
                index=0,
                help="Full screen recommended for meetings"
            )
            
            # Window selection if mode is "Select Window"
            if screen_mode == "Select Window":
                st.markdown("**Window Selection:**")
                
                try:
                    from live_recorder.window_selector import get_available_windows
                    
                    # Refresh button
                    if st.button("🔄 Refresh Windows", use_container_width=True):
                        st.rerun()
                    
                    windows = get_available_windows()
                    
                    if windows:
                        selected_window = st.selectbox(
                            "Choose Window",
                            windows,
                            help="Select the window you want to record"
                        )
                        
                        if selected_window:
                            st.success(f"📺 Will record: {selected_window}")
                            # Store selected window in session state
                            st.session_state.selected_window = selected_window
                    else:
                        st.warning("⚠️ No windows detected. Try refreshing or use Full Screen mode.")
                except ImportError:
                    st.error("Window selection requires PyGetWindow. Install with: pip install PyGetWindow")
                except Exception as e:
                    st.error(f"Error detecting windows: {e}")
                    st.info("Falling back to Full Screen mode")
            else:
                # Clear selected window if switching back to full screen
                if hasattr(st.session_state, 'selected_window'):
                    del st.session_state.selected_window
            
            fps = st.slider("Frame Rate (FPS)", 5, 30, 10, help="Higher FPS = larger file size")
            screenshot_interval = st.number_input(
                "Screenshot Interval (seconds)",
                min_value=10,
                max_value=300,
                value=30,
                help="Minimum time between smart screenshots"
            )
        
        with col2:
            st.subheader("🎙️ Audio & Transcription")
            capture_system = st.checkbox("System Audio", value=True)
            capture_mic = st.checkbox("Microphone", value=True)
            
            if not capture_system and not capture_mic:
                st.warning("⚠️ At least one audio source required")
            
            # Transcription Engine Selection
            st.markdown("**Transcription Engine:**")
            
            # Determine initial index from config
            # Determine initial index from config
            # Check modes.live_recording first
            live_rec_config = config.get("modes", {}).get("live_recording", {})
            current_engine_config = live_rec_config.get("transcription", {}).get("engine", "whisper")
            
            # Fallback to legacy if not set
            if "transcription" not in live_rec_config:
                current_engine_config = config.get("transcription", {}).get("engine", "whisper")

            engine_index = 1 if current_engine_config == "google" else 0
            
            transcription_engine = st.radio(
                "Select Engine",
                ["Whisper (Offline)", "Google Speech (Cloud)"],
                index=engine_index,
                key="transcription_engine_selection",
                help="Whisper: Offline, multiple models | Google: Cloud-based, requires internet"
            )
            
            # Save selection to config immediately
            selected_engine_code = "google" if "Google" in transcription_engine else "whisper"
            
            # Update modes.live_recording structure
            if "modes" not in config: config["modes"] = {}
            if "live_recording" not in config["modes"]: config["modes"]["live_recording"] = {}
            if "transcription" not in config["modes"]["live_recording"]:
                config["modes"]["live_recording"]["transcription"] = {}
            
            current_saved_engine = config["modes"]["live_recording"]["transcription"].get("engine")
            
            if current_saved_engine != selected_engine_code:
                config["modes"]["live_recording"]["transcription"]["engine"] = selected_engine_code
                
                # ALSO Update legacy top-level for compatibility until full migration
                if "transcription" not in config: config["transcription"] = {}
                config["transcription"]["engine"] = selected_engine_code
                
                save_config(config)
            
            if selected_engine_code == "google":
                st.info("ℹ️ Live Preview will use Whisper (local). Google Speech will be used for final document generation.")

            
            # Whisper model selection
            if transcription_engine == "Whisper (Offline)":
                st.markdown("**Whisper Model:**")
                
                try:
                    from live_recorder.model_manager import WhisperModelManager
                    model_manager = WhisperModelManager()
                    models_info = model_manager.get_all_models_info()
                    
                    # Create model options with download status
                    model_options = []
                    model_labels = []
                    for model in models_info:
                        status_icon = "✅" if model["downloaded"] else "⬇️"
                        label = f"{status_icon} {model['name']} ({model['size']}) - Speed: {model['speed']}, Quality: {model['quality']}"
                        model_options.append(model["name"])
                        model_labels.append(label)
                    
                    # Get current model from config
                    # Get current model from config (checking modes.live_recording)
                    live_rec_config = config.get("modes", {}).get("live_recording", {})
                    current_model = live_rec_config.get("transcription", {}).get("whisper_model", "base")
                    
                    # Fallback
                    if "whisper_model" not in live_rec_config.get("transcription", {}):
                         current_model = config.get("processing", {}).get("whisper_model", "base")
                         
                    current_index = model_options.index(current_model) if current_model in model_options else 1
                    
                    selected_model = st.selectbox(
                        "Select Model",
                        options=model_options,
                        format_func=lambda x: model_labels[model_options.index(x)],
                        index=current_index,
                        help="Models marked with ⬇️ will be downloaded when first used"
                    )
                    
                    # Update config for Live Recorder
                    # Ensure structure exists
                    if "modes" not in config: config["modes"] = {}
                    if "live_recording" not in config["modes"]: config["modes"]["live_recording"] = {}
                    if "transcription" not in config["modes"]["live_recording"]:
                        config["modes"]["live_recording"]["transcription"] = {}
                        
                    current_saved_model = config["modes"]["live_recording"]["transcription"].get("whisper_model")

                    if current_saved_model != selected_model:
                        config["modes"]["live_recording"]["transcription"]["whisper_model"] = selected_model
                        
                        # Update legacy locations for compatibility
                        if "live_transcription" not in config: config["live_transcription"] = {}
                        config["live_transcription"]["model"] = selected_model
                        update_config_value(config, ["processing", "whisper_model"], selected_model)
                        
                        save_config(config)
                    
                    # Show model info
                    selected_info = model_manager.get_model_info(selected_model)
                    
                    if not selected_info["downloaded"]:
                        st.warning(f"⬇️ Model '{selected_model}' not downloaded yet")
                        
                        if st.button(f"📥 Download {selected_model} now", use_container_width=True):
                            with st.spinner(f"Downloading {selected_model}..."):
                                progress_placeholder = st.empty()
                                
                                def progress_callback(msg):
                                    progress_placeholder.info(msg)
                                
                                success = model_manager.download_model(selected_model, progress_callback)
                                
                                if success:
                                    st.success(f"✅ {selected_model} downloaded successfully!")
                                    st.rerun()
                                else:
                                    st.error(f"❌ Failed to download {selected_model}")
                    else:
                        st.success(f"✅ Model '{selected_model}' is ready to use")

                    # Language Selection for Whisper
                    st.markdown("**Language:**")
                    language_options = {
                        "auto": "Auto-detect",
                        "en": "English",
                        "hi": "Hindi",
                        "mr": "Marathi",
                        "es": "Spanish",
                        "fr": "French",
                        "de": "German",
                        "ja": "Japanese",
                        "zh": "Chinese",
                        "ar": "Arabic"
                    }
                    
                    current_lang = config.get("modes", {}).get("live_recording", {}).get("transcription", {}).get("language", "auto")
                    # Fallback check
                    if current_lang == "auto" and "modes" in config:
                         # double check legacy if not explicitly set in new struct
                         legacy_lang = config.get("live_transcription", {}).get("language")
                         if legacy_lang: current_lang = legacy_lang

                    lang_opts = list(language_options.keys())
                    lang_idx = lang_opts.index(current_lang) if current_lang in lang_opts else 0
                    
                    selected_lang = st.selectbox(
                        "Transcription Language",
                        options=lang_opts,
                        format_func=lambda x: language_options[x],
                        index=lang_idx,
                        help="Select specific language or leave as Auto-detect"
                    )
                    
                    # Update config
                    if "modes" not in config: config["modes"] = {}
                    if "live_recording" not in config["modes"]: config["modes"]["live_recording"] = {}
                    if "transcription" not in config["modes"]["live_recording"]:
                         config["modes"]["live_recording"]["transcription"] = {}
                         
                    saved_lang = config["modes"]["live_recording"]["transcription"].get("language")
                    
                    if saved_lang != selected_lang:
                        config["modes"]["live_recording"]["transcription"]["language"] = selected_lang
                        
                        # Update legacy
                        if "live_transcription" not in config: config["live_transcription"] = {}
                        config["live_transcription"]["language"] = selected_lang
                        
                        save_config(config)

                except Exception as e:
                    st.error(f"Error loading model manager: {e}")
                    selected_model = st.selectbox(
                        "Whisper Model",
                        ["tiny", "base", "small", "medium", "large-v3"],
                        index=1
                    )
            
            # Google Speech Recognition options
            else:  # Google Speech (Cloud)
                st.info("☁️ **Google Speech Recognition**")
                st.markdown("**Features:**")
                st.markdown("- ✅ Cloud-based (requires internet)")
                st.markdown("- ✅ Multiple languages supported")
                st.markdown("- ✅ No model download needed")
                st.markdown("- ✅ Fast transcription")
                
                language_options = {
                    "en-US": "English (US)",
                    "en-GB": "English (UK)",
                    "hi-IN": "Hindi",
                    "mr-IN": "Marathi",
                    "es-ES": "Spanish",
                    "fr-FR": "French",
                    "de-DE": "German",
                    "ja-JP": "Japanese",
                    "zh-CN": "Chinese (Simplified)"
                }
                
                selected_language = st.selectbox(
                    "Language",
                    options=list(language_options.keys()),
                    format_func=lambda x: language_options[x],
                    index=0
                )
                
                # API Key (optional - uses free tier if not provided)
                with st.expander("⚙️ Advanced Settings (Optional)"):
                    api_key = st.text_input(
                        "Google API Key",
                        type="password",
                        help="Optional. Leave empty to use free tier.",
                        placeholder="Enter API key for higher usage limits"
                    )
                    if api_key:
                        st.info("🔑 Using custom API key")
            
            # Output Format Selection
            st.markdown("---")
            st.markdown("**📄 Output Format:**")
            
            current_format = config.get("processing", {}).get("output_format", "docx")
            format_options = ["DOCX (Word)", "PDF", "HTML", "Markdown", "JSON"]
            format_values = ["docx", "pdf", "html", "markdown", "json"]
            
            # Find current index
            current_index = format_values.index(current_format) if current_format in format_values else 0
            
            output_format = st.selectbox(
                "Document Format",
                format_options,
                index=current_index,
                help="Choose output format for generated documents"
            )
            
            # Extract format and save
            selected_format = format_values[format_options.index(output_format)]
            st.session_state.output_format = selected_format
            
            # Save to config if changed
            if config.get("processing", {}).get("output_format") != selected_format:
                update_config_value(config, ["processing", "output_format"], selected_format)
                save_config(config)
            
            # Show format info
            format_details = {
                "docx": ("~500 KB", "Best", "✅ Easy", "Rich formatting, professional"),
                "pdf": ("~150 KB", "Best", "⚠️ Hard", "Portable, printable"),
                "html": ("~50 KB", "Good", "✅ Medium", "Web-friendly, interactive"),
                "markdown": ("~25 KB", "Good", "✅ Easy", "Tiny, GitHub-friendly"),
                "json": ("~40 KB", "N/A", "⚠️ Hard", "Structured, programmatic")
            }
            
            if selected_format in format_details:
                size, quality, edit, features = format_details[selected_format]
                col1, col2 = st.columns(2)
                with col1:
                    st.caption(f"📏 Size: {size}")
                    st.caption(f"⭐ Quality: {quality}")
                with col2:
                    st.caption(f"✏️ Editable: {edit}")
                    st.caption(f"🎯 {features}")
            
            # Screenshot Settings
            st.markdown("---")
            st.markdown("**📸 Screenshot Capture:**")
            
            screenshot_mode = st.radio(
                "Screenshot Mode",
                [
                    "🧠 Smart Only (Change Detection)",
                    "⏱️ Interval Only (Every X Seconds)",
                    "🔄 Smart + Interval (Both)"
                ],
                index=0,
                help="Smart: Captures only when screen changes | Interval: Captures at fixed intervals | Both: Maximum coverage"
            )
            
            # Extract mode
            if "Smart Only" in screenshot_mode:
                selected_screenshot_mode = "smart"
            elif "Interval Only" in screenshot_mode:
                selected_screenshot_mode = "interval"
            else:
                selected_screenshot_mode = "both"
            
            # Save to session and config
            st.session_state.screenshot_mode = selected_screenshot_mode
            if config.get("modes", {}).get("live_recording", {}).get("screenshot_mode") != selected_screenshot_mode:
                update_config_value(config, ["modes", "live_recording", "screenshot_mode"], selected_screenshot_mode)
                save_config(config)
            
            col_ss1, col_ss2 = st.columns(2)
            
            with col_ss1:
                if selected_screenshot_mode in ["smart", "both"]:
                    smart_sensitivity = st.slider(
                        "Smart Detection Sensitivity",
                        min_value=1,
                        max_value=20,
                        value=config.get("modes", {}).get("live_recording", {}).get("smart_threshold", 5),
                        help="Lower = more sensitive (more screenshots) | Higher = less sensitive (fewer screenshots)"
                    )
                    st.session_state.smart_sensitivity = smart_sensitivity
                    # Save threshold
                    if config.get("modes", {}).get("live_recording", {}).get("smart_threshold") != smart_sensitivity:
                        update_config_value(config, ["modes", "live_recording", "smart_threshold"], smart_sensitivity)
                        save_config(config)
                    st.caption(f"Current: {smart_sensitivity} (Hamming distance threshold)")
            
            with col_ss2:
                if selected_screenshot_mode in ["interval", "both"]:
                    interval_seconds = st.slider(
                        "Interval (seconds)",
                        min_value=5,
                        max_value=60,
                        value=config.get("modes", {}).get("live_recording", {}).get("interval_seconds", 30),
                        step=5,
                        help="Capture screenshot every X seconds"
                    )
                    st.session_state.interval_seconds = interval_seconds
                    # Save interval
                    if config.get("modes", {}).get("live_recording", {}).get("interval_seconds") != interval_seconds:
                        update_config_value(config, ["modes", "live_recording", "interval_seconds"], interval_seconds)
                        save_config(config)
                    st.caption(f"Every {interval_seconds} seconds")
            
            # Mode explanation
            if selected_screenshot_mode == "smart":
                st.info("🧠 **Smart Mode:** Only captures when screen content changes significantly. Recommended for most use cases.")
            elif selected_screenshot_mode == "interval":
                st.info("⏱️ **Interval Mode:** Captures at fixed intervals regardless of changes. Good for time-based documentation.")
            else:
                st.success("🔄 **Both Modes:** Maximum coverage - smart detection + interval backup. Best for critical recordings.")
            
            # Screenshot Inclusion Option
            st.markdown("---")
            st.markdown("**📷 Screenshot Options:**")
            
            live_include_screenshots = st.checkbox(
                "Include Screenshots in Document",
                value=config.get("processing", {}).get("include_screenshots", True),
                key="live_include_screenshots",
                help="Include captured screenshots in the output document"
            )
            
            st.session_state.include_screenshots = live_include_screenshots
            if config.get("processing", {}).get("include_screenshots") != live_include_screenshots:
                if "processing" not in config:
                    config["processing"] = {}
                config["processing"]["include_screenshots"] = live_include_screenshots
                save_config(config)
            
            if live_include_screenshots:
                st.success("📷 Screenshots will be embedded in the document")
            else:
                st.info("📝 Text-only document (smaller file size)")
            
            # OCR Settings
            st.markdown("---")
            st.markdown("**🔤 OCR (Text Extraction):**")
            
            ocr_enabled = st.checkbox(
                "Enable OCR",
                value=config.get("ocr_enabled", True),
                help="Extract text from screenshots using OCR"
            )
            
            if ocr_enabled:
                st.session_state.ocr_enabled = True
                
                # OCR Languages
                ocr_languages = st.multiselect(
                    "OCR Languages",
                    options=["en", "hi", "mr", "es", "fr", "de", "ja", "zh"],
                    default=config.get("ocr_languages", ["en"]),
                    help="Select languages to detect in screenshots"
                )
                st.session_state.ocr_languages = ocr_languages
                
                # Save to config
                if config.get("ocr_enabled") != ocr_enabled or config.get("ocr_languages") != ocr_languages:
                    config["ocr_enabled"] = ocr_enabled
                    config["ocr_languages"] = ocr_languages
                    save_config(config)
                
                st.success("✅ OCR enabled - text will be extracted from screenshots")
            else:
                st.session_state.ocr_enabled = False
                if config.get("ocr_enabled") != False:
                    config["ocr_enabled"] = False
                    save_config(config)
                st.info("💡 Enable to extract text from screenshots")
            
            # GPU / Hardware Acceleration Settings
            st.markdown("---")
            st.markdown("**🎮 GPU / Hardware Acceleration:**")
            
            # Detect available GPU acceleration (same as Process Recordings)
            live_cuda_available = False
            live_qsv_available = False
            
            try:
                import subprocess
                result = subprocess.run(['nvidia-smi'], capture_output=True, timeout=5)
                live_cuda_available = result.returncode == 0
            except:
                pass
            
            try:
                import subprocess
                result = subprocess.run(
                    ['wmic', 'path', 'win32_VideoController', 'get', 'name'],
                    capture_output=True, text=True, timeout=5
                )
                if 'Intel' in result.stdout:
                    live_qsv_available = True
            except:
                pass
            
            live_cuda_status = "✅" if live_cuda_available else "❌"
            live_qsv_status = "✅" if live_qsv_available else "❌"
            
            gpu_options = {
                "auto": "🔄 Auto (Recommended)",
                "cuda": f"{live_cuda_status} NVIDIA CUDA",
                "qsv": f"{live_qsv_status} Intel Quick Sync",
                "cpu": "✅ CPU Only"
            }
            
            current_gpu = config.get("hardware_acceleration", "auto")
            
            gpu_mode = st.selectbox(
                "Acceleration Mode",
                options=list(gpu_options.keys()),
                format_func=lambda x: gpu_options[x],
                index=list(gpu_options.keys()).index(current_gpu) if current_gpu in gpu_options else 0,
                help="Select hardware acceleration for video processing. ✅ = Available, ❌ = Not detected"
            )
            
            st.session_state.gpu_mode = gpu_mode
            
            # Save to config if changed
            if config.get("hardware_acceleration") != gpu_mode:
                config["hardware_acceleration"] = gpu_mode
                save_config(config)
            
            # Show GPU info with availability status
            if gpu_mode == "cuda":
                if live_cuda_available:
                    st.success("✅ **NVIDIA CUDA** - Detected and ready to use")
                else:
                    st.error("❌ **NVIDIA CUDA** - Not detected. Install NVIDIA drivers or select another option.")
            elif gpu_mode == "qsv":
                if live_qsv_available:
                    st.success("✅ **Intel Quick Sync** - Detected and ready to use")
                else:
                    st.error("❌ **Intel Quick Sync** - Not detected. Requires Intel CPU with integrated graphics.")
            elif gpu_mode == "cpu":
                st.info("✅ **CPU Only** - Always available, slower but reliable")
            else:
                if live_cuda_available:
                    st.success("🔄 **Auto** - Will use NVIDIA CUDA (detected)")
                elif live_qsv_available:
                    st.info("🔄 **Auto** - Will use Intel Quick Sync (detected)")
                else:
                    st.info("🔄 **Auto** - Will use CPU processing")
            
            # Live Transcription Settings
            st.markdown("---")
            st.markdown("**📡 Live Transcription:**")
            
            live_transcription_enabled = st.checkbox(
                "Enable Live Transcription",
                value=config.get("live_transcription", {}).get("enabled", False),
                help="Transcribe audio in real-time during recording"
            )
            
            if live_transcription_enabled:
                st.info("💡 **Live Transcription Modes:**")
                
                transcription_mode = st.radio(
                    "CPU Usage Mode",
                    [
                        "🔴 Full Real-Time (High CPU)",
                        "🟡 Buffered (Medium CPU)",
                        "🟢 Hybrid (Low CPU)"
                    ],
                    index=1,
                    help="""
                    Full: Instant transcription (uses most CPU)
                    Buffered: 30-second delay (balanced)
                    Hybrid: Process at end (minimal CPU during recording)
                    """
                )
                
                # Extract mode from selection
                if "Full" in transcription_mode:
                    selected_mode = "full"
                    st.warning("⚠️ High CPU usage during recording")
                elif "Buffered" in transcription_mode:
                    selected_mode = "buffered"
                    st.success("✅ Balanced performance and responsiveness")
                else:
                    selected_mode = "hybrid"
                    st.info("✅ Minimal CPU impact during recording")
                
                # Store in session state
                st.session_state.live_transcription_mode = selected_mode
                st.session_state.live_transcription_enabled = True
                
                # Live Document Preview Option
                st.markdown("---")
                live_preview = st.checkbox(
                    "📄 Show Live Document Preview",
                    value=False,
                    help="Display the document being built in real-time alongside transcription (uses more CPU)"
                )
                st.session_state.live_preview_enabled = live_preview
                
                if live_preview:
                    st.success("✅ You'll see both transcription and document building in real-time!")
                    st.caption("⚠️ Additional CPU usage: ~10-15%")
                else:
                    st.info("💡 Enable to see your document being built live")
            else:
                st.session_state.live_transcription_enabled = False
                st.session_state.live_preview_enabled = False
            
            save_recording = st.checkbox("Save recording after processing", value=True)
    # Show post-recording options if we have a result
    if hasattr(st.session_state, 'recording_result') and st.session_state.recording_result:
        result = st.session_state.recording_result
        
        st.markdown("---")
        st.subheader("🎬 Recording Complete!")
        st.info(f"📁 **Saved:** `{result['combined']}`")
        st.info(f"📸 **Screenshots:** {result.get('screenshot_count', 0)} captured")
        
        st.markdown("### What would you like to do?")
        
        col_choice1, col_choice2, col_choice3 = st.columns(3)
        
        with col_choice1:
            if st.button("💾 Save Only", type="secondary", use_container_width=True):
                st.success("✅ Recording saved successfully!")
                st.info(f"📁 Location: `{result['combined']}`")
                st.info("💡 You can process this video later using 'Upload MP4' mode")
                
                # Clear the result
                del st.session_state.recording_result
                st.rerun()
        
        with col_choice2:
            if st.button("🚀 Save & Process Now", type="primary", use_container_width=True):
                # Process recording
                st.markdown("---")
                st.subheader("🔄 Processing Recording")
                
                status_placeholder = st.empty()
                progress_bar = st.progress(0)
                
                try:
                    # Import main pipeline
                    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
                    from src.documenter import VideoDocumenter
                    from src.utils import setup_logging
                    
                    # Load main config
                    main_config_path = os.path.join(
                        os.path.dirname(os.path.dirname(__file__)),
                        "config",
                        "settings.json"
                    )
                    with open(main_config_path, 'r') as f:
                        main_config = json.load(f)
                    
                    # Apply UI settings to config
                    main_config["ocr_enabled"] = st.session_state.get("ocr_enabled", True)
                    main_config["ocr_languages"] = st.session_state.get("ocr_languages", ["en"])
                    
                    # Apply Transcription Settings from Live UI
                    # Apply Transcription Settings from Live UI
                    # We create a specific configuration for the Documenter based on Live Recording settings
                    
                    # Start with a copy of main config (defaults)
                    live_doc_config = main_config.copy()
                    
                    # Get Live Recording specific settings
                    live_mode = config.get("modes", {}).get("live_recording", {})
                    
                    # 1. Apply Transcription Settings
                    if "transcription" in live_mode:
                        if "transcription" not in live_doc_config: live_doc_config["transcription"] = {}
                        
                        # Copy engine, model, language
                        if "engine" in live_mode["transcription"]:
                            live_doc_config["transcription"]["engine"] = live_mode["transcription"]["engine"]
                        
                        if "whisper_model" in live_mode["transcription"]:
                            live_doc_config["transcription"]["whisper_model"] = live_mode["transcription"]["whisper_model"]
                            
                        if "language" in live_mode["transcription"]:
                            lang = live_mode["transcription"]["language"]
                            live_doc_config["transcription"]["language"] = lang if lang != "auto" else None
                    
                    # 2. Apply Output Format & Screenshots
                    # Since these are UI state in Tab 1 (or default), we use what's in session state or config defaults
                    if "processing" not in live_doc_config:
                        live_doc_config["processing"] = {}
                        
                    live_doc_config["processing"]["include_screenshots"] = st.session_state.get("include_screenshots", True)
                    live_doc_config["processing"]["output_format"] = st.session_state.get("output_format", "docx")
                    
                    # 3. Apply Hardware Acceleration
                    if "hardware_acceleration" in config:
                         live_doc_config["hardware_acceleration"] = config["hardware_acceleration"]
                    
                    # Setup logging
                    log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
                    os.makedirs(log_dir, exist_ok=True)
                    logger = setup_logging(os.path.join(log_dir, "live_recorder.log"))
                    
                    # Create documenter
                    status_placeholder.info("🎬 Initializing video processor...")
                    progress_bar.progress(10)
                    
                    # Create documenter
                    status_placeholder.info("🎬 Initializing video processor...")
                    progress_bar.progress(10)
                    
                    documenter = VideoDocumenter(live_doc_config)
                    
                    # Process video
                    status_placeholder.info("📹 Extracting screenshots...")
                    progress_bar.progress(30)
                    
                    status_placeholder.info("🎙️ Transcribing audio (this may take several minutes)...")
                    progress_bar.progress(50)
                    
                    # Get the combined video file path
                    video_file = result['combined']
                    
                    # Process the recording
                    documenter.process_video_optimized(video_file)
                    
                    progress_bar.progress(100)
                    status_placeholder.success("✅ Processing complete!")
                    
                    # Show output location
                    video_basename = os.path.splitext(os.path.basename(video_file))[0]
                    output_file = os.path.join(
                        os.path.dirname(os.path.dirname(__file__)),
                        "outputs",
                        f"{video_basename}.docx"
                    )
                    
                    st.markdown("---")
                    st.success(f"🎉 **Documentation Generated!**")
                    st.info(f"📄 **Output:** `{output_file}`")
                    st.info(f"🎥 **Recording:** `{video_file}`")
                    
                    # Action buttons
                    col_action1, col_action2, col_action3 = st.columns(3)
                    
                    with col_action1:
                        if st.button("📂 Open Outputs", use_container_width=True, key="open_outputs"):
                            outputs_dir = os.path.dirname(output_file)
                            if os.path.exists(outputs_dir):
                                os.startfile(outputs_dir)
                    
                    with col_action2:
                        if st.button("📄 Open Document", use_container_width=True, key="open_doc"):
                            if os.path.exists(output_file):
                                os.startfile(output_file)
                            else:
                                st.warning("Document not found!")
                    
                    with col_action3:
                        if st.button("🗑️ Delete Recording", use_container_width=True, key="del_rec"):
                            if os.path.exists(video_file):
                                os.remove(video_file)
                                st.success("✅ Recording deleted")
                    
                    # Clear the result
                    del st.session_state.recording_result
                
                except Exception as e:
                    progress_bar.progress(0)
                    status_placeholder.error(f"❌ Processing failed: {str(e)}")
                    st.error(f"""
                    **Processing failed!**
                    
                    Error: {str(e)}
                    
                    Recording saved at: `{result.get('combined', 'Unknown')}`
                    Check `logs/live_recorder.log` for details.
                    """)
                    
                    with st.expander("🐛 Error Details"):
                        st.code(str(e))
        
        with col_choice3:
            if st.button("❌ Discard", use_container_width=True):
                # Delete recording
                if os.path.exists(result['combined']):
                    os.remove(result['combined'])
                    # Delete screenshots folder
                    if result.get('screenshots_dir') and os.path.exists(result['screenshots_dir']):
                        import shutil
                        shutil.rmtree(result['screenshots_dir'])
                    st.warning("🗑️ Recording discarded")
                
                # Clear the result
                del st.session_state.recording_result
                st.rerun()
    
    # Auto-refresh during recording
    if status["recording"]:
        # Get progress updates
        updates = st.session_state.recorder.get_progress_updates()
        
        if updates:
            for update in updates:
                if update["type"] == "screenshot":
                    st.toast(f"📸 Screenshot #{update['count']} captured", icon="📸")
        
        time.sleep(1)
        st.rerun()
    
    # Live progress display
    st.markdown("---")
    
    col_progress1, col_progress2 = st.columns([3, 2])
    
    with col_progress1:
        st.subheader("📊 Live Activity")
        
        # Activity log display in real-time scrollable area
        activity_placeholder = st.empty()
        
        if status["recording"]:
            activity_info = f"""
**Current Status:** {'🔴 Recording' if not status['paused'] else '⏸️ Paused'}
**Duration:** {str(timedelta(seconds=int(status["duration"])))}
**Screenshots Captured:** {status.get('screenshot_count', 0)} 📸

💡 **Smart screenshots are being captured when screen changes**
            """
            activity_placeholder.info(activity_info)
        else:
            activity_placeholder.info("💤 No active recording. Click 'Start Recording' to begin.")
    
    with col_progress2:
        st.subheader("📋 Logs")
        
        log_file = os.path.join(os.path.dirname(__file__), "..", "logs", "live_recorder_activity.log")
        
        if st.button("📄 View Full Log", use_container_width=True):
            if os.path.exists(log_file):
                os.startfile(log_file)
            else:
                st.warning("Log file not found")
        
        if st.button("🗑️ Clear Log", use_container_width=True):
            if os.path.exists(log_file):
                with open(log_file, 'w') as f:
                    f.write("")
                st.success("Log cleared!")
                st.rerun()
    
    # Live Transcription & Document Preview Display
    if status["recording"] and getattr(st.session_state, 'live_transcription_enabled', False):
        st.markdown("---")
        st.subheader("📡 Live Processing")
        
        mode = getattr(st.session_state, 'live_transcription_mode', 'buffered')
        show_preview = getattr(st.session_state, 'live_preview_enabled', False)
        
        mode_icons = {
            'full': '🔴 Full Real-Time',
            'buffered': '🟡 Buffered',
            'hybrid': '🟢 Hybrid'
        }
        
        col_mode_info1, col_mode_info2 = st.columns([2, 1])
        
        with col_mode_info1:
            st.caption(f"Mode: {mode_icons.get(mode, mode)}")
        
        with col_mode_info2:
            if show_preview:
                st.caption("📄 Live Preview: ON")
            else:
                st.caption("Live Preview: OFF")
        
        # Dual panel or single panel based on preview setting
        if show_preview:
            # TWO PANELS: Transcription + Document Preview
            col_trans, col_doc = st.columns(2)
            
            with col_trans:
                st.markdown("**🎙️ Live Transcription**")
                
                # Transcription container
                transcription_text = getattr(st.session_state, 'live_transcript', '')
                
                if transcription_text:
                    st.text_area(
                        "Transcription",
                        value=transcription_text,
                        height=300,
                        disabled=True,
                        key="live_transcription_display",
                        label_visibility="collapsed"
                    )
                else:
                    if mode == 'hybrid':
                        st.info("🟢 Hybrid mode: Transcription will appear after recording stops")
                    elif mode == 'buffered':
                        st.info("🟡 Buffered mode: Transcription will appear in ~30 seconds")
                    else:
                        st.info("🔴 Waiting for transcription...")
            
            with col_doc:
                st.markdown("**📄 Document Preview**")
                
                # Document preview container
                doc_preview = getattr(st.session_state, 'live_document_preview', '')
                
                if doc_preview:
                    st.markdown(
                        f"""
                        <div style="height: 300px; overflow-y: auto; border: 1px solid #ccc; padding: 10px; background-color: #f9f9f9; border-radius: 5px;">
                            {doc_preview}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                else:
                    st.info("📝 Document will appear as content is processed...")
                    st.caption("The document builds automatically from:")
                    st.caption("- Transcribed text segments")
                    st.caption("- Captured screenshots")
                    st.caption("- Timestamps and metadata")
        else:
            # SINGLE PANEL: Transcription Only
            st.markdown("**🎙️ Live Transcription**")
            
            # Transcription container
            transcription_text = getattr(st.session_state, 'live_transcript', '')
            
            if transcription_text:
                st.text_area(
                    "Transcription",
                    value=transcription_text,
                    height=250,
                    disabled=True,
                    key="live_transcription_display_single",
                    label_visibility="collapsed"
                )
                
                # Show stats
                word_count = len(transcription_text.split())
                st.caption(f"📊 {word_count} words transcribed")
            else:
                if mode == 'hybrid':
                    st.info("🟢 Hybrid mode: Transcription will appear after recording stops")
                elif mode == 'buffered':
                    st.info("🟡 Buffered mode: Transcription will appear in ~30 seconds")
                else:
                    st.info("🔴 Waiting for transcription...")
                
                st.caption("💡 Enable 'Live Document Preview' in settings to see the document being built!")


    # Show recordings list (Moved from Tab 2)
    st.markdown("---")
    st.markdown("### 🎥 Available Recordings")
    
    recordings_dir = os.path.join(os.path.dirname(__file__), "recordings")
    
    if os.path.exists(recordings_dir):
        # Support multiple video formats
        video_extensions = ('.mp4', '.ts', '.avi', '.mov', '.mkv', '.webm', '.flv')
        recordings = [f for f in os.listdir(recordings_dir) if f.lower().endswith(video_extensions)]
        
        if recordings:
            recordings.sort(key=lambda x: os.path.getmtime(os.path.join(recordings_dir, x)), reverse=True)
            
            # Processing Status Container (Persistent)
            if 'processing_status' not in st.session_state:
                st.session_state.processing_status = {}
            
            for recording in recordings:
                file_path = os.path.join(recordings_dir, recording)
                file_time = datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%Y-%m-%d %H:%M")
                file_size = os.path.getsize(file_path) / (1024 * 1024)
                
                # Check if document exists
                video_basename = os.path.splitext(recording)[0]
                output_file_local = os.path.join(recordings_dir, f"{video_basename}.docx")
                output_file_outputs = os.path.join(
                    os.path.dirname(os.path.dirname(__file__)),
                    "outputs",
                    f"{video_basename}.docx"
                )
                
                doc_exists = os.path.exists(output_file_local) or os.path.exists(output_file_outputs)
                output_file = output_file_local if os.path.exists(output_file_local) else output_file_outputs
                
                with st.container():
                    col1, col2, col3, col4, col5, col6 = st.columns([3, 0.8, 0.8, 0.5, 0.5, 0.5])
                    
                    with col1:
                        status_icon = "✅" if doc_exists else "⏸️"
                        st.markdown(f"**{status_icon} {recording}**")
                        st.caption(f"📅 {file_time} | 💾 {file_size:.1f} MB")
                    
                    with col2:
                        if st.button("▶️ Play", key=f"proc_play_{recording}", use_container_width=True):
                            os.startfile(file_path)
                    
                    with col3:
                        if doc_exists:
                            if st.button("📄 Doc", key=f"proc_doc_{recording}", use_container_width=True):
                                os.startfile(output_file)
                        else:
                            if st.button("🚀 Process", key=f"proc_convert_{recording}", use_container_width=True):
                                st.session_state.processing_status[recording] = "processing"
                                st.rerun()
                    
                    with col4:
                        if st.button("📂", key=f"proc_folder_{recording}", use_container_width=True):
                            os.startfile(recordings_dir)
                            
                    with col5:
                        if st.button("🗑️ Vid", key=f"del_vid_main_{recording}", use_container_width=True):
                            st.session_state[f"confirm_complete_vid_{recording}"] = True
                            st.rerun()

                    with col6:
                        # Only show Del Doc if doc exists
                        if doc_exists:
                            if st.button("🗑️ Doc", key=f"del_doc_main_{recording}", use_container_width=True):
                                st.session_state[f"confirm_del_doc_{recording}"] = True
                                st.rerun()
                    
                    # Show processing status if processing
                    if st.session_state.processing_status.get(recording) == "processing":
                        st.markdown("---")
                        st.subheader(f"🔄 Processing: {recording}")
                        
                        # Cancel/Stop button row
                        proc_col1, proc_col2, proc_col3 = st.columns([2, 1, 1])
                        
                        with proc_col2:
                            if st.button("⏹️ Stop", key=f"stop_{recording}", type="secondary", use_container_width=True):
                                st.session_state.processing_status[recording] = "cancelled"
                                st.warning("⏹️ Processing cancelled!")
                                st.rerun()
                        
                        with proc_col3:
                            if st.button("🔄 Restart", key=f"restart_{recording}", use_container_width=True):
                                st.session_state.processing_status[recording] = "processing"
                                st.rerun()
                        
                        # Check if cancelled before starting
                        if st.session_state.processing_status.get(recording) == "cancelled":
                            st.info("Processing was stopped. Click Process to start again.")
                            continue
                        
                        progress_placeholder = st.empty()
                        progress_bar = st.progress(0)
                        
                        try:
                            sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
                            from src.documenter import VideoDocumenter
                            from src.utils import setup_logging
                            
                            main_config_path = os.path.join(
                                os.path.dirname(os.path.dirname(__file__)),
                                "config",
                                "settings.json"
                            )
                            with open(main_config_path, 'r') as f:
                                main_config = json.load(f)
                            
                            # Apply UI settings to config
                            # Get output format from session state
                            selected_format = st.session_state.get("proc_output_format", "DOCX (Word)")
                            format_map = {
                                "DOCX (Word)": "docx", "PDF": "pdf", "HTML": "html",
                                "Markdown": "markdown", "JSON": "json"
                            }
                            output_format = format_map.get(selected_format, "docx")
                            
                            # Ensure modes structure exists
                            if "modes" not in main_config:
                                main_config["modes"] = {}
                            if "offline_processing" not in main_config["modes"]:
                                main_config["modes"]["offline_processing"] = main_config.copy()
                            
                            # Work with offline config
                            offline_config = main_config["modes"]["offline_processing"]
                            
                            # Set output format
                            if "document" not in offline_config: offline_config["document"] = {}
                            offline_config["document"]["output_format"] = output_format
                            
                            # Apply OCR Settings
                            offline_config["ocr_enabled"] = st.session_state.get("proc_ocr_enabled", True)
                            offline_config["ocr_languages"] = st.session_state.get("proc_ocr_langs", ["en"])
                            
                            # Apply Screenshot Options
                            if "document" not in offline_config: offline_config["document"] = {}
                            offline_config["document"]["include_screenshots"] = st.session_state.get("proc_include_screenshots", True)
                            
                            # Apply GPU settings
                            offline_config["hardware_acceleration"] = st.session_state.get("proc_gpu_mode", "auto")

                            # Apply Screenshot Mode and Sensitivity
                            screenshot_mode_ui = st.session_state.get("proc_screenshot_mode", "Smart Only")
                            smart_sensitivity_ui = st.session_state.get("proc_smart_sensitivity", 8)
                            include_screenshots = offline_config["document"]["include_screenshots"]
                            ocr_enabled = offline_config["ocr_enabled"]
                            
                            if "smart_screenshots" not in offline_config:
                                offline_config["smart_screenshots"] = {}
                            
                            # Optimization logic
                            if (not include_screenshots and not ocr_enabled) or ("Interval Only" in screenshot_mode_ui):
                                offline_config["smart_screenshots"]["enabled"] = False
                            else:
                                offline_config["smart_screenshots"]["enabled"] = True
                                offline_config["smart_screenshots"]["sensitivity"] = smart_sensitivity_ui / 20.0

                            # Apply Transcription Settings
                            if "transcription" not in offline_config:
                                offline_config["transcription"] = {}
                                
                            engine_selection = st.session_state.get("proc_trans_engine", "Whisper (Offline)")
                            if "Whisper" in engine_selection:
                                offline_config["transcription"]["engine"] = "whisper"
                                offline_config["transcription"]["whisper_model"] = st.session_state.get("proc_whisper_model", "base")
                                offline_config["transcription"]["language"] = st.session_state.get("proc_whisper_language", "auto")
                            else:
                                offline_config["transcription"]["engine"] = "google"
                                google_lang = st.session_state.get("proc_google_lang", "en-US")
                                offline_config["transcription"]["language"] = google_lang
                            
                            # Update main config
                            main_config["modes"]["offline_processing"] = offline_config
                            
                            # Force usage of offline_config by overwriting top-level keys for legacy Documenter support
                            # This maintains compatibility without rewriting Documenter entirely right now
                            for key, value in offline_config.items():
                                if key in ["transcription", "ocr_enabled", "smart_screenshots", "hardware_acceleration", "document", "ocr_languages"]:
                                    main_config[key] = value
                                # FIX for Google language:
                                if offline_config["transcription"]["engine"] == "google":
                                    main_config["transcription"]["language"] = offline_config["transcription"]["language"]
                            
                            # DEBUG: Verify Engine Selection
                            sel_eng_debug = main_config["transcription"]["engine"]
                            st.warning(f"DEBUG: Processing with Engine: '{sel_eng_debug}' (UI: {st.session_state.get('proc_trans_engine')})")
                            print(f"DEBUG: Processing with Engine: '{sel_eng_debug}'")
                            
                            log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
                            os.makedirs(log_dir, exist_ok=True)
                            setup_logging(os.path.join(log_dir, "processing.log"))
                            
                            progress_placeholder.info(f"🎬 Initializing ({output_format.upper()} format)...")
                            progress_bar.progress(10)
                            
                            # Debug: Show format being used
                            st.caption(f"📄 Output format: **{output_format.upper()}**")
                            
                            documenter = VideoDocumenter(main_config)
                            
                            progress_placeholder.info("📹 Extracting screenshots...")
                            progress_bar.progress(30)
                            
                            progress_placeholder.info("🎙️ Transcribing audio...")
                            progress_bar.progress(50)
                            
                            absolute_file_path = os.path.normpath(os.path.abspath(file_path))
                            documenter.process_video_optimized(absolute_file_path)
                            
                            progress_bar.progress(100)
                            progress_placeholder.success("✅ Processing complete!")
                            
                            st.session_state.processing_status[recording] = "complete"
                            
                            st.success(f"📄 Document created ({output_format.upper()} format)!")
                            
                            # Store paths in session state for later access
                            st.session_state[f"output_file_{recording}"] = output_file_outputs
                            st.session_state[f"video_file_{recording}"] = file_path
                            
                            # Action buttons row
                            col_act1, col_act2, col_act3, col_act4 = st.columns(4)
                            with col_act1:
                                if st.button("📄 Open Document", key=f"open_completed_{recording}", use_container_width=True):
                                    doc_path = st.session_state.get(f"output_file_{recording}")
                                    if doc_path and os.path.exists(doc_path):
                                        os.startfile(doc_path)
                                    else:
                                        st.error("Document not found!")
                            with col_act2:
                                if st.button("📂 Open Folder", key=f"open_folder_{recording}", use_container_width=True):
                                    doc_path = st.session_state.get(f"output_file_{recording}")
                                    if doc_path:
                                        os.startfile(os.path.dirname(doc_path))
                            with col_act3:
                                if st.button("🗑️ Del Video", key=f"del_video_{recording}", use_container_width=True):
                                    st.session_state[f"confirm_del_video_{recording}"] = True
                            with col_act4:
                                if st.button("🗑️ Del Doc", key=f"del_doc_{recording}", use_container_width=True):
                                    st.session_state[f"confirm_del_doc_{recording}"] = True
                            
                            # Compact confirmation dialogs
                            if st.session_state.get(f"confirm_del_video_{recording}", False):
                                c1, c2, c3, c4 = st.columns([5, 0.5, 0.5, 4])
                                with c1:
                                    st.caption(f"⚠️ Delete video **{recording}**?")
                                with c2:
                                    if st.button("✅", key=f"confirm_yes_video_{recording}"):
                                        try:
                                            vid_path = st.session_state.get(f"video_file_{recording}")
                                            if vid_path and os.path.exists(vid_path):
                                                os.remove(vid_path)
                                            st.session_state[f"confirm_del_video_{recording}"] = False
                                            st.rerun()
                                        except Exception as e:
                                            st.error(f"{e}")
                                with c3:
                                    if st.button("❌", key=f"confirm_no_video_{recording}"):
                                        st.session_state[f"confirm_del_video_{recording}"] = False
                                        st.rerun()
                            
                            if st.session_state.get(f"confirm_del_doc_{recording}", False):
                                c1, c2, c3, c4 = st.columns([5, 0.5, 0.5, 4])
                                with c1:
                                    st.caption("⚠️ Delete document?")
                                with c2:
                                    if st.button("✅", key=f"confirm_yes_doc_{recording}"):
                                        try:
                                            doc_path = st.session_state.get(f"output_file_{recording}")
                                            if doc_path and os.path.exists(doc_path):
                                                os.remove(doc_path)
                                            st.session_state[f"confirm_del_doc_{recording}"] = False
                                            st.rerun()
                                        except Exception as e:
                                            st.error(f"{e}")
                        
                        except Exception as e:
                            progress_bar.progress(0)
                            progress_placeholder.error(f"❌ Error: {str(e)}")
                            st.session_state.processing_status[recording] = "error"
                    
                    # Show completion section when processing is done (persists across reruns)
                    if st.session_state.processing_status.get(recording) == "complete":
                        st.markdown("---")
                        st.success(f"✅ **Processing Complete:** {recording}")
                        
                        # Get stored paths
                        doc_path = st.session_state.get(f"output_file_{recording}")
                        vid_path = st.session_state.get(f"video_file_{recording}", file_path)
                        
                        # Ensure doc path is set (recalculate if needed)
                        if not doc_path:
                            video_basename = os.path.splitext(recording)[0]
                            possible_path_1 = os.path.join(recordings_dir, f"{video_basename}.docx")
                            possible_path_2 = os.path.join(
                                os.path.dirname(os.path.dirname(__file__)),
                                "outputs",
                                f"{video_basename}.docx"
                            )
                            
                            if os.path.exists(possible_path_1):
                                doc_path = possible_path_1
                            elif os.path.exists(possible_path_2):
                                doc_path = possible_path_2
                            else:
                                doc_path = possible_path_1
                            
                            st.session_state[f"output_file_{recording}"] = doc_path
                        
                        # Action buttons row REMOVED - Using main row buttons instead
                        pass
                        
                    # Global Confirmation Dialogs
                    if st.session_state.get(f"confirm_complete_vid_{recording}", False):
                        st.warning(f"⚠️ Are you sure you want to delete video: **{recording}**?")
                        col_conf_1, col_conf_2, col_conf_3 = st.columns([1, 1, 2])
                        with col_conf_1:
                            if st.button("✅ Yes, Delete", key=f"yes_del_vid_global_{recording}", use_container_width=True):
                                try:
                                    if os.path.exists(file_path):
                                        os.remove(file_path)
                                        st.success("Deleted!")
                                        time.sleep(0.5)
                                    st.session_state[f"confirm_complete_vid_{recording}"] = False
                                    if recording in st.session_state.processing_status:
                                        del st.session_state.processing_status[recording]
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Error: {e}")
                        with col_conf_2:
                            if st.button("❌ Cancel", key=f"no_del_vid_global_{recording}", use_container_width=True):
                                st.session_state[f"confirm_complete_vid_{recording}"] = False
                                st.rerun()

                    if st.session_state.get(f"confirm_del_doc_{recording}", False):
                        st.warning(f"⚠️ Are you sure you want to delete the document for: **{recording}**?")
                        col_conf_1, col_conf_2, col_conf_3 = st.columns([1, 1, 2])
                        with col_conf_1:
                            if st.button("✅ Yes, Delete", key=f"yes_del_doc_global_{recording}", use_container_width=True):
                                try:
                                    if os.path.exists(output_file):
                                        os.remove(output_file)
                                        st.success("Deleted!")
                                        time.sleep(0.5)
                                    st.session_state[f"confirm_del_doc_{recording}"] = False
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Error: {e}")
                        with col_conf_2:
                            if st.button("❌ Cancel", key=f"no_del_doc_global_{recording}", use_container_width=True):
                                st.session_state[f"confirm_del_doc_{recording}"] = False
                                st.rerun()

                    st.markdown("---")
        else:
            st.info("📭 No recordings found. Create recordings using the Live Recording tab!")
    else:
        st.info("📁 Recordings folder not found. Start recording to create it!")


# ========================================
# TAB 2: OFFLINE SETTINGS (Renamed from Process Recordings)
# ========================================
if st.session_state.selected_tab == "⚙️ Offline Settings":
    st.subheader("⚙️ Offline Processing Settings")
    st.info("Configure how recordings should be processed (applied when you click 'Process' in Live & Files tab)")
    
    # Load default settings from settings.json for UI initialization
    try:
        main_config_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "config",
            "settings.json"
        )
        with open(main_config_path, 'r') as f:
            main_config = json.load(f)
    except Exception as e:
        main_config = {}  # Fallback
        st.error(f"Failed to load settings.json: {e}")
    
    # Full Processing Settings
    with st.expander("⚙️ Processing Settings", expanded=True):
        proc_col1, proc_col2 = st.columns(2)
        
        with proc_col1:
            # Transcription Engine Selection
            st.markdown("**🎙️ Transcription Engine:**")
            
            proc_transcription_engine = st.radio(
                "Select Engine",
                ["Whisper (Offline)", "Google Speech (Cloud)"],
                key="proc_trans_engine",
                help="Whisper: Offline, multiple models | Google: Cloud-based, requires internet",
                on_change=save_ui_state
            )
            
            # Whisper model selection
            if proc_transcription_engine == "Whisper (Offline)":
                st.markdown("**Whisper Model:**")
                
                try:
                    from live_recorder.model_manager import WhisperModelManager
                    proc_model_manager = WhisperModelManager()
                    proc_models_info = proc_model_manager.get_all_models_info()
                    
                    proc_model_options = []
                    proc_model_labels = []
                    for model in proc_models_info:
                        status_icon = "✅" if model["downloaded"] else "⬇️"
                        label = f"{status_icon} {model['name']} ({model['size']}) - Speed: {model['speed']}, Quality: {model['quality']}"
                        proc_model_options.append(model["name"])
                        proc_model_labels.append(label)
                    
                    # Calculate current index to prevent selection reset issues
                    current_model_sel = st.session_state.get("proc_whisper_model", "base")
                    try:
                        current_index = proc_model_options.index(current_model_sel)
                    except ValueError:
                        current_index = 1 # Default to base if not found

                    proc_selected_model = st.selectbox(
                        "Select Model",
                        options=proc_model_options,
                        format_func=lambda x: proc_model_labels[proc_model_options.index(x)],
                        index=current_index,
                        key="proc_whisper_model",
                        help="Models marked with ⬇️ will be downloaded when first used",
                        on_change=save_ui_state
                    )
                    
                    proc_model_info = proc_model_manager.get_model_info(proc_selected_model)
                    if proc_model_info["downloaded"]:
                        st.success(f"✅ Model '{proc_selected_model}' is ready to use")
                    else:
                        st.warning(f"⬇️ Model '{proc_selected_model}' will be downloaded on first use")
                        
                except Exception as e:
                    proc_selected_model = st.selectbox(
                        "Whisper Model",
                        ["tiny", "base", "small", "medium", "large-v3"],
                        index=1,
                        key="proc_whisper_model_fallback"
                    )

                # Language Selection for Whisper (Processing)
                st.markdown("**Language:**")
                proc_language_options_whisper = {
                    "auto": "Auto-detect",
                    "en": "English",
                    "hi": "Hindi",
                    "mr": "Marathi",
                    "es": "Spanish",
                    "fr": "French",
                    "de": "German",
                    "ja": "Japanese",
                    "zh": "Chinese",
                    "ar": "Arabic"
                }
                
                # Load current setting from offline_processing mode
                current_proc_lang = main_config.get("modes", {}).get("offline_processing", {}).get("transcription", {}).get("language", "auto")
                # Fallback to session state if check fails
                if current_proc_lang not in proc_language_options_whisper:
                    current_proc_lang = "auto"

                proc_selected_lang = st.selectbox(
                    "Transcription Language",
                    options=list(proc_language_options_whisper.keys()),
                    format_func=lambda x: proc_language_options_whisper[x],
                    index=list(proc_language_options_whisper.keys()).index(current_proc_lang),
                    key="proc_whisper_language",
                    help="Select specific language or leave as Auto-detect",
                    on_change=save_ui_state
                )
                
                # Update config directly
                if "modes" not in main_config: main_config["modes"] = {}
                if "offline_processing" not in main_config["modes"]: main_config["modes"]["offline_processing"] = {}
                if "transcription" not in main_config["modes"]["offline_processing"]: main_config["modes"]["offline_processing"]["transcription"] = {}
                main_config["modes"]["offline_processing"]["transcription"]["language"] = proc_selected_lang

            else:
                # Google Speech
                st.info("☁️ **Google Speech Recognition** - Cloud-based")
                proc_language_options = {
                    "en-US": "English (US)", "en-GB": "English (UK)",
                    "hi-IN": "Hindi", "mr-IN": "Marathi",
                    "es-ES": "Spanish", "fr-FR": "French"
                }
                proc_selected_language = st.selectbox(
                    "Language",
                    options=list(proc_language_options.keys()),
                    format_func=lambda x: proc_language_options[x],
                    index=0,
                    key="proc_google_lang"
                )
            
            # Output Format
            st.markdown("---")
            st.markdown("**📄 Output Format:**")
            
            proc_format_options = ["DOCX (Word)", "PDF", "HTML", "Markdown", "JSON"]
            
            proc_output_format = st.selectbox(
                "Document Format",
                proc_format_options,
                key="proc_output_format",
                help="Choose output format for generated documents",
                on_change=save_ui_state
            )
            
            # Format info
            proc_format_details = {
                "DOCX (Word)": ("~500 KB", "Best", "Rich formatting, professional"),
                "PDF": ("~150 KB", "Best", "Portable, printable"),
                "HTML": ("~50 KB", "Good", "Web-friendly, interactive"),
                "Markdown": ("~25 KB", "Good", "Tiny, GitHub-friendly"),
                "JSON": ("~40 KB", "N/A", "Structured, programmatic")
            }
            if proc_output_format in proc_format_details:
                size, quality, features = proc_format_details[proc_output_format]
                st.caption(f"📏 Size: {size} | ⭐ Quality: {quality}")
                st.caption(f"🎯 {features}")
        
        with proc_col2:
            # Screenshot Mode
            st.markdown("**📸 Screenshot Capture:**")
            
            proc_screenshot_mode = st.radio(
                "Screenshot Mode",
                [
                    "🧠 Smart Only (Change Detection)",
                    "⏱️ Interval Only (Every X Seconds)",
                    "🔄 Smart + Interval (Both)"
                ],
                key="proc_screenshot_mode",
                help="Smart: Captures only when screen changes | Interval: Fixed intervals | Both: Maximum coverage",
                on_change=save_ui_state
            )
            
            if "Smart" in proc_screenshot_mode:
                proc_smart_sensitivity = st.slider(
                    "Smart Detection Sensitivity",
                    min_value=1, max_value=20,
                    value=config.get("modes", {}).get("live_recording", {}).get("smart_threshold", 8),
                    key="proc_smart_sensitivity",
                    help="Lower = more sensitive (more screenshots)"
                )
                st.caption(f"Current: {proc_smart_sensitivity} (Hamming distance threshold)")
            
            if "Smart Only" in proc_screenshot_mode:
                st.info("🧠 **Smart Mode:** Only captures when screen content changes significantly.")
            elif "Interval Only" in proc_screenshot_mode:
                st.info("⏱️ **Interval Mode:** Captures at fixed intervals.")
            else:
                st.success("🔄 **Both Modes:** Maximum coverage.")
            
            # Screenshot Inclusion Option (moved above OCR)
            st.markdown("---")
            st.markdown("**📷 Screenshot Options:**")
            
            proc_include_screenshots = st.checkbox(
                "Include Screenshots in Document",
                key="proc_include_screenshots",
                help="Include captured screenshots in the output document",
                on_change=save_ui_state
            )
            
            if proc_include_screenshots:
                st.success("📷 Screenshots will be embedded in the document")
            else:
                st.info("📝 Text-only document (smaller file size)")
            
            # OCR Settings
            st.markdown("---")
            st.markdown("**🔤 OCR (Text Extraction):**")
            
            proc_ocr_enabled = st.checkbox(
                "Enable OCR",
                key="proc_ocr_enabled",
                help="Extract text from screenshots using OCR",
                on_change=save_ui_state
            )
            
            if proc_ocr_enabled:
                proc_ocr_langs = st.multiselect(
                    "OCR Languages",
                    options=["en", "hi", "mr", "es", "fr", "de", "ja", "zh"],
                    key="proc_ocr_langs",
                    on_change=save_ui_state
                )
                st.success("✅ OCR enabled - text will be extracted from screenshots")
            else:
                st.info("💡 Enable to extract text from screenshots")
            
            # GPU Settings
            st.markdown("---")
            st.markdown("**🎮 GPU / Hardware Acceleration:**")
            
            # Detect available GPU acceleration
            cuda_available = False
            qsv_available = False
            
            # Check NVIDIA CUDA
            try:
                import subprocess
                result = subprocess.run(['nvidia-smi'], capture_output=True, timeout=5)
                cuda_available = result.returncode == 0
            except:
                pass
            
            # Check Intel QSV (check for Intel GPU)
            try:
                import subprocess
                # Check for Intel graphics
                result = subprocess.run(
                    ['wmic', 'path', 'win32_VideoController', 'get', 'name'],
                    capture_output=True, text=True, timeout=5
                )
                if 'Intel' in result.stdout:
                    qsv_available = True
            except:
                pass
            
            # Build GPU options with availability status
            cuda_status = "✅" if cuda_available else "❌"
            qsv_status = "✅" if qsv_available else "❌"
            
            proc_gpu_options = {
                "auto": "🔄 Auto (Recommended)",
                "cuda": f"{cuda_status} NVIDIA CUDA",
                "qsv": f"{qsv_status} Intel Quick Sync",
                "cpu": "✅ CPU Only"
            }
            
            gpu_keys = list(proc_gpu_options.keys())
            proc_gpu_mode = st.selectbox(
                "Acceleration Mode",
                options=gpu_keys,
                format_func=lambda x: proc_gpu_options[x],
                key="proc_gpu_mode",
                help="Select hardware acceleration for video processing. ✅ = Available, ❌ = Not detected",
                on_change=save_ui_state
            )
            
            # Show status based on selection
            if proc_gpu_mode == "cuda":
                if cuda_available:
                    st.success("✅ **NVIDIA CUDA** - Detected and ready to use")
                else:
                    st.error("❌ **NVIDIA CUDA** - Not detected. Install NVIDIA drivers or select another option.")
            elif proc_gpu_mode == "qsv":
                if qsv_available:
                    st.success("✅ **Intel Quick Sync** - Detected and ready to use")
                else:
                    st.error("❌ **Intel Quick Sync** - Not detected. Requires Intel CPU with integrated graphics.")
            elif proc_gpu_mode == "cpu":
                st.info("✅ **CPU Only** - Always available, slower but reliable")
            else:
                # Auto mode
                if cuda_available:
                    st.success("🔄 **Auto** - Will use NVIDIA CUDA (detected)")
                elif qsv_available:
                    st.info("🔄 **Auto** - Will use Intel Quick Sync (detected)")
                else:
                    st.info("🔄 **Auto** - Will use CPU processing")
    
    # (Recordings list moved to Tab 1)

# ========================================
# TAB 3: UPLOAD MP4
# ========================================
if st.session_state.selected_tab == "📤 Upload MP4":
    st.subheader("📤 Upload & Process Video File")
    
    # Show storage location
    st.info("📁 **Upload Location:** `live_recorder/uploads/`")
    st.info("📄 **Output Location:** `outputs/` (main project folder)")
    
    # Show supported formats
    supported_formats = config["modes"]["mp4_upload"]["allowed_formats"]
    format_display = ", ".join([f.upper().replace('.', '') for f in supported_formats])
    st.success(f"✅ **Supported Formats:** {format_display}")
    
    uploaded_file = st.file_uploader(
        "Choose video file or drag-and-drop",
        type=[ext.replace('.', '') for ext in supported_formats],
        help=f"Supported: {format_display}"
    )
    
    if uploaded_file:
        file_size_mb = uploaded_file.size / (1024 * 1024)
        
        col_info1, col_info2 = st.columns(2)
        with col_info1:
            st.metric("📁 File", uploaded_file.name)
        with col_info2:
            st.metric("💾 Size", f"{file_size_mb:.2f} MB")
        
        if file_size_mb > config["modes"]["mp4_upload"]["max_file_size_mb"]:
            st.error(f"❌ File too large! Max: {config['modes']['mp4_upload']['max_file_size_mb']} MB")
        else:
            # Create uploads directory
            uploads_dir = os.path.join(os.path.dirname(__file__), "uploads")
            os.makedirs(uploads_dir, exist_ok=True)
            
            temp_path = os.path.join(uploads_dir, uploaded_file.name)
            
            if st.button("🚀 Process Video", type="primary", use_container_width=True):
                # Progress container
                progress_container = st.container()
                
                with progress_container:
                    # Step 1: Upload
                    with st.spinner("📤 Uploading file..."):
                        with open(temp_path, "wb") as f:
                            f.write(uploaded_file.getbuffer())
                        st.success(f"✅ Uploaded to: `{temp_path}`")
                        time.sleep(0.5)
                    
                    # Step 2: Process
                    st.markdown("---")
                    st.subheader("🔄 Processing Video")
                    
                    status_placeholder = st.empty()
                    progress_bar = st.progress(0)
                    
                    try:
                        # Import main pipeline
                        sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
                        from src.documenter import VideoDocumenter
                        from src.utils import setup_logging
                        
                        # Load main config
                        main_config_path = os.path.join(
                            os.path.dirname(os.path.dirname(__file__)),
                            "config",
                            "settings.json"
                        )
                        with open(main_config_path, 'r') as f:
                            main_config = json.load(f)
                        
                        # Apply UI settings to config
                        main_config["ocr_enabled"] = st.session_state.get("proc_ocr_enabled", True)
                        main_config["ocr_languages"] = st.session_state.get("proc_ocr_langs", ["en"])
                        
                        # Apply output format setting
                        if "processing" not in main_config:
                            main_config["processing"] = {}
                        main_config["processing"]["include_screenshots"] = st.session_state.get("proc_include_screenshots", True)
                        
                        # Setup logging
                        log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
                        os.makedirs(log_dir, exist_ok=True)
                        logger = setup_logging(os.path.join(log_dir, "live_recorder.log"))
                        
                        # Create documenter
                        status_placeholder.info("🎬 Initializing video processor...")
                        progress_bar.progress(10)
                        
                        documenter = VideoDocumenter(main_config)
                        
                        # Process video
                        status_placeholder.info("📹 Extracting screenshots...")
                        progress_bar.progress(30)
                        
                        status_placeholder.info("🎙️ Transcribing audio (this may take a while)...")
                        progress_bar.progress(50)
                        
                        # Process the video
                        documenter.process_video_optimized(temp_path)
                        
                        progress_bar.progress(100)
                        status_placeholder.success("✅ Processing complete!")
                        
                        # Show output location
                        video_basename = os.path.splitext(uploaded_file.name)[0]
                        output_file = os.path.join(
                            os.path.dirname(os.path.dirname(__file__)),
                            "outputs",
                            f"{video_basename}.docx"
                        )
                        
                        st.markdown("---")
                        st.success(f"🎉 **Documentation Generated!**")
                        st.info(f"📄 **Output:** `{output_file}`")
                        
                        # Buttons
                        col_btn1, col_btn2, col_btn3 = st.columns(3)
                        
                        with col_btn1:
                            if st.button("📂 Open Outputs Folder", use_container_width=True):
                                outputs_dir = os.path.dirname(output_file)
                                if os.path.exists(outputs_dir):
                                    os.startfile(outputs_dir)
                        
                        with col_btn2:
                            if st.button("📄 Open Document", use_container_width=True):
                                if os.path.exists(output_file):
                                    os.startfile(output_file)
                                else:
                                    st.warning("File not found!")
                        
                        with col_btn3:
                            if st.button("🗑️ Delete Upload", use_container_width=True):
                                if os.path.exists(temp_path):
                                    os.remove(temp_path)
                                    st.success("✅ Upload deleted")
                                    st.rerun()
                        
                    except Exception as e:
                        progress_bar.progress(0)
                        status_placeholder.error(f"❌ Error: {str(e)}")
                        st.error(f"""
                        **Processing failed!**
                        
                        Error: {str(e)}
                        
                        Check `logs/live_recorder.log` for details.
                        """)
                        
                        # Show error details
                        with st.expander("🐛 Error Details"):
                            st.code(str(e))
            
            # Show existing uploads
            st.markdown("---")
            st.subheader("📋 Uploaded Files")
            
            if os.path.exists(uploads_dir):
                uploads = [f for f in os.listdir(uploads_dir) if f.endswith(tuple(config["modes"]["mp4_upload"]["allowed_formats"]))]
                
                if uploads:
                    for upload_file in uploads:
                        file_path = os.path.join(uploads_dir, upload_file)
                        file_size = os.path.getsize(file_path) / (1024 * 1024)
                        
                        col1, col2, col3 = st.columns([3, 1, 1])
                        with col1:
                            st.text(f"📁 {upload_file}")
                        with col2:
                            st.text(f"{file_size:.2f} MB")
                        with col3:
                            if st.button("🗑️", key=f"del_{upload_file}"):
                                os.remove(file_path)
                                st.rerun()
                else:
                    st.info("No uploaded files yet")
            else:
                st.info("Upload folder will be created on first upload")

# Footer
st.markdown("---")

# === FILE BROWSER SECTION ===
st.header("📂 Files & Documents")

tab1, tab2 = st.tabs(["🎥 Recordings", "📄 Documents"])

# Tab 1: Recordings
with tab1:
    st.subheader("📹 Saved Recordings")
    
    recordings_dir = os.path.join(os.path.dirname(__file__), "recordings")
    
    if os.path.exists(recordings_dir):
        # Get all MP4 files
        recordings = [f for f in os.listdir(recordings_dir) if f.endswith('.mp4')]
        
        if recordings:
            st.info(f"📁 **Location:** `{recordings_dir}`")
            st.markdown(f"**Total Recordings:** {len(recordings)}")
            
            # Sort by modification time (newest first)
            recordings.sort(key=lambda x: os.path.getmtime(os.path.join(recordings_dir, x)), reverse=True)
            
            for recording in recordings:
                file_path = os.path.join(recordings_dir, recording)
                file_size = os.path.getsize(file_path) / (1024 * 1024)  # MB
                file_time = datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%Y-%m-%d %H:%M:%S")
                
                # Check if screenshots folder exists
                screenshots_folder = os.path.join(recordings_dir, f"screenshots_{recording.replace('meeting_', '').replace('.mp4', '')}")
                has_screenshots = os.path.exists(screenshots_folder)
                screenshot_count = len([f for f in os.listdir(screenshots_folder) if f.endswith('.png')]) if has_screenshots else 0
                
                with st.container():
                    col1, col2, col3, col4, col5, col6, col7 = st.columns([3, 1, 1, 1, 1, 0.7, 0.7])
                    
                    with col1:
                        st.markdown(f"**🎥 {recording}**")
                        st.caption(f"📅 {file_time} | 💾 {file_size:.2f} MB | 📸 {screenshot_count} screenshots")
                    
                    with col2:
                        if st.button("▶️ Play", key=f"play_{recording}", use_container_width=True):
                            os.startfile(file_path)
                    
                    with col3:
                        if st.button("🚀 Process", key=f"process_{recording}", use_container_width=True):
                            # Process this recording
                            st.markdown("---")
                            st.subheader(f"🔄 Processing {recording}")
                            
                            status_placeholder = st.empty()
                            progress_bar = st.progress(0)
                            
                            try:
                                # Import main pipeline
                                sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
                                from src.documenter import VideoDocumenter
                                from src.utils import setup_logging
                                
                                # Load main config
                                main_config_path = os.path.join(
                                    os.path.dirname(os.path.dirname(__file__)),
                                    "config",
                                    "settings.json"
                                )
                                with open(main_config_path, 'r') as f:
                                    main_config = json.load(f)
                                
                                # Setup logging
                                log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
                                os.makedirs(log_dir, exist_ok=True)
                                logger = setup_logging(os.path.join(log_dir, "live_recorder.log"))
                                
                                # Create documenter
                                status_placeholder.info("🎬 Initializing video processor...")
                                progress_bar.progress(10)
                                
                                documenter = VideoDocumenter(main_config)
                                
                                # Process video
                                status_placeholder.info("📹 Extracting screenshots...")
                                progress_bar.progress(30)
                                
                                status_placeholder.info("🎙️ Transcribing audio...")
                                progress_bar.progress(50)
                                
                                # Ensure absolute path for FFmpeg compatibility
                                absolute_file_path = os.path.normpath(os.path.abspath(file_path))
                                
                                # Process the recording
                                documenter.process_video_optimized(absolute_file_path)
                                
                                progress_bar.progress(100)
                                status_placeholder.success("✅ Processing complete!")
                                
                                # Show output
                                video_basename = os.path.splitext(recording)[0]
                                output_file = os.path.join(
                                    os.path.dirname(os.path.dirname(__file__)),
                                    "outputs",
                                    f"{video_basename}.docx"
                                )
                                
                                st.markdown("---")
                                st.success(f"🎉 **Documentation Generated!**")
                                st.info(f"📄 **Document:** `{os.path.basename(output_file)}`")
                                st.info(f"📁 **Location:** `{output_file}`")
                                
                                # Action buttons in columns
                                col_action1, col_action2, col_action3, col_action4, col_action5 = st.columns(5)
                                
                                with col_action1:
                                    if st.button("📄 Open Document", key=f"open_doc_{recording}", use_container_width=True):
                                        if os.path.exists(output_file):
                                            os.startfile(output_file)
                                        else:
                                            st.error("Document not found!")
                                
                                with col_action2:
                                    if st.button("📂 Open Folder", key=f"open_folder_{recording}", use_container_width=True):
                                        outputs_dir = os.path.dirname(output_file)
                                        if os.path.exists(outputs_dir):
                                            os.startfile(outputs_dir)
                                
                                with col_action3:
                                    # Download button
                                    if os.path.exists(output_file):
                                        with open(output_file, 'rb') as f:
                                            st.download_button(
                                                label="⬇️ Download",
                                                data=f,
                                                file_name=os.path.basename(output_file),
                                                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                                key=f"download_doc_{recording}",
                                                use_container_width=True
                                            )
                                
                                with col_action4:
                                    if st.button("🗑️ Del Video", key=f"del_vid_{recording}", use_container_width=True):
                                        st.session_state[f"confirm_del_vid_{recording}"] = True
                                
                                with col_action5:
                                    if st.button("🗑️ Del Doc", key=f"del_document_{recording}", use_container_width=True):
                                        st.session_state[f"confirm_del_document_{recording}"] = True
                                
                                # Deletion confirmations
                                if st.session_state.get(f"confirm_del_vid_{recording}", False):
                                    st.warning(f"⚠️ Delete video: **{recording}**?")
                                    col_c1, col_c2 = st.columns(2)
                                    with col_c1:
                                        if st.button("✅ Yes", key=f"yes_vid_{recording}", type="primary"):
                                            try:
                                                os.remove(video_file)
                                                st.success("Video deleted!")
                                                st.session_state[f"confirm_del_vid_{recording}"] = False
                                                time.sleep(1)
                                                st.rerun()
                                            except Exception as e:
                                                st.error(f"Error: {e}")
                                    with col_c2:
                                        if st.button("❌ No", key=f"no_vid_{recording}"):
                                            st.session_state[f"confirm_del_vid_{recording}"] = False
                                            st.rerun()
                                
                                if st.session_state.get(f"confirm_del_document_{recording}", False):
                                    st.warning("⚠️ Delete document?")
                                    col_c1, col_c2 = st.columns(2)
                                    with col_c1:
                                        if st.button("✅ Yes", key=f"yes_doc_{recording}", type="primary"):
                                            try:
                                                if os.path.exists(output_file):
                                                    os.remove(output_file)
                                                    st.success("Document deleted!")
                                                st.session_state[f"confirm_del_document_{recording}"] = False
                                                time.sleep(1)
                                                st.rerun()
                                            except Exception as e:
                                                st.error(f"Error: {e}")
                                    with col_c2:
                                        if st.button("❌ No", key=f"no_doc_{recording}"):
                                            st.session_state[f"confirm_del_document_{recording}"] = False
                                            st.rerun()
                                
                                # Show link to documents tab
                                st.info("💡 You can also find all documents in the **📄 Documents** tab below")
                            
                            except Exception as e:
                                progress_bar.progress(0)
                                status_placeholder.error(f"❌ Error: {str(e)}")
                                st.error(f"Processing failed: {str(e)}")
                    
                    with col4:
                        if st.button("📂 Folder", key=f"folder_{recording}", use_container_width=True):
                            os.startfile(recordings_dir)
                    
                    with col5:
                        # Check if document exists for this recording
                        video_basename = os.path.splitext(recording)[0]
                        
                        # Check in recordings folder first (where they're actually saved)
                        output_file_local = os.path.join(recordings_dir, f"{video_basename}.docx")
                        
                        # Also check outputs folder
                        output_file_outputs = os.path.join(
                            os.path.dirname(os.path.dirname(__file__)),
                            "outputs",
                            f"{video_basename}.docx"
                        )
                        
                        # Use whichever exists
                        if os.path.exists(output_file_local):
                            output_file = output_file_local
                        elif os.path.exists(output_file_outputs):
                            output_file = output_file_outputs
                        else:
                            output_file = None
                        
                        if output_file:
                            if st.button("📄 Open Doc", key=f"opendoc_{recording}", use_container_width=True):
                                os.startfile(output_file)
                        else:
                            st.button("📄 No Doc", key=f"nodoc_{recording}", use_container_width=True, disabled=True)
                    
                    with col6:
                        # Delete Video button
                        if st.button("🗑️Vid", key=f"delvid_{recording}", use_container_width=True):
                            st.session_state[f"confirm_delvid_{recording}"] = True
                    
                    with col7:
                        # Delete Document button
                        if output_file:
                            if st.button("🗑️Doc", key=f"deldoc_{recording}", use_container_width=True):
                                st.session_state[f"confirm_deldoc_{recording}"] = True
                        else:
                            st.button("🗑️Doc", key=f"deldocna_{recording}", use_container_width=True, disabled=True)
                    
                    # Confirmations - compact inline style
                    if st.session_state.get(f"confirm_delvid_{recording}", False):
                        c1, c2, c3, c4 = st.columns([5, 0.5, 0.5, 4])
                        with c1:
                            st.caption(f"⚠️ Delete video **{recording}**?")
                        with c2:
                            if st.button("✅", key=f"yesdelvid_{recording}"):
                                try:
                                    os.remove(file_path)
                                    if has_screenshots:
                                        import shutil
                                        shutil.rmtree(screenshots_folder)
                                    st.session_state[f"confirm_delvid_{recording}"] = False
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"{e}")
                        with c3:
                            if st.button("❌", key=f"nodelvid_{recording}"):
                                st.session_state[f"confirm_delvid_{recording}"] = False
                                st.rerun()
                    
                    if st.session_state.get(f"confirm_deldoc_{recording}", False):
                        c1, c2, c3, c4 = st.columns([5, 0.5, 0.5, 4])
                        with c1:
                            st.caption(f"⚠️ Delete document for **{recording}**?")
                        with c2:
                            if st.button("✅", key=f"yesdeldoc_{recording}"):
                                try:
                                    if output_file and os.path.exists(output_file):
                                        os.remove(output_file)
                                    st.session_state[f"confirm_deldoc_{recording}"] = False
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"{e}")
                        with c3:
                            if st.button("❌", key=f"nodeldoc_{recording}"):
                                st.session_state[f"confirm_deldoc_{recording}"] = False
                                st.rerun()
                    
                    st.markdown("---")
        else:
            st.info("📭 No recordings yet. Start recording to create one!")
    else:
        st.info("📁 Recordings folder will be created when you start your first recording.")

# Tab 2: Documents
with tab2:
    st.subheader("📄 Generated Documents")
    
    outputs_dir = os.path.join(os.path.dirname(__file__), "..", "outputs")
    
    if os.path.exists(outputs_dir):
        # Get all DOCX files
        documents = [f for f in os.listdir(outputs_dir) if f.endswith('.docx')]
        
        if documents:
            st.info(f"📁 **Location:** `{outputs_dir}`")
            st.markdown(f"**Total Documents:** {len(documents)}")
            
            # Sort by modification time (newest first)
            documents.sort(key=lambda x: os.path.getmtime(os.path.join(outputs_dir, x)), reverse=True)
            
            for document in documents:
                file_path = os.path.join(outputs_dir, document)
                file_size = os.path.getsize(file_path) / 1024  # KB
                file_time = datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%Y-%m-%d %H:%M:%S")
                
                # Check if corresponding screenshot folder exists
                doc_base = os.path.splitext(document)[0]
                screenshot_folder = os.path.join(outputs_dir, doc_base)
                has_screenshots = os.path.exists(screenshot_folder)
                screenshot_count = len([f for f in os.listdir(screenshot_folder) if f.endswith('.png')]) if has_screenshots else 0
                
                with st.container():
                    col1, col2, col3, col4, col5 = st.columns([3, 1, 1, 1, 1])
                    
                    with col1:
                        st.markdown(f"**📄 {document}**")
                        st.caption(f"📅 {file_time} | 💾 {file_size:.2f} KB | 📸 {screenshot_count} images")
                    
                    with col2:
                        if st.button("📖 Open", key=f"open_doc_{document}", use_container_width=True):
                            os.startfile(file_path)
                    
                    with col3:
                        if st.button("📂 Folder", key=f"folder_doc_{document}", use_container_width=True):
                            os.startfile(outputs_dir)
                    
                    with col4:
                        # Download button
                        with open(file_path, 'rb') as f:
                            st.download_button(
                                label="⬇️ Download",
                                data=f,
                                file_name=document,
                                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                key=f"download_{document}",
                                use_container_width=True
                            )
                    
                    with col5:
                        if st.button("🗑️", key=f"del_doc_{document}", use_container_width=True):
                            try:
                                os.remove(file_path)
                                # Delete screenshot folder if exists
                                if has_screenshots:
                                    import shutil
                                    shutil.rmtree(screenshot_folder)
                                st.success(f"Deleted: {document}")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Error: {e}")
                    
                    st.markdown("---")
        else:
            st.info("📭 No documents yet. Process a video to generate documentation!")
    else:
        st.info("📁 Outputs folder will be created when you process your first video.")

st.markdown("---")

# Footer
st.markdown("---")
st.markdown("""
### 💡 Quick Guide

**Live Recording:**
1. Configure settings above
2. Click "Start Recording"
3. Join your meeting and share screen
4. Click "Stop" when done
5. Documentation generated automatically

**Upload MP4:**
1. Select file or drag-and-drop
2. Click "Process Video"
3. Wait for completion
4. Download result

**File Transfer:** Coming in Phase 2 (SCP/HTTP/FTP)
""")
