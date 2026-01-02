"""
Live Meeting Recorder - Streamlit Web UI
Standalone module for recording meetings and generating documentation
"""

import streamlit as st
import os
import json
import time
import sys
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
with open(config_path, 'r') as f:
    config = json.load(f)

# Initialize session state
if 'recorder' not in st.session_state:
    st.session_state.recorder = LiveRecorder(config_path)
if 'recording_status' not in st.session_state:
    st.session_state.recording_status = {"recording": False, "paused": False, "duration": 0}

# Header
st.title("🎥 Live Meeting Recorder")
st.markdown("---")

# Mode selection
col_mode1, col_mode2 = st.columns(2)
with col_mode1:
    mode = st.radio(
        "Select Mode",
        ["📹 Live Recording", "📤 Upload MP4"],
        horizontal=True
    )

# === LIVE RECORDING MODE ===
if mode == "📹 Live Recording":
    
    # Settings panel
    with st.expander("⚙️ Recording Settings", expanded=True):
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
            
            transcription_engine = st.radio(
                "Select Engine",
                ["Whisper (Offline)", "Google Speech (Cloud)"],
                index=0,
                help="Whisper: Offline, multiple models | Google: Cloud-based, requires internet"
            )
            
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
                    current_model = config.get("processing", {}).get("whisper_model", "base")
                    current_index = model_options.index(current_model) if current_model in model_options else 1
                    
                    selected_model = st.selectbox(
                        "Select Model",
                        options=model_options,
                        format_func=lambda x: model_labels[model_options.index(x)],
                        index=current_index,
                        help="Models marked with ⬇️ will be downloaded when first used"
                    )
                    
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
            
            st.markdown("---")
            st.markdown("**🖥️ Screen Capture:**")
            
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
    
    # Status & Controls
    st.markdown("---")
    col_status1, col_status2, col_status3 = st.columns(3)
    
    status = st.session_state.recorder.get_status()
    
    with col_status1:
        status_icon = "🔴" if status["recording"] and not status["paused"] else "⏸️" if status["paused"] else "⏹️"
        status_text = "Recording" if status["recording"] and not status["paused"] else "Paused" if status["paused"] else "Ready"
        st.metric("Status", f"{status_icon} {status_text}")
    
    with col_status2:
        duration = int(status["duration"])
        duration_str = str(timedelta(seconds=duration))
        st.metric("Duration", duration_str)
    
    with col_status3:
        st.metric("Output", "recordings/" if status["recording"] else "N/A")
    
    # Control buttons
    st.markdown("###")
    col_btn1, col_btn2, col_btn3, col_btn4 = st.columns(4)
    
    with col_btn1:
        if not status["recording"]:
            if st.button("▶️ Start Recording", type="primary", use_container_width=True):
                # Get selected window if in window mode
                selected_window = None
                if hasattr(st.session_state, 'selected_window') and st.session_state.selected_window:
                    selected_window = st.session_state.selected_window
                
                # Start recording with window title
                if st.session_state.recorder.start_recording(window_title=selected_window):
                    st.success("✅ Recording started!")
                    st.rerun()
                else:
                    st.error("❌ Failed to start recording")
        else:
            st.button("▶️ Start Recording", disabled=True, use_container_width=True)
    
    with col_btn2:
        if status["recording"]:
            if st.button("⏸️ Pause" if not status["paused"] else "▶️ Resume", use_container_width=True):
                st.session_state.recorder.pause_recording()
                st.rerun()
        else:
            st.button("⏸️ Pause", disabled=True, use_container_width=True)
    
    with col_btn3:
        if status["recording"]:
            if st.button("⏹️ Stop Recording", use_container_width=True):
                # Stop recording
                with st.spinner("🔴 Stopping recording..."):
                    result = st.session_state.recorder.stop_recording()
                
                if result and result.get('combined'):
                    st.success(f"✅ Recording saved: {os.path.basename(result['combined'])}")
                    st.session_state.recording_result = result  # Save to session state
                    st.rerun()
        else:
            st.button("⏹️ Stop Recording", disabled=True, use_container_width=True)
    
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
    
    with col_btn4:
        recordings_dir = os.path.join(os.path.dirname(__file__), "recordings")
        if st.button("📂 Open Recordings", use_container_width=True):
            if os.path.exists(recordings_dir):
                os.startfile(recordings_dir)
            else:
                st.warning("No recordings folder yet")
    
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

# === UPLOAD MP4 MODE ===
else:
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
                    col1, col2, col3, col4, col5, col6 = st.columns([3, 1, 1, 1, 1, 1])
                    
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
                                col_action1, col_action2, col_action3 = st.columns(3)
                                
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
                        if has_screenshots:
                            if st.button("📸 Screenshots", key=f"screenshots_{recording}", use_container_width=True):
                                os.startfile(screenshots_folder)
                    
                    with col6:
                        if st.button("🗑️", key=f"del_rec_{recording}", use_container_width=True):
                            try:
                                os.remove(file_path)
                                # Delete screenshots folder if exists
                                if has_screenshots:
                                    import shutil
                                    shutil.rmtree(screenshots_folder)
                                st.success(f"Deleted: {recording}")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Error: {e}")
                    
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
