"""
Screen and Audio Recorder for Live Meetings
Captures screen and system audio/microphone during meetings
WITH SMART SCREENSHOT DETECTION
"""

import os
import time
import threading
import queue
import logging
from datetime import datetime
import json

try:
    import mss
    import sounddevice as sd
    import soundfile as sf
    import cv2
    import numpy as np
    import imagehash
    from PIL import Image
except ImportError as e:
    print(f"Missing dependency: {e}")
    print("Install with: pip install -r requirements_live.txt")
    raise


class LiveRecorder:
    def __init__(self, config_path="config_live.json"):
        """Initialize live recorder with configuration"""
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        # Setup logging
        log_dir = os.path.join(os.path.dirname(__file__), "..", "logs")
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, "live_recorder_activity.log")
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        self.logger.info("=" * 60)
        self.logger.info("Live Recorder Initialized")
        self.logger.info("=" * 60)
        
        self.recording = False
        self.paused = False
        self.start_time = None
        
        # Audio settings
        self.sample_rate = self.config["modes"]["live_recording"]["audio_capture"]["sample_rate"]
        self.channels = self.config["modes"]["live_recording"]["audio_capture"]["channels"]
        
        # Video settings
        self.fps = self.config["modes"]["live_recording"]["screen_capture"]["fps"]
        self.monitor_index = self.config["modes"]["live_recording"]["screen_capture"].get("monitor_index", 0)
        self.capture_mode = self.config["modes"]["live_recording"]["screen_capture"].get("capture_mode", "fullscreen")
        
        # Smart screenshot settings
        self.screenshot_interval = self.config["modes"]["live_recording"]["screenshot_interval_seconds"]
        self.last_screenshot_hash = None
        self.screenshot_count = 0
        self.screenshots_dir = None
        
        # Live transcription settings
        live_mode = self.config.get("modes", {}).get("live_recording", {})
        transcription_config = live_mode.get("transcription", {})
        
        # Fallback to legacy
        if not transcription_config:
             transcription_config = self.config.get("live_transcription", {})
             
        self.transcription_enabled = transcription_config.get("enabled", False)
        # Note: 'mode' (buffered/real-time) might still be in legacy or we need to migrate it. 
        # Assuming we migrate 'mode' to transcription config too, or fallback to legacy 'live_transcription'
        self.transcription_mode = transcription_config.get("mode", self.config.get("live_transcription", {}).get("mode", "buffered"))
        self.transcriber = None
        self.live_transcript = []
        
        # Queues for threading
        self.audio_queue = queue.Queue()
        self.frame_queue = queue.Queue()
        self.progress_queue = queue.Queue()  # For UI updates
        
        # Output paths
        self.recording_dir = self.config["modes"]["live_recording"]["recording_path"]
        os.makedirs(self.recording_dir, exist_ok=True)
        
        self.current_recording = None
        self.video_writer = None
        self.audio_data = []
        
        self.logger.info(f"Configuration loaded: FPS={self.fps}, Sample Rate={self.sample_rate}, Monitor={self.monitor_index}")
        if self.transcription_enabled:
            self.logger.info(f"Live transcription: ENABLED (mode={self.transcription_mode})")

    def update_config(self, new_config):
        """Update configuration dynamically"""
        self.config = new_config
        
        # Audio settings
        self.sample_rate = self.config["modes"]["live_recording"]["audio_capture"]["sample_rate"]
        self.channels = self.config["modes"]["live_recording"]["audio_capture"]["channels"]
        
        # Video settings
        self.fps = self.config["modes"]["live_recording"]["screen_capture"]["fps"]
        self.monitor_index = self.config["modes"]["live_recording"]["screen_capture"].get("monitor_index", 0)
        self.capture_mode = self.config["modes"]["live_recording"]["screen_capture"].get("capture_mode", "fullscreen")
        
        # Smart screenshot settings
        self.screenshot_interval = self.config["modes"]["live_recording"]["screenshot_interval_seconds"]
        
        # Live transcription settings
        live_mode = self.config.get("modes", {}).get("live_recording", {})
        transcription_config = live_mode.get("transcription", {})
        if not transcription_config:
             transcription_config = self.config.get("live_transcription", {})
             
        self.transcription_enabled = transcription_config.get("enabled", False)
        self.transcription_mode = transcription_config.get("mode", self.config.get("live_transcription", {}).get("mode", "buffered"))
        
        self.logger.info("Configuration updated dynamically")

    
    def get_available_monitors(self):
        """Get list of available monitors"""
        try:
            with mss.mss() as sct:
                monitors = []
                for i, monitor in enumerate(sct.monitors[1:], start=1):  # Skip the "All in One" monitor
                    monitors.append({
                        "index": i,
                        "width": monitor["width"],
                        "height": monitor["height"],
                        "left": monitor.get("left", 0),
                        "top": monitor.get("top", 0)
                    })
                return monitors
        except Exception as e:
            self.logger.error(f"Error getting monitors: {e}")
            return [{"index": 1, "width": 1920, "height": 1080, "left": 0, "top": 0}]
    
    def set_monitor(self, monitor_index):
        """Set which monitor to record"""
        self.monitor_index = monitor_index
        self.logger.info(f"Monitor set to: {monitor_index}")
        
    def start_recording(self, window_title=None):
        """Start recording screen and audio
        
        Args:
            window_title: Optional window title for window-specific recording
        """
        if self.recording:
            return False
        
        self.logger.info("▶️ Starting new recording session...")
        
        # Store window info for region capture
        self.window_title = window_title
        self.window_region = None
        
        # If window title provided, get its coordinates
        if window_title:
            try:
                from window_selector import get_window_rect
                self.window_region = get_window_rect(window_title)
                if self.window_region:
                    self.logger.info(f"🪟 Recording window: '{window_title}'")
                    self.logger.info(f"   Region: {self.window_region['width']}x{self.window_region['height']} at ({self.window_region['left']}, {self.window_region['top']})")
                else:
                    self.logger.warning(f"⚠️ Could not get coordinates for window '{window_title}', falling back to full screen")
                    self.window_title = None
            except Exception as e:
                self.logger.error(f"Error getting window region: {e}")
                self.window_title = None
        
        self.recording = True
        self.paused = False
        self.start_time = datetime.now()
        self.screenshot_count = 0
        self.last_screenshot_hash = None
        
        # Generate filename
        timestamp = self.start_time.strftime("%Y%m%d_%H%M%S")
        self.current_recording = {
            "video": os.path.join(self.recording_dir, f"recording_{timestamp}.mp4"),
            "audio": os.path.join(self.recording_dir, f"recording_{timestamp}.wav"),
            "combined": os.path.join(self.recording_dir, f"meeting_{timestamp}.mp4")
        }
        
        # Create screenshots directory
        self.screenshots_dir = os.path.join(self.recording_dir, f"screenshots_{timestamp}")
        os.makedirs(self.screenshots_dir, exist_ok=True)
        
        self.logger.info(f"📁 Output files:")
        self.logger.info(f"   Video: {self.current_recording['combined']}")
        self.logger.info(f"   Screenshots: {self.screenshots_dir}")
        
        # Start live transcription if enabled
        if self.transcription_enabled:
            try:
                from realtime_transcription import RealtimeTranscriber
                # Get settings from modes.live_recording
                live_mode = self.config.get("modes", {}).get("live_recording", {})
                transcription_config = live_mode.get("transcription", {})
                
                # Check legacy if not found
                if not transcription_config:
                    transcription_config = self.config.get("live_transcription", {})
                    
                model = transcription_config.get("whisper_model", transcription_config.get("model", "base"))
                language = transcription_config.get("language", "en")
                self.transcriber = RealtimeTranscriber(
                    mode=self.transcription_mode,
                    model=model,
                    language=language,
                    chunk_duration=self.config.get("live_transcription", {}).get("chunk_duration_seconds", 10),
                    buffer_delay=self.config.get("live_transcription", {}).get("buffer_delay_seconds", 30)
                )
                self.transcriber.start()
                self.logger.info(f"📡 Live transcription started: {self.transcriber.get_mode_description()}")
            except Exception as e:
                self.logger.error(f"Failed to start live transcription: {e}")
                self.transcription_enabled = False
        
        #Start threads
        self.screen_thread = threading.Thread(target=self._capture_screen, daemon=True)
        self.audio_thread = threading.Thread(target=self._capture_audio, daemon=True)
        self.screenshot_thread = threading.Thread(target=self._smart_screenshot_capture, daemon=True)
        
        self.screen_thread.start()
        self.audio_thread.start()
        self.screenshot_thread.start()
        
        self.logger.info("✅ Recording started!")
        self.progress_queue.put({"type": "status", "message": "Recording started"})
        
        return True
    
    def pause_recording(self):
        """Pause recording"""
        self.paused = not self.paused
        status = "paused" if self.paused else "resumed"
        self.logger.info(f"⏸️ Recording {status}")
        self.progress_queue.put({"type": "status", "message": f"Recording {status}"})
        return self.paused
    
    def stop_recording(self):
        """Stop recording and save files"""
        if not self.recording:
            return None
        
        self.logger.info("⏹️ Stopping recording...")
        self.recording = False
        
        # Wait for threads to finish
        self.logger.info("⏳ Waiting for threads to complete...")
        time.sleep(1.5)  # Increased wait time for threads to finish
        
        # Release and finalize video writer FIRST
        if self.video_writer:
            self.logger.info("💾 Finalizing video file...")
            try:
                self.video_writer.release()
                self.logger.info("✅ Video writer released")
                
                # CRITICAL: Wait for file to be fully written
                time.sleep(1.0)
                
                # Verify video file exists and has size
                if os.path.exists(self.current_recording["video"]):
                    file_size = os.path.getsize(self.current_recording["video"])
                    self.logger.info(f"✅ Video file ready: {file_size} bytes")
                else:
                    self.logger.error("❌ Video file not found!")
            except Exception as e:
                self.logger.error(f"❌ Error releasing video: {e}")
        
        # Save audio
        if self.audio_data:
            self.logger.info(f"💾 Saving audio ({len(self.audio_data)} chunks)...")
            try:
                audio_array = np.concatenate(self.audio_data, axis=0)
                sf.write(self.current_recording["audio"], audio_array, self.sample_rate)
                self.logger.info(f"✅ Audio saved: {self.current_recording['audio']}")
            except Exception as e:
                self.logger.error(f"❌ Error saving audio: {e}")
        else:
            self.logger.warning("⚠️ No audio data captured!")
        
        # Combine audio and video
        self.logger.info("🔄 Combining audio and video...")
        try:
            self._combine_audio_video()
        except Exception as e:
            self.logger.error(f"❌ Error combining A/V: {e}")
            import traceback
            self.logger.error(traceback.format_exc())
        
        self.logger.info(f"📸 Total screenshots captured: {self.screenshot_count}")
        self.logger.info("✅ Recording stopped successfully!")
        
        result = self.current_recording.copy()
        result['screenshots_dir'] = self.screenshots_dir
        result['screenshot_count'] = self.screenshot_count
        
        self.progress_queue.put({"type": "complete", "result": result})
        
        self.current_recording = None
        self.audio_data = []
        
        return result
    
    def _capture_screen(self):
        """Capture screen frames"""
        with mss.mss() as sct:
            # Determine capture region
            if hasattr(self, 'window_region') and self.window_region:
                # Capture specific window region
                monitor = {
                    "left": self.window_region["left"],
                    "top": self.window_region["top"],
                    "width": self.window_region["width"],
                    "height": self.window_region["height"]
                }
                self.logger.info(f"📺 Capturing window region: {monitor['width']}x{monitor['height']}")
            elif self.monitor_index == 0:
                # Capture all monitors
                monitor = sct.monitors[0]
                self.logger.info(f"📺 Capturing all monitors: {monitor['width']}x{monitor['height']}")
            else:
                # Capture specific monitor
                monitor = sct.monitors[min(self.monitor_index, len(sct.monitors) - 1)]
                self.logger.info(f"📺 Capturing monitor {self.monitor_index}: {monitor['width']}x{monitor['height']}")
            
            # Initialize video writer
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            frame_size = (monitor["width"], monitor["height"])
            self.video_writer = cv2.VideoWriter(
                self.current_recording["video"],
                fourcc,
                self.fps,
                frame_size
            )
            
            frame_interval = 1.0 / self.fps
            
            while self.recording:
                if self.paused:
                    time.sleep(0.1)
                    continue
                
                frame_start = time.time()
                
                # Capture screenshot
                screenshot = sct.grab(monitor)
                frame = np.array(screenshot)
                
                # Convert BGRA to BGR
                frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
                
                # Write frame
                self.video_writer.write(frame)
                
                # Maintain FPS
                elapsed = time.time() - frame_start
                sleep_time = max(0, frame_interval - elapsed)
                time.sleep(sleep_time)
    
    def _capture_audio(self):
        """Capture system audio and/or microphone"""
        def audio_callback(indata, frames, time_info, status):
            if not self.paused and self.recording:
                self.audio_data.append(indata.copy())
        
        # Start audio stream
        with sd.InputStream(
            samplerate=self.sample_rate,
            channels=self.channels,
            callback=audio_callback
        ):
            while self.recording:
                time.sleep(0.1)
    
    def _smart_screenshot_capture(self):
        """Capture screenshots when screen content changes (smart mode)"""
        self.logger.info("📸 Smart screenshot capture thread started")
        
        last_capture_time = 0
        min_interval = 5  # Minimum 5 seconds between screenshots
        
        with mss.mss() as sct:
            monitor = sct.monitors[1]
            
            while self.recording:
                if self.paused:
                    time.sleep(0.5)
                    continue
                
                current_time = time.time()
                
                # Check if enough time has passed
                if current_time - last_capture_time < min_interval:
                    time.sleep(1)
                    continue
                
                try:
                    # Capture current screen
                    screenshot = sct.grab(monitor)
                    img = Image.frombytes('RGB', screenshot.size, screenshot.rgb)
                    
                    # Calculate perceptual hash
                    current_hash = imagehash.phash(img)
                    
                    # Check if screen content changed significantly
                    if self.last_screenshot_hash is None:
                        # First screenshot
                        should_capture = True
                        self.logger.info("📸 Capturing initial screenshot")
                    else:
                        # Compare with last screenshot
                        hash_diff = current_hash - self.last_screenshot_hash
                        should_capture = hash_diff > 5  # Threshold for change detection
                        
                        if should_capture:
                            self.logger.info(f"📸 Screen change detected (diff: {hash_diff})")
                    
                    if should_capture:
                        # Save screenshot
                        timestamp = datetime.now().strftime("%H%M%S")
                        screenshot_path = os.path.join(
                            self.screenshots_dir,
                            f"screenshot_{self.screenshot_count:04d}_{timestamp}.png"
                        )
                        
                        img.save(screenshot_path)
                        self.screenshot_count += 1
                        self.last_screenshot_hash = current_hash
                        last_capture_time = current_time
                        
                        # Log and queue progress
                        self.logger.info(f"✅ Screenshot #{self.screenshot_count} saved: {os.path.basename(screenshot_path)}")
                        self.progress_queue.put({
                            "type": "screenshot",
                            "count": self.screenshot_count,
                            "path": screenshot_path
                        })
                
                except Exception as e:
                    self.logger.error(f"Screenshot capture error: {e}")
                
                # Check interval
                time.sleep(2)
        
        self.logger.info(f"📸 Screenshot capture ended. Total: {self.screenshot_count}")
    
    def _combine_audio_video(self):
        """Combine audio and video using ffmpeg"""
        try:
            import subprocess
            import imageio_ffmpeg
            
            # Get FFmpeg binary from python package (portable)
            ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
            
            video_file = self.current_recording["video"]
            audio_file = self.current_recording["audio"]
            output_file = self.current_recording["combined"]
            
            cmd = [
                ffmpeg_exe,
                '-i', video_file,
                '-i', audio_file,
                '-c:v', 'copy',
                '-c:a', 'aac',
                '-strict', 'experimental',
                '-y',
                output_file
            ]
            
            subprocess.run(cmd, capture_output=True, check=True)
            
            # Clean up separate files
            if os.path.exists(output_file):
                if os.path.exists(video_file):
                    os.remove(video_file)
                if os.path.exists(audio_file):
                    os.remove(audio_file)
            
        except Exception as e:
            self.logger.error(f"Error combining audio/video: {e}")
            # Keep separate files if combining fails
    
    def get_duration(self):
        """Get current recording duration"""
        if not self.start_time:
            return 0
        return (datetime.now() - self.start_time).total_seconds()
    
    def get_status(self):
        """Get current recorder status"""
        return {
            "recording": self.recording,
            "paused": self.paused,
            "duration": self.get_duration() if self.recording else 0,
            "screenshot_count": self.screenshot_count,
            "output_file": self.current_recording["combined"] if self.current_recording else None
        }
    
    def get_progress_updates(self):
        """Get all progress updates from queue"""
        updates = []
        while not self.progress_queue.empty():
            try:
                updates.append(self.progress_queue.get_nowait())
            except queue.Empty:
                break
        return updates


# Test function
if __name__ == "__main__":
    recorder = LiveRecorder()
    print("Starting 10-second test recording...")
    recorder.start_recording()
    time.sleep(10)
    result = recorder.stop_recording()
    print(f"Recording saved to: {result['combined']}")
    print(f"Screenshots: {result['screenshot_count']}")
