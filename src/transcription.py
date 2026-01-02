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
                logger.info(f"Loading Whisper model '{model_size}'... (first run downloads ~150MB)")
                self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
                logger.info("Whisper model loaded successfully.")
            except Exception as e:
                logger.error(f"Failed to load Whisper model: {e}")
        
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
            
            logger.info(f"Whisper produced {len(results)} text segments")
            
            # Merge speaker labels if diarization was used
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
