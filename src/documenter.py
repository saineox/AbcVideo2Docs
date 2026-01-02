import os
import time
import glob
import traceback
import sys
import logging
import subprocess
import shutil
from src.ocr_utils import get_ocr_handler
from src.image_utils import get_image_deduplicator
from src.text_utils import get_text_deduplicator, get_command_detector, get_transcription_filter
from src.transcription import get_transcriber, is_whisper_available
from src.region_detector import get_region_detector
from src.snapshot_manager import get_snapshot_manager
from src.progress_display import get_progress_display
from docx import Document
from docx.shared import Inches, Pt
from concurrent.futures import ProcessPoolExecutor, as_completed

try:
    import speech_recognition as sr
    import imageio_ffmpeg
except ImportError as e:
    pass

def get_ffmpeg_exe():
    return imageio_ffmpeg.get_ffmpeg_exe()

def process_single_video_wrapper(config, video_path):
    # Logging setup for worker
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - WORKER - %(levelname)s - %(message)s',
        handlers=[logging.StreamHandler(sys.stdout)]
    )
    doc = VideoDocumenter(config)
    try:
        doc.process_video_optimized(video_path)
        return (True, video_path, "Success")
    except Exception as e:
        return (False, video_path, str(e))

class VideoDocumenter:
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger("VideoDocs")
        self.input_dir = config.get("input_directory", "inputs")
        self.output_dir = config.get("output_directory", "outputs")
        self.interval = config.get("frame_interval_seconds", 60)
        self.hw_accel = config.get("hardware_acceleration", "none")
        self.ffmpeg_exe = get_ffmpeg_exe()
        
        # Initialize smart screenshot detection
        smart_config = config.get("smart_screenshots", {})
        self.smart_screenshots_enabled = smart_config.get("enabled", True)
        if self.smart_screenshots_enabled:
            try:
                from src.scene_detector import get_scene_detector
                method = smart_config.get("detection_method", "hybrid")
                sensitivity = smart_config.get("sensitivity", 0.3)
                min_interval = smart_config.get("min_interval", 5)
                max_interval = smart_config.get("max_interval", 120)
                self.scene_detector = get_scene_detector(method, sensitivity, min_interval, max_interval)
                self.logger.info(f"Smart screenshots enabled: method={method}, sensitivity={sensitivity}")
            except ImportError as e:
                self.logger.warning(f"Smart screenshots disabled - missing dependency: {e}")
                self.logger.warning("Install scikit-image for smart screenshot support: pip install scikit-image>=0.21.0")
                self.scene_detector = None
                self.smart_screenshots_enabled = False
                self.logger.info(f"Falling back to fixed-interval screenshots: {self.interval}s")
        else:
            self.scene_detector = None
            self.logger.info(f"Fixed-interval screenshots: {self.interval}s")
        
        # Initialize OCR only if enabled in settings
        self.ocr_enabled = config.get("ocr_enabled", True)
        ocr_languages = config.get("ocr_languages", ["en"])
        if self.ocr_enabled:
            self.ocr_handler = get_ocr_handler(ocr_languages)
        else:
            self.ocr_handler = None
            self.logger.info("OCR is disabled in settings.")
        
        # Initialize selective OCR and region detection
        selective_config = config.get("selective_ocr", {})
        self.selective_ocr_enabled = selective_config.get("enabled", True)
        self.detect_terminals = selective_config.get("detect_terminals", True)
        self.detect_code_blocks = selective_config.get("detect_code_blocks", True)
        self.min_region_confidence = selective_config.get("min_region_confidence", 0.7)
        self.fallback_to_full_ocr = selective_config.get("fallback_to_full_ocr", True)
        
        if self.selective_ocr_enabled and self.ocr_enabled:
            self.region_detector = get_region_detector(self.min_region_confidence)
            self.logger.info("Selective OCR enabled with region detection.")
        else:
            self.region_detector = None
        
        # Initialize deduplication utilities
        dedup_config = config.get("deduplication", {})
        self.dedup_enabled = dedup_config.get("enabled", True)
        if self.dedup_enabled:
            img_threshold = dedup_config.get("image_similarity_threshold", 0.95)
            ocr_threshold = dedup_config.get("ocr_similarity_threshold", 0.90)
            self.image_dedup = get_image_deduplicator(img_threshold)
            self.text_dedup = get_text_deduplicator(ocr_threshold)
            self.transcription_filter = get_transcription_filter(min_words=3)
        else:
            self.image_dedup = None
            self.text_dedup = None
            self.transcription_filter = None
        
        # Initialize command detection
        cmd_config = config.get("command_detection", {})
        self.cmd_detection_enabled = cmd_config.get("enabled", True)
        self.highlight_commands = cmd_config.get("highlight_commands", True)
        self.generate_cmd_index = cmd_config.get("generate_index", True)
        if self.cmd_detection_enabled:
            self.command_detector = get_command_detector()
        else:
            self.command_detector = None
        
        # Initialize transcription engine
        trans_config = config.get("transcription", {})
        self.transcription_enabled = trans_config.get("enabled", True)
        self.transcription_engine = trans_config.get("engine", "whisper")
        self.transcription_task = trans_config.get("task", "transcribe")
        whisper_model = trans_config.get("whisper_model", "base")
        
        # Speaker diarization settings
        diar_config = trans_config.get("speaker_diarization", {})
        enable_diarization = diar_config.get("enabled", False)
        
        if self.transcription_enabled:
            self.transcriber = get_transcriber(self.transcription_engine, whisper_model, enable_diarization)
            self.use_whisper = self.transcription_engine == "whisper" and is_whisper_available()
        else:
            self.transcriber = None
            self.use_whisper = False
        
        # Initialize snapshot manager
        snapshot_config = config.get("snapshot_management", {})
        self.snapshot_enabled = snapshot_config.get("enabled", True)
        self.snapshot_track_state = snapshot_config.get("track_screen_state", True)
        self.snapshot_detect_clearing = snapshot_config.get("detect_screen_clearing", True)
        self.snapshot_comparison = snapshot_config.get("snapshot_comparison", True)
        self.snapshot_include_metadata = snapshot_config.get("include_metadata", True)
        
        if self.snapshot_enabled:
            max_history = snapshot_config.get("max_snapshot_history", 3)
            clearing_threshold = snapshot_config.get("clearing_threshold", 0.8)
            self.snapshot_manager = get_snapshot_manager(max_history, clearing_threshold)
            self.logger.info("Snapshot state management enabled.")
        else:
            self.snapshot_manager = None

    def run_ffmpeg(self, args):
        cmd = [self.ffmpeg_exe]
        if self.hw_accel == "auto" or self.hw_accel == "qsv":
            # Try to add simple hwaccel arg if supported. 
        
        # Normalize all file paths in args to use proper Windows backslashes
        normalized_args = []
        for arg in args:
            if os.path.exists(arg) or (arg.endswith(('.mp4', '.wav', '.png', '.jpg')) and not arg.startswith('-')):
                # It's a file path - normalize it
                normalized_args.append(os.path.normpath(os.path.abspath(arg)))
            else:
                normalized_args.append(arg)
        
        cmd.extend(normalized_args)
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            error_msg = result.stderr
            
            # Check for specific errors
            if "moov atom not found" in error_msg or "Invalid data found" in error_msg:
                raise Exception(f"Video file is CORRUPTED. The recording was not properly finalized. Please record again and ensure you click STOP to properly save the file.\n\nFFmpeg error: {error_msg}")
            else:
                raise Exception(f"FFmpeg failed: {error_msg}")

    def extract_audio_ffmpeg(self, video_path, audio_path):
        """Extract audio from video using FFmpeg"""
        self.run_ffmpeg(["-y", "-i", video_path, "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", audio_path])

    def extract_images_ffmpeg(self, video_path, images_dir, interval):
        """
        Extract images at specified interval using ffmpeg.
        This is used for FIXED-interval mode.
        """
        video_name = os.path.splitext(os.path.basename(video_path))[0]
        out_pattern = os.path.join(images_dir, f"{video_name}_%04d.png")
        
        # fps=1/interval
        fps_filter = f"fps=1/{interval}"
        self.run_ffmpeg(["-y", "-i", video_path, "-vf", fps_filter, out_pattern])
        return out_pattern
    
    def extract_images_at_timestamps(self, video_path, images_dir, timestamps):
        """
        Extract frames at specific timestamps.
        This is used for SMART screenshot mode.
        """
        video_name = os.path.splitext(os.path.basename(video_path))[0]
        
        for idx, timestamp in enumerate(timestamps, 1):
            output_path = os.path.join(images_dir, f"{video_name}_{idx:04d}.png")
            # Use -ss to seek to exact timestamp
            self.run_ffmpeg(["-y", "-ss", str(timestamp), "-i", video_path, 
                            "-vframes", "1", output_path])
        
        self.logger.info(f"Extracted {len(timestamps)} smart screenshots")

    def transcribe_segment(self, audio_source, start_sec, duration_sec, recognizer):
        try:
            audio_data = recognizer.record(audio_source, duration=duration_sec)
            try:
                text = recognizer.recognize_google(audio_data)
                return text
            except sr.UnknownValueError:
                return "" 
            except sr.RequestError as e:
                self.logger.warning(f"API Error: {e}")
                time.sleep(1)
                return "[API Error]"
        except Exception:
            return ""

    def _get_video_duration(self, video_path):
        """Get video duration using ffprobe, with moviepy as fallback."""
        try:
            cmd = [
                self.ffmpeg_exe.replace('ffmpeg', 'ffprobe'),
                '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'default=noprint_wrappers=1:nokey=1',
                video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if result.returncode == 0 and result.stdout.strip():
                duration = int(float(result.stdout.strip()))
                self.logger.info(f"Video duration (ffprobe): {duration}s")
                return duration
            else:
                self.logger.warning(f"ffprobe failed: {result.stderr}")
                raise Exception("ffprobe failed")
        except Exception as e:
            # Fallback to moviepy
            try:
                self.logger.info("Trying moviepy for duration detection...")
                from moviepy.editor import VideoFileClip
                with VideoFileClip(video_path) as clip:
                    duration = int(clip.duration)
                    self.logger.info(f"Video duration (moviepy): {duration}s")
                    return duration
            except Exception as e2:
                self.logger.error(f"Failed to get video duration: {e}, {e2}")
                # Return None to signal we need to count images instead
                return None
    
    def _get_extracted_images(self, images_dir, video_name):
        """Count and return list of extracted image files."""
        import glob
        pattern = os.path.join(images_dir, f"{video_name}_*.png")
        images = sorted(glob.glob(pattern))
        self.logger.info(f"Found {len(images)} extracted images")
        return images
    
    def process_video_optimized(self, video_path, progress=None):
        rel_path = os.path.relpath(video_path, self.input_dir)
        subdir = os.path.dirname(rel_path)
        video_name = os.path.splitext(os.path.basename(video_path))[0]
        
        target_dir = os.path.join(self.output_dir, subdir)
        os.makedirs(target_dir, exist_ok=True)
        images_dir = os.path.join(target_dir, "images")
        os.makedirs(images_dir, exist_ok=True)

        temp_audio = os.path.join(target_dir, f"temp_{video_name}.wav")
        docx_path = os.path.join(target_dir, f"{video_name}.docx")
        
        # Progress display
        if progress:
            progress.start_video(video_name)
        
        try:
            # 1. EXTRACT IMAGES
            screenshot_timestamps = []  # Store actual timestamps for document generation
            
            if self.smart_screenshots_enabled and self.scene_detector:
                # Smart mode: Detect scene changes first
                self.logger.info("Analyzing video for scene changes...")
                if progress:
                    progress.update_stage("scene_detection", "Analyzing video frames...")
                timestamps = self.scene_detector.detect_scene_changes(video_path)
                
                if timestamps:
                    if progress:
                        progress.complete_stage("scene_detection", f"{len(timestamps)} scenes detected")
                    self.extract_images_at_timestamps(video_path, images_dir, timestamps)
                    screenshot_timestamps = timestamps  # Save for document generation
                    if progress:
                        progress.complete_stage("screenshot", f"{len(timestamps)} screenshots extracted")
                else:
                    # Fallback to fixed interval if detection fails
                    self.logger.warning("Scene detection failed, using fixed interval")
                    if progress:
                        progress.error_stage("scene_detection", "Fallback to fixed interval")
                    self.extract_images_ffmpeg(video_path, images_dir, self.interval)
                    # Generate fixed timestamps
                    screenshot_timestamps = list(range(0, duration or 300, self.interval))
                    if progress:
                        progress.complete_stage("screenshot", f"{len(screenshot_timestamps)} screenshots")
            else:
                # Fixed interval mode
                if progress:
                    progress.update_stage("screenshot", "Extracting frames...")
                self.extract_images_ffmpeg(video_path, images_dir, self.interval)
                # Generate fixed timestamps
                screenshot_timestamps = list(range(0, duration or 300, self.interval))
                if progress:
                    progress.complete_stage("screenshot", f"{len(screenshot_timestamps)} screenshots")
            
            # 2. TRANSCRIBE VIDEO
            whisper_segments = []
            google_source = None
            recognizer = None
            
            if self.use_whisper and self.transcriber:
                self.logger.info(f"Transcribing with Whisper ({self.transcription_task} mode)...")
                if progress:
                    progress.update_stage("transcription", "Processing audio with Whisper...")
                whisper_segments = self.transcriber.transcribe_video(video_path, language=None, task=self.transcription_task)
                self.logger.info(f"Transcription returned {len(whisper_segments)} segments")
                if progress:
                    progress.complete_stage("transcription", f"{len(whisper_segments)} segments")
                if whisper_segments:
                    self.logger.info(f"First segment: {whisper_segments[0]['start']:.1f}s - {whisper_segments[0]['end']:.1f}s: {whisper_segments[0]['text'][:50]}...")
                duration = self._get_video_duration(video_path)
            else:
                self.logger.info("Transcribing with Google API...")
                self.extract_audio_ffmpeg(video_path, temp_audio)
                recognizer = sr.Recognizer()
                google_source = sr.AudioFile(temp_audio)
                google_source.__enter__()
                duration = int(google_source.DURATION)
            
            # 3. BUILD DOCUMENT
            doc = Document()
            doc.add_heading(video_name, 0)
            summary_para = doc.add_paragraph()
            
            # Reset utilities
            if self.image_dedup: self.image_dedup.reset()
            if self.text_dedup: self.text_dedup.reset()
            if self.command_detector: self.command_detector.reset()
            if self.snapshot_manager: self.snapshot_manager.reset()
            
            # Stats
            total_segments = 0
            skipped_segments = 0
            total_commands = 0
            total_words = 0
            
            # 4. PROCESS SEGMENTS
            # Use actual screenshot timestamps (works for both smart and fixed modes)
            if not screenshot_timestamps:
                self.logger.error("No screenshot timestamps available")
                doc.add_paragraph("Error: No screenshots were extracted.")
                doc.save(docx_path)
                return
            
            for i, t in enumerate(screenshot_timestamps):
                idx = i + 1
                img_filename = f"{video_name}_{idx:04d}.png"
                img_path = os.path.join(images_dir, img_filename)
                
                # Calculate end time for this segment
                if i + 1 < len(screenshot_timestamps):
                    end_time = screenshot_timestamps[i + 1]
                else:
                    end_time = min(t + self.interval, duration) if duration else t + self.interval
                
                time_range = f"{int(t)}s - {int(end_time)}s"
                
                # Deduplication check
                if self.image_dedup and os.path.exists(img_path):
                    is_dup, _ = self.image_dedup.is_duplicate(img_path)
                    if is_dup:
                        skipped_segments += 1
                        continue
                
                total_segments += 1
                
                # Section header
                doc.add_heading(f"Segment {idx}: {time_range}", level=2)
                
                # Screenshot
                doc.add_heading("Screenshot", level=3)
                if os.path.exists(img_path):
                    try:
                        doc.add_picture(img_path, width=Inches(6))
                    except:
                        doc.add_paragraph("[Image Error]")
                else:
                    doc.add_paragraph("[Image Missing]")
                
                # OCR Text - Use Selective OCR if enabled
                ocr_result = None
                if self.ocr_handler and os.path.exists(img_path):
                    if self.selective_ocr_enabled and self.region_detector:
                        # Detect regions first
                        detected_regions = self.region_detector.detect_terminal_regions(img_path)
                        # Extract text with regions
                        ocr_result = self.ocr_handler.extract_text_with_regions(img_path, detected_regions)
                    else:
                        # Fallback to full OCR
                        full_text = self.ocr_handler.extract_text(img_path)
                        ocr_result = {"regions": [], "full_text": full_text}
                
                # Process OCR results
                if ocr_result:
                    # Handle region-based OCR results (terminals/code blocks)
                    if ocr_result.get("regions"):
                        for region_data in ocr_result["regions"]:
                            region_text = region_data["text"]
                            region_type = region_data["type"]
                            
                            # Apply deduplication
                            if self.text_dedup and region_text:
                                is_dup, _ = self.text_dedup.is_duplicate(region_text)
                                if is_dup:
                                    continue
                            
                            # Extract commands
                            commands = []
                            if self.command_detector:
                                commands = self.command_detector.extract_commands(region_text)
                                total_commands += len(commands)
                            
                            # Add section for detected commands
                            if commands:
                                doc.add_heading("Detected Commands", level=3)
                                doc.add_paragraph(f"Source: {region_type.replace('_', ' ').title()}", style='Intense Quote')
                                for cmd in commands:
                                    p = doc.add_paragraph()
                                    run = p.add_run(f"$ {cmd}")
                                    run.font.name = 'Consolas'
                                    run.font.size = Pt(10)
                                    run.bold = True
                                
                                # Also show full terminal output if different from commands
                                if region_text and not all(cmd in region_text for cmd in commands):
                                    doc.add_paragraph("Terminal Output:", style='Intense Quote')
                                    p = doc.add_paragraph()
                                    run = p.add_run(region_text)
                                    run.font.name = 'Consolas'
                                    run.font.size = Pt(9)
                                    run.italic = True
                            else:
                                # No commands detected, but show terminal/code text
                                doc.add_heading(f"On-Screen Text ({region_type.replace('_', ' ').title()})", level=3)
                                p = doc.add_paragraph()
                                run = p.add_run(region_text)
                                run.font.name = 'Consolas'
                                run.font.size = Pt(9)
                                run.italic = True
                    
                    # Handle full-image OCR fallback
                    elif ocr_result.get("full_text") and ocr_result["full_text"].strip():
                        ocr_text = ocr_result["full_text"]
                        
                        # Apply deduplication
                        if self.text_dedup:
                            is_dup, _ = self.text_dedup.is_duplicate(ocr_text)
                            if not is_dup:
                                doc.add_heading("OCR Text (On-Screen Content)", level=3)
                                
                                # Extract commands
                                commands = []
                                if self.command_detector:
                                    commands = self.command_detector.extract_commands(ocr_text)
                                    total_commands += len(commands)
                                
                                if commands and self.highlight_commands:
                                    doc.add_paragraph("Detected Commands:", style='Intense Quote')
                                    for cmd in commands:
                                        p = doc.add_paragraph()
                                        run = p.add_run(f"  $ {cmd}")
                                        run.font.name = 'Consolas'
                                        run.font.size = Pt(10)
                                        run.bold = True
                                
                                p = doc.add_paragraph()
                                run = p.add_run(ocr_text)
                                run.font.size = Pt(10)
                                run.italic = True
                
                # Snapshot State Tracking and Metadata
                snapshot_state = None
                if self.snapshot_manager and ocr_result:
                    # Collect all OCR text from this snapshot
                    all_ocr_text = ""
                    regions_list = []
                    
                    if ocr_result.get("regions"):
                        # Combine all region texts
                        for region_data in ocr_result["regions"]:
                            all_ocr_text += region_data.get("text", "") + "\n"
                            regions_list.append({
                                "type": region_data.get("type"),
                                "text_length": len(region_data.get("text", ""))
                            })
                    elif ocr_result.get("full_text"):
                        all_ocr_text = ocr_result["full_text"]
                    
                    # Store snapshot state
                    snapshot_state = self.snapshot_manager.store_snapshot(
                        timestamp=float(t),
                        frame_index=idx,
                        ocr_text=all_ocr_text,
                        regions_detected=regions_list,
                        image_path=img_path
                    )
                    
                    # Add snapshot metadata to document if enabled
                    if self.snapshot_include_metadata and snapshot_state:
                        doc.add_heading("Snapshot Metadata", level=3)
                        
                        # Get changes summary
                        changes_summary = self.snapshot_manager.get_changes_summary(snapshot_state)
                        
                        # Add summary paragraph
                        p = doc.add_paragraph()
                        run = p.add_run(f"📊 {changes_summary}")
                        run.font.size = Pt(9)
                        run.italic = True
                        
                        # If screen clearing detected, highlight it
                        if snapshot_state.get('cleared_detected'):
                            p = doc.add_paragraph()
                            run = p.add_run("⚠ Screen Clearing Detected - Previous content was cleared")
                            run.font.size = Pt(9)
                            run.bold = True
                            
                            # Show previous state if available
                            prev_state = self.snapshot_manager.get_previous_state(offset=2)
                            if prev_state and prev_state.get('ocr_text'):
                                doc.add_paragraph("Previous Screen Content:", style='Intense Quote')
                                p = doc.add_paragraph()
                                prev_text = prev_state['ocr_text'][:200]  # First 200 chars
                                if len(prev_state['ocr_text']) > 200:
                                    prev_text += "..."
                                run = p.add_run(prev_text)
                                run.font.name = 'Consolas'
                                run.font.size = Pt(8)
                                run.italic = True
                        
                        # Show comparison if enabled and changes exist
                        elif self.snapshot_comparison and snapshot_state.get('changes_from_previous'):
                            changes = snapshot_state['changes_from_previous']
                            
                            # Only show detailed changes if there are significant differences
                            if changes.get('similarity', 1.0) < 0.95:
                                added_count = changes.get('lines_added_count', 0)
                                removed_count = changes.get('lines_removed_count', 0)
                                
                                if added_count > 0 or removed_count > 0:
                                    p = doc.add_paragraph()
                                    change_text = f"Changes: +{added_count} lines added, -{removed_count} lines removed"
                                    run = p.add_run(change_text)
                                    run.font.size = Pt(9)
                                    
                                    # Show sample of added lines (max 3)
                                    added_lines = changes.get('added_lines', [])
                                    if added_lines:
                                        doc.add_paragraph("New Content:", style='Intense Quote')
                                        for line in added_lines[:3]:
                                            if line.strip():
                                                p = doc.add_paragraph()
                                                run = p.add_run(f"+ {line}")
                                                run.font.name = 'Consolas'
                                                run.font.size = Pt(8)
                                                run.italic = True
                                        if len(added_lines) > 3:
                                            p = doc.add_paragraph()
                                            run = p.add_run(f"... and {len(added_lines) - 3} more lines")
                                            run.font.size = Pt(8)
                
                # Transcription
                doc.add_heading(f"Transcription ({time_range})", level=3)
                
                if self.use_whisper and whisper_segments:
                    # Get segments that overlap with this time range
                    # A segment overlaps if: segment_start < range_end AND segment_end > range_start
                    segments_in_range = [
                        s for s in whisper_segments 
                        if s["start"] < end_time and s["end"] > t
                    ]
                    
                    if segments_in_range:
                        # Check if we have speaker labels
                        has_speakers = any("speaker" in s for s in segments_in_range)
                        
                        if has_speakers:
                            # Format with speaker labels
                            current_speaker = None
                            for seg in segments_in_range:
                                speaker = seg.get("speaker", "Unknown")
                                
                                # Add speaker label if changed
                                if speaker != current_speaker:
                                    p = doc.add_paragraph()
                                    run = p.add_run(f"[{speaker}]: ")
                                    run.bold = True
                                    run.font.size = Pt(10)
                                    current_speaker = speaker
                                
                                # Add text
                                p = doc.add_paragraph()
                                run = p.add_run(seg["text"])
                                run.font.size = Pt(11)
                        else:
                            # No speakers - just show text
                            text = " ".join([s["text"] for s in segments_in_range])
                            if self.transcription_filter and text:
                                text = self.transcription_filter.filter_text(text)
                            p = doc.add_paragraph()
                            run = p.add_run(text)
                            run.font.size = Pt(11)
                        
                        total_words += sum(len(s["text"].split()) for s in segments_in_range)
                    else:
                        doc.add_paragraph("(No speech detected)")
                        
                elif google_source and recognizer:
                    chunk_dur = min(self.interval, duration - t)
                    text = self.transcribe_segment(google_source, t, chunk_dur, recognizer)
                    
                    if self.transcription_filter and text:
                        text = self.transcription_filter.filter_text(text)
                    
                    if text:
                        total_words += len(text.split())
                        p = doc.add_paragraph()
                        run = p.add_run(text)
                        run.font.size = Pt(11)
                    else:
                        doc.add_paragraph("(No speech detected)")
                else:
                    doc.add_paragraph("(No speech detected)")
            
            # Close Google source if used
            if google_source:
                google_source.__exit__(None, None, None)
            
            # Command Index
            if self.generate_cmd_index and self.command_detector:
                all_commands = self.command_detector.get_all_commands()
                if all_commands:
                    doc.add_page_break()
                    doc.add_heading("Command Reference", level=1)
                    doc.add_paragraph(f"Total commands detected: {len(all_commands)}")
                    for cmd in sorted(set(all_commands)):
                        p = doc.add_paragraph()
                        run = p.add_run(f"$ {cmd}")
                        run.font.name = 'Consolas'
                        run.font.size = Pt(10)
            
            # Executive Summary
            summary_text = (
                f"Duration: {duration}s | "
                f"Segments: {total_segments} (skipped {skipped_segments} duplicates) | "
                f"Commands: {total_commands} | "
                f"Words: {total_words}"
            )
            summary_run = summary_para.add_run(summary_text)
            summary_run.italic = True
            summary_run.font.size = Pt(9)
            
            # Progress: Document generation complete
            if progress:
                progress.update_stage("document", "Saving document...")
            
            doc.save(docx_path)
            self.logger.info(f"Saved: {docx_path}")
            
            if progress:
                progress.complete_stage("document", f"Saved to {os.path.basename(docx_path)}")
                progress.complete_video(success=True, output_file=docx_path)

        except Exception as e:
            self.logger.error(f"Error processing video: {e}")
            if progress:
                progress.complete_video(success=False)
            raise
        
        finally:
            if os.path.exists(temp_audio):
                os.remove(temp_audio)

    def run(self):
        extensions = self.config.get("video_extensions", [".mp4"])
        ignore_folders = self.config.get("ignore_folders", ["ignore", "completed", "done"])
        
        files = []
        for ext in extensions:
            # Handle cases where user provides ".mp4" or "*.mp4"
            clean_ext = ext if ext.startswith("*") else f"*{ext}"
            pattern = os.path.join(self.input_dir, "**", clean_ext)
            found = glob.glob(pattern, recursive=True)
            files.extend(found)
        
        # Filter out files in ignored folders
        filtered_files = []
        for file_path in files:
            # Get all folder names in the path
            path_parts = os.path.normpath(file_path).split(os.sep)
            # Check if any ignored folder is in the path
            if not any(ignored in path_parts for ignored in ignore_folders):
                filtered_files.append(file_path)
            else:
                # Log that we're skipping this file
                ignored_folder = next((f for f in ignore_folders if f in path_parts), None)
                self.logger.info(f"Skipping file in '{ignored_folder}' folder: {os.path.basename(file_path)}")
        
        # Deduplicate
        files = list(set(filtered_files))
        
        if not files:
            self.logger.warning(f"No videos found in '{self.input_dir}' (ignored folders: {', '.join(ignore_folders)})")
            print(f"\n⚠️  No videos found in '{self.input_dir}'")
            return
        
        # Create ignore folder if it doesn't exist
        ignore_folder_path = os.path.join(self.input_dir, "ignore")
        if not os.path.exists(ignore_folder_path):
            os.makedirs(ignore_folder_path, exist_ok=True)
            self.logger.info(f"Created ignore folder: {ignore_folder_path}")
        
        max_workers = self.config.get("max_workers", 2)
        
        # Show processing info
        print("\n" + "="*60)
        print("🎬 VIDEO DOCUMENTATION PROCESSING")
        print("="*60)
        print(f"📁 Total Videos: {len(files)}")
        print(f"⚙️  Parallel Workers: {max_workers}")
        print(f"🖥️  Hardware Acceleration: {self.hw_accel}")
        print("="*60 + "\n")
        
        self.logger.info(f"Parallel Processing: {len(files)} videos with {max_workers} workers")
        
        # Track progress
        completed = 0
        failed = 0
        
        from concurrent.futures import ProcessPoolExecutor, as_completed
        
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(process_single_video_wrapper, self.config, vid): vid for vid in files}
            
            for future in as_completed(futures):
                video_path = futures[future]
                video_name = os.path.basename(video_path)
                
                try:
                    success, path, msg = future.result()
                    if success:
                        completed += 1
                        print(f"   ✅ [{completed}/{len(files)}] {video_name}")
                        self.logger.info(f"DONE: {path}")
                    else:
                        failed += 1
                        print(f"   ❌ [{completed + failed}/{len(files)}] {video_name}: {msg}")
                        self.logger.error(f"FAIL: {path} - {msg}")
                except Exception as e:
                    failed += 1
                    print(f"   ❌ [{completed + failed}/{len(files)}] {video_name}: Error")
                    self.logger.error(f"CRASH: {video_name} - {e}")
        
        # Show completion summary
        print("\n" + "="*60)
        print("🎉 PROCESSING COMPLETE")
        print("="*60)
        print(f"✅ Successful: {completed}")
        print(f"❌ Failed: {failed}")
        print(f"📊 Total: {len(files)}")
        print("="*60 + "\n")
