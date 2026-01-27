"""
Transcription module with support for multiple engines:
- faster-whisper (recommended): Local, fast, accurate, no API limits
- google: Google Speech API (requires internet, has rate limits)
"""

import os
import logging

logger = logging.getLogger("VideoDocs")

# Check available transcription engines
WHISPER_AVAILABLE = False
GOOGLE_AVAILABLE = False

try:
    from faster_whisper import WhisperModel
    WHISPER_AVAILABLE = True
except ImportError:
    logger.warning("faster-whisper not installed. Whisper transcription unavailable.")

try:
    import speech_recognition as sr
    GOOGLE_AVAILABLE = True
except ImportError:
    logger.warning("SpeechRecognition not installed. Google transcription unavailable.")


class WhisperTranscriber:
    """
    Transcriber using faster-whisper.
    Can process video files directly - no audio extraction needed.
    """
    
    def __init__(self, model_size="base", device="cpu", compute_type="int8", enable_diarization=False):
        """
        Initialize Whisper model.
        
        Args:
            model_size: tiny, base, small, medium, large-v2
            device: cpu or cuda
            compute_type: int8 (fastest), float16, float32
            enable_diarization: Enable speaker diarization
        """
        self.model = None
        self.diarizer = None
        self.enable_diarization = enable_diarization
        
        if WHISPER_AVAILABLE:
            try:
                # Use local models directory (portable)
                from pathlib import Path
                project_root = Path(__file__).parent.parent
                models_dir = project_root / "models"
                
                # Check 1: Simpified path (e.g., models/base) - used by our Model Manager
                simple_path = models_dir / model_size
                
                # Check 2: HuggingFace style path (e.g., models/Systran--faster-whisper-base) - used by faster-whisper auto-download
                hf_path = models_dir / f"Systran--faster-whisper-{model_size}"
                
                # Check 3: Global Hugging Face Cache (existing user setup)
                global_cache = Path.home() / ".cache" / "huggingface" / "hub"
                global_path = global_cache / f"models--Systran--faster-whisper-{model_size}"

                if simple_path.exists() and any(simple_path.iterdir()):
                    logger.info(f"Loading local Whisper model from {simple_path}")
                    self.model = WhisperModel(str(simple_path), device=device, compute_type=compute_type)
                elif hf_path.exists() and any(hf_path.iterdir()):
                     logger.info(f"Loading local Whisper model from {hf_path}")
                     self.model = WhisperModel(str(hf_path), device=device, compute_type=compute_type)
                elif global_path.exists() and any(global_path.iterdir()):
                     # Found in global cache
                     logger.info(f"Loading Whisper model '{model_size}' from Global Cache: {global_path}")
                     self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
                else:
                    logger.info(f"Model '{model_size}' not found locally. Attempting load/download with download_root={models_dir}")
                    # This is the most robust fallback - let faster-whisper handle it, pointing to our models dir
                    try:
                        self.model = WhisperModel(model_size, device=device, compute_type=compute_type, download_root=str(models_dir))
                        logger.info(f"Successfully loaded/downloaded '{model_size}' to {models_dir}")
                    except Exception as e:
                        logger.warning(f"Failed to load with custom root, trying default cache: {e}")
                        self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
                
                logger.info(f"Whisper model '{model_size}' loaded successfully.")
            except Exception as e:
                logger.error(f"CRITICAL: Failed to load Whisper model '{model_size}': {e}")
                import traceback
                logger.error(traceback.format_exc())
        
        # Initialize speaker diarization if enabled
        if enable_diarization:
            try:
                from .speaker_diarization import SpeakerDiarizer, is_diarization_available
                if is_diarization_available():
                    self.diarizer = SpeakerDiarizer()
                    logger.info("Speaker diarization enabled.")
                else:
                    logger.warning("Speaker diarization requested but not available.")
            except Exception as e:
                logger.warning(f"Failed to initialize speaker diarization: {e}")
    
    def transcribe_video(self, video_path, language=None, task="transcribe"):
        """
        Transcribe or translate entire video file.
        
        Args:
            video_path: Path to video file
            language: Language code (None = auto-detect)
            task: "transcribe" (keep original language) or "translate" (to English)
        
        Returns:
            List of segments with text, timestamps, and optionally speaker labels
        """
        if not self.model:
            return []
        
        try:
            # Run speaker diarization first if enabled
            speaker_segments = []
            if self.diarizer:
                logger.info("Running speaker diarization...")
                speaker_segments = self.diarizer.identify_speakers(video_path)
            
            # Run Whisper transcription
            logger.info(f"Running Whisper ({task} mode)...")
            segments, info = self.model.transcribe(
                video_path,
                language=language,
                task=task,  # "transcribe" or "translate"
                beam_size=5,
                word_timestamps=True,
                vad_filter=True,  # Filter out silence
            )
            
            # Log detected language
            detected_lang = info.language
            lang_prob = info.language_probability
            logger.info(f"Detected language: {detected_lang} (confidence: {lang_prob:.2f})")
            
            if task == "translate":
                logger.info(f"Translating {detected_lang} → English")
            
            # Build results
            results = []
            for segment in segments:
                results.append({
                    "start": segment.start,
                    "end": segment.end,
                    "text": segment.text.strip(),
                    "language": detected_lang
                })
            
            # Merge speaker labels if diarization was used
            logger.info(f"Whisper produced {len(results)} text segments")

            if speaker_segments and self.diarizer:
                results = self.diarizer.merge_with_transcription(speaker_segments, results)
            
            return results
            
        except Exception as e:
            logger.error(f"Whisper transcription failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return []
    
    def get_text_for_range(self, segments, start_sec, end_sec):
        """
        Get transcription text for a specific time range.
        """
        texts = []
        for seg in segments:
            # Check if segment overlaps with the range
            if seg["end"] > start_sec and seg["start"] < end_sec:
                texts.append(seg["text"])
        
        return " ".join(texts)


class GoogleTranscriber:
    """
    Transcriber using Google Speech API via SpeechRecognition.
    Requires audio file input.
    """
    
    def __init__(self):
        self.recognizer = sr.Recognizer() if GOOGLE_AVAILABLE else None
    
    def transcribe_audio_chunk(self, audio_source, duration):
        """
        Transcribe a chunk of audio.
        """
        if not self.recognizer:
            return ""
        
        try:
            audio_data = self.recognizer.record(audio_source, duration=duration)
            try:
                text = self.recognizer.recognize_google(audio_data)
                return text
            except sr.UnknownValueError:
                return ""
            except sr.RequestError as e:
                logger.warning(f"Google API Error: {e}")
                return "[API Error]"
        except Exception:
            return ""


def get_transcriber(engine="whisper", model_size="base", enable_diarization=False):
    """
    Factory function to get a transcriber.
    
    Args:
        engine: "whisper" or "google"
        model_size: Whisper model size (tiny, base, small, medium, large-v2)
        enable_diarization: Enable speaker diarization (Whisper only)
    """
    if engine == "whisper" and WHISPER_AVAILABLE:
        return WhisperTranscriber(model_size=model_size, enable_diarization=enable_diarization)
    elif engine == "google" and GOOGLE_AVAILABLE:
        return GoogleTranscriber()
    else:
        # Fallback
        if WHISPER_AVAILABLE:
            return WhisperTranscriber(model_size=model_size, enable_diarization=enable_diarization)
        elif GOOGLE_AVAILABLE:
            return GoogleTranscriber()
        else:
            logger.error("No transcription engine available!")
            return None


def is_whisper_available():
    return WHISPER_AVAILABLE
