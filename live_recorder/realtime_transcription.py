"""
Real-Time Transcription Engine
Supports three modes: Full Real-Time, Buffered, and Hybrid
"""

import os
import time
import threading
import queue
import logging
from datetime import datetime
from typing import List, Dict, Optional
import numpy as np


class RealtimeTranscriber:
    """
    Real-time audio transcription with three modes:
    - full: Full real-time (high CPU, instant results)
    - buffered: Buffered real-time (medium CPU, 30s delay)
    - hybrid: Hybrid mode (low CPU, transcribe at end)
    """
    
    def __init__(self, mode="buffered", model="base", language="en", chunk_duration=10, buffer_delay=30):
        """
        Initialize transcriber
        
        Args:
            mode: 'full', 'buffered', or 'hybrid'
            model: Whisper model size
            language: Language code (e.g. 'en', 'hi', 'mr')
            chunk_duration: Audio chunk size in seconds
            buffer_delay: Delay for buffered mode (seconds)
        """
        self.mode = mode
        self.model_size = model
        self.language = language
        self.chunk_duration = chunk_duration
        self.buffer_delay = buffer_delay
        
        self.logger = logging.getLogger(__name__)
        self.model = None
        self.model_loaded = False
        
        # Audio buffers
        self.audio_chunks = queue.Queue()
        self.transcription_results = queue.Queue()
        
        # Transcription data
        self.segments = []
        self.full_transcript = ""
        
        # Threading
        self.running = False
        self.transcription_thread = None
        
        self.logger.info(f"Realtime transcriber initialized: mode={mode}, model={model}, lang={language}")


    
        except Exception as e:
            self.logger.error(f"Failed to load Whisper model: {e}")
            return False

    def load_model(self):
        """Load Whisper model with robust path checking"""
        try:
            from faster_whisper import WhisperModel
            from pathlib import Path
            
            self.logger.info(f"Loading Whisper model: {self.model_size}")
            
            project_root = Path(__file__).parent.parent
            models_dir = project_root / "models"
            
            # 1. Check Simplified Path (models/base)
            simple_path = models_dir / self.model_size
            
            # 2. Check HuggingFace Style Path (models/models--Systran--faster-whisper-base/snapshots/...)
            hf_path = models_dir / f"models--Systran--faster-whisper-{self.model_size}"
            if hf_path.exists():
                # Check for snapshots
                snapshots = list((hf_path / "snapshots").glob("*"))
                if snapshots:
                    hf_path = snapshots[0]
            
            # 3. Check Global Cache
            global_path = Path.home() / ".cache" / "huggingface" / "hub" / f"models--Systran--faster-whisper-{self.model_size}"
            if global_path.exists():
                snapshots = list((global_path / "snapshots").glob("*"))
                if snapshots:
                    global_path = snapshots[0]

            device = "cpu"
            compute_type = "int8" # consistent with cpu

            if simple_path.exists() and any(simple_path.iterdir()):
                self.logger.info(f"Loading local Whisper model from {simple_path}")
                self.model = WhisperModel(str(simple_path), device=device, compute_type=compute_type)
            elif hf_path.exists() and any(hf_path.iterdir()):
                 self.logger.info(f"Loading local Whisper model from {hf_path}")
                 self.model = WhisperModel(str(hf_path), device=device, compute_type=compute_type)
            elif global_path.exists() and any(global_path.iterdir()):
                 self.logger.info(f"Loading Whisper model '{self.model_size}' from Global Cache: {global_path}")
                 self.model = WhisperModel(self.model_size, device=device, compute_type=compute_type)
            else:
                self.logger.info(f"Model '{self.model_size}' not found locally. Attempting load/download with download_root={models_dir}")
                try:
                    self.model = WhisperModel(
                        self.model_size,
                        device=device,
                        compute_type=compute_type,
                        download_root=str(models_dir)
                    )
                    self.logger.info(f"Successfully loaded/downloaded '{self.model_size}' to {models_dir}")
                except Exception as e:
                     self.logger.warning(f"Failed to load with custom root, trying default cache: {e}")
                     self.model = WhisperModel(self.model_size, device=device, compute_type=compute_type)
            
            self.model_loaded = True
            self.logger.info("✅ Whisper model loaded successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"CRITICAL: Failed to load Whisper model '{self.model_size}': {e}")
            import traceback
            self.logger.error(traceback.format_exc())
            return False
    
    def start(self):
        """Start transcription thread"""
        if not self.model_loaded:
            if not self.load_model():
                return False
        
        self.running = True
        
        if self.mode == "full":
            self.transcription_thread = threading.Thread(
                target=self._transcribe_full_realtime,
                daemon=True
            )
        elif self.mode == "buffered":
            self.transcription_thread = threading.Thread(
                target=self._transcribe_buffered,
                daemon=True
            )
        elif self.mode == "hybrid":
            # Hybrid mode accumulates audio, transcribes at end
            self.logger.info("Hybrid mode: accumulating audio for end processing")
            return True
        
        self.transcription_thread.start()
        self.logger.info(f"Transcription thread started ({self.mode} mode)")
        return True
    
    def stop(self):
        """Stop transcription"""
        self.running = False
        
        if self.transcription_thread and self.transcription_thread.is_alive():
            self.transcription_thread.join(timeout=5)
        
        # Process any remaining audio for hybrid mode
        if self.mode == "hybrid":
            self._transcribe_accumulated()
        
        self.logger.info("Transcription stopped")
    
    def add_audio_chunk(self, audio_data, timestamp):
        """
        Add audio chunk for transcription
        
        Args:
            audio_data: numpy array of audio samples
            timestamp: timestamp in seconds
        """
        self.audio_chunks.put({
            "data": audio_data,
            "timestamp": timestamp
        })
    
    def _transcribe_full_realtime(self):
        """Full real-time mode: transcribe immediately (high CPU)"""
        self.logger.info("🔴 FULL REAL-TIME mode active (high CPU usage)")
        
        while self.running:
            try:
                # Get audio chunk with short timeout
                chunk = self.audio_chunks.get(timeout=0.5)
                
                # Transcribe immediately
                text = self._transcribe_chunk(chunk["data"])
                
                if text and text.strip():
                    segment = {
                        "timestamp": chunk["timestamp"],
                        "text": text,
                        "mode": "realtime"
                    }
                    
                    self.segments.append(segment)
                    self.full_transcript += text + " "
                    self.transcription_results.put(segment)
                    
                    self.logger.info(f"[{chunk['timestamp']:.1f}s] {text[:50]}...")
                
            except queue.Empty:
                continue
            except Exception as e:
                self.logger.error(f"Transcription error: {e}")
    
    def _transcribe_buffered(self):
        """Buffered mode: transcribe with delay (medium CPU)"""
        self.logger.info(f"🟡 BUFFERED mode active (delay: {self.buffer_delay}s, medium CPU)")
        
        buffer = []
        buffer_start_time = None
        
        while self.running:
            try:
                # Collect chunks into buffer
                chunk = self.audio_chunks.get(timeout=0.5)
                
                if buffer_start_time is None:
                    buffer_start_time = time.time()
                
                buffer.append(chunk)
                
                # Check if buffer is ready to process
                elapsed = time.time() - buffer_start_time
                
                if elapsed >= self.buffer_delay and buffer:
                    # Combine buffer chunks
                    combined_audio = np.concatenate([c["data"] for c in buffer])
                    first_timestamp = buffer[0]["timestamp"]
                    
                    # Transcribe buffer
                    text = self._transcribe_chunk(combined_audio)
                    
                    if text and text.strip():
                        segment = {
                            "timestamp": first_timestamp,
                            "text": text,
                            "mode": "buffered",
                            "chunk_count": len(buffer)
                        }
                        
                        self.segments.append(segment)
                        self.full_transcript += text + " "
                        self.transcription_results.put(segment)
                        
                        self.logger.info(f"[Buffer {first_timestamp:.1f}s] {text[:50]}...")
                    
                    # Reset buffer
                    buffer = []
                    buffer_start_time = None
                
            except queue.Empty:
                # Process remaining buffer if timeout
                if buffer and (time.time() - buffer_start_time) >= self.buffer_delay:
                    combined_audio = np.concatenate([c["data"] for c in buffer])
                    first_timestamp = buffer[0]["timestamp"]
                    text = self._transcribe_chunk(combined_audio)
                    
                    if text and text.strip():
                        segment = {
                            "timestamp": first_timestamp,
                            "text": text,
                            "mode": "buffered"
                        }
                        self.segments.append(segment)
                        self.full_transcript += text + " "
                        self.transcription_results.put(segment)
                    
                    buffer = []
                    buffer_start_time = None
                
            except Exception as e:
                self.logger.error(f"Buffered transcription error: {e}")
    
    def _transcribe_accumulated(self):
        """Hybrid mode: transcribe all accumulated audio at once (low CPU)"""
        self.logger.info("🟢 HYBRID mode: processing accumulated audio (low CPU)")
        
        # Collect all chunks
        chunks = []
        while not self.audio_chunks.empty():
            try:
                chunks.append(self.audio_chunks.get_nowait())
            except queue.Empty:
                break
        
        if not chunks:
            self.logger.warning("No audio chunks to transcribe")
            return
        
        # Combine all audio
        combined_audio = np.concatenate([c["data"] for c in chunks])
        
        # Transcribe all at once
        self.logger.info(f"Transcribing {len(chunks)} chunks...")
        text = self._transcribe_chunk(combined_audio)
        
        if text and text.strip():
            segment = {
                "timestamp": chunks[0]["timestamp"],
                "text": text,
                "mode": "hybrid",
                "chunk_count": len(chunks)
            }
            
            self.segments.append(segment)
            self.full_transcript = text
            self.transcription_results.put(segment)
            
            self.logger.info(f"Hybrid transcription complete: {len(text)} characters")
    
    def _transcribe_chunk(self, audio_data):
        """
        Transcribe audio chunk using Whisper
        
        Args:
            audio_data: numpy array of audio
            
        Returns:
            Transcribed text
        """
        try:
            # Convert to float32 if needed
            if audio_data.dtype != np.float32:
                audio_data = audio_data.astype(np.float32)
            
            # Normalize audio
            if np.abs(audio_data).max() > 0:
                audio_data = audio_data / np.abs(audio_data).max()
            
            # Transcribe
            segments, info = self.model.transcribe(
                audio_data,
                beam_size=5,
                language=self.language if self.language != "auto" else None
            )
            
            # Combine segments
            text = " ".join([segment.text for segment in segments])
            return text.strip()
            
        except Exception as e:
            self.logger.error(f"Transcription chunk error: {e}")
            return ""
    
    def get_latest_result(self):
        """Get latest transcription result (non-blocking)"""
        try:
            return self.transcription_results.get_nowait()
        except queue.Empty:
            return None
    
    def get_all_segments(self):
        """Get all transcription segments"""
        return self.segments.copy()
    
    def get_full_transcript(self):
        """Get full accumulated transcript"""
        return self.full_transcript
    
    def get_mode_description(self):
        """Get description of current mode"""
        descriptions = {
            "full": "Full Real-Time (High CPU - instant transcription)",
            "buffered": f"Buffered ({self.buffer_delay}s delay - Medium CPU)",
            "hybrid": "Hybrid (Transcribe at end - Low CPU)"
        }
        return descriptions.get(self.mode, "Unknown mode")


# Test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    transcriber = RealtimeTranscriber(mode="buffered", model="tiny")
    transcriber.start()
    
    print(f"Mode: {transcriber.get_mode_description()}")
    
    # Simulate audio chunks
    for i in range(5):
        fake_audio = np.random.randn(16000 * 5).astype(np.float32)  # 5 seconds
        transcriber.add_audio_chunk(fake_audio, i * 5.0)
        print(f"Added chunk {i+1}")
        time.sleep(6)
    
    print("Stopping...")
    transcriber.stop()
    
    print(f"\nFinal transcript: {transcriber.get_full_transcript()}")
