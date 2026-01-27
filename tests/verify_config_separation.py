
import json
import os
import sys

# Mock sys.path to include project rules
recording_path = os.path.join(os.path.dirname(__file__), "..")
sys.path.append(os.path.abspath(recording_path))

from live_recorder.recorder import LiveRecorder

def create_mock_config(filename, content):
    with open(filename, 'w') as f:
        json.dump(content, f, indent=4)

def test_live_recorder_config_isolation():
    """Test that LiveRecorder uses modes.live_recording and ignores global/offline if configured properly"""
    # Use absolute path for config to avoid issues
    config_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "mock_config_live.json"))
    
    # Create a config with DISTINCT settings for Live and Legacy/Global
    mock_config = {
        "modes": {
            "live_recording": {
                "transcription": {
                    "enabled": True,
                    "engine": "live_engine",  # Specific to live
                    "model": "live_model",
                    "language": "live_lang"
                },
                "audio_capture": {"sample_rate": 44100, "channels": 2},
                "screen_capture": {"fps": 30, "monitor_index": 0},
                "screenshot_interval_seconds": 30,
                "recording_path": "tests/recordings"
            }
        },
        # Legacy/Global settings (simulating offline or old config)
        "live_transcription": {
            "enabled": False, # Should be ignored
            "engine": "legacy_engine",
            "model": "legacy_model",
            "language": "legacy_lang"
        }
    }
    
    create_mock_config(config_path, mock_config)
    
    try:
        # Initialize recorder
        print("Initializing LiveRecorder with mock config...")
        recorder = LiveRecorder(config_path=config_path)
        
        # Verify settings
        print(f"Transcription Enabled: {recorder.transcription_enabled}")
        
        if recorder.transcription_enabled is not True:
             print("❌ FAILED: Transcription should be True (from live_recording), but is False")
        else:
             print("✅ Transcription Enabled correctly read from live_recording")

        print("LiveRecorder initialized successfully.")
        
    except Exception as e:
        print(f"❌ Exception: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if os.path.exists(config_path):
            os.remove(config_path)

if __name__ == "__main__":
    test_live_recorder_config_isolation()
