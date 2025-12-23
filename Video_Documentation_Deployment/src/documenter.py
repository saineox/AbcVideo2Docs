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
        self.transcription_engine = trans_config.get("engine", "whisper")
        whisper_model = trans_config.get("whisper_model", "base")
        self.transcriber = get_transcriber(self.transcription_engine, whisper_model)
        self.use_whisper = self.transcription_engine == "whisper" and is_whisper_available()
        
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
            # Note: "-hwaccel auto" is generally safe. "qsv" requires setup.
            # We will use "auto" for maximizing compatibility unless specific.
            cmd.extend(["-hwaccel", "auto"])
        
        cmd.extend(args)
        
        # Suppress output unless error
        self.logger.info(f"Running FFmpeg: {' '.join(cmd)}")
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode != 0:
            raise Exception(f"FFmpeg failed: {result.stderr}")

    def extract_audio_ffmpeg(self, video_path, audio_path):
        # -y (overwrite), -vn (no video), -acodec pcm_s16le (wav), -ar 16000 (speech friendly)
        self.run_ffmpeg(["-y", "-i", video_path, "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1", audio_path])

    def extract_images_ffmpeg(self, video_path, images_dir, interval):
        # Extract images at 1 frame per INTERVAL (fps=1/60)
        # Output format: video_name_%03d.png
        # We need to map these indices back to timestamps later.
        # Frame 1 (index 1) = 0s? or First interval?
        # Actually ffmpeg fps=1/60 usually creates 1.png (0s), 2.png (60s)...
        video_name = os.path.splitext(os.path.basename(video_path))[0]
        out_pattern = os.path.join(images_dir, f"{video_name}_%04d.png")
        
        # fps=1/interval
        fps_filter = f"fps=1/{interval}"
        self.run_ffmpeg(["-y", "-i", video_path, "-vf", fps_filter, out_pattern])
        return out_pattern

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
        """Get video duration using ffprobe."""
        try:
            cmd = [
                self.ffmpeg_exe.replace('ffmpeg', 'ffprobe'),
                '-v', 'error',
                '-show_entries', 'format=duration',
                '-of', 'default=noprint_wrappers=1:nokey=1',
                video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            return int(float(result.stdout.strip()))
        except Exception:
            # Fallback: estimate from file size (rough)
            return 300  # Default 5 minutes
    
    def process_video_optimized(self, video_path):
        rel_path = os.path.relpath(video_path, self.input_dir)
        subdir = os.path.dirname(rel_path)
        video_name = os.path.splitext(os.path.basename(video_path))[0]
        
        target_dir = os.path.join(self.output_dir, subdir)
        os.makedirs(target_dir, exist_ok=True)
        images_dir = os.path.join(target_dir, "images")
        os.makedirs(images_dir, exist_ok=True)

        temp_audio = os.path.join(target_dir, f"temp_{video_name}.wav")
        docx_path = os.path.join(target_dir, f"{video_name}.docx")
        
        try:
            # 1. EXTRACT IMAGES
            self.extract_images_ffmpeg(video_path, images_dir, self.interval)
            
            # 2. TRANSCRIBE VIDEO
            whisper_segments = []
            google_source = None
            recognizer = None
            
            if self.use_whisper and self.transcriber:
                self.logger.info("Transcribing with Whisper (direct, no temp file)...")
                whisper_segments = self.transcriber.transcribe_video(video_path)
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
            for i, t in enumerate(range(0, duration, self.interval)):
                idx = i + 1
                img_filename = f"{video_name}_{idx:04d}.png"
                img_path = os.path.join(images_dir, img_filename)
                end_time = min(t + self.interval, duration)
                time_range = f"{t}s - {end_time}s"
                
                # Deduplication check
                if self.image_dedup and os.path.exists(img_path):
                    is_dup, _ = self.image_dedup.is_duplicate(img_path)
                    if is_dup:
                        skipped_segments += 1
                        if google_source and recognizer:
                            recognizer.record(google_source, duration=min(self.interval, duration - t))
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
                    text = self.transcriber.get_text_for_range(whisper_segments, t, end_time)
                elif google_source and recognizer:
                    chunk_dur = min(self.interval, duration - t)
                    text = self.transcribe_segment(google_source, t, chunk_dur, recognizer)
                else:
                    text = ""
                
                if self.transcription_filter and text:
                    text = self.transcription_filter.filter_text(text)
                
                if text:
                    total_words += len(text.split())
                    p = doc.add_paragraph()
                    run = p.add_run(text)
                    run.font.size = Pt(11)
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
            
            doc.save(docx_path)
            self.logger.info(f"Saved: {docx_path}")

        finally:
            if os.path.exists(temp_audio):
                os.remove(temp_audio)

    def run(self):
        extensions = self.config.get("video_extensions", [".mp4"])
        files = []
        for ext in extensions:
            # Handle cases where user provides ".mp4" or "*.mp4"
            clean_ext = ext if ext.startswith("*") else f"*{ext}"
            pattern = os.path.join(self.input_dir, "**", clean_ext)
            found = glob.glob(pattern, recursive=True)
            files.extend(found)
            
        # Deduplicate
        files = list(set(files))
        
        if not files:
            return
            
        max_workers = self.config.get("max_workers", 2)
        self.logger.info(f"Optimized Batch Processing: {len(files)} videos. Workers: {max_workers}")
        
        with ProcessPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(process_single_video_wrapper, self.config, vid): vid for vid in files}
            for future in as_completed(futures):
                try:
                    success, path, msg = future.result()
                    if success:
                        self.logger.info(f"DONE: {path}")
                    else:
                        self.logger.error(f"FAIL: {path} - {msg}")
                except Exception as e:
                    self.logger.error(f"CRASH: {e}")
