"""
Transcription Service
Handles both Whisper (offline) and Google Speech Recognition (cloud)
"""

import os
import logging
from pathlib import Path


class TranscriptionService:
    """Unified transcription service supporting multiple engines"""
    
    def __init__(self, engine="whisper", config=None):
        """
        Initialize transcription service
        
        Args:
            engine: 'whisper' or 'google'
            config: Configuration dictionary
        """
        self.engine = engine
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
    def transcribe_audio(self, audio_file, language="en"):
        """
        Transcribe audio file using selected engine
        
        Args:
            audio_file: Path to audio file
            language: Language code (e.g., 'en', 'hi', 'mr')
        
        Returns:
            str: Transcribed text
        """
        if self.engine == "whisper":
            return self._transcribe_with_whisper(audio_file, language)
        elif self.engine == "google":
            return self._transcribe_with_google(audio_file, language)
        else:
            raise ValueError(f"Unknown engine: {self.engine}")
    
    def _transcribe_with_whisper(self, audio_file, language="en"):
        """Transcribe using Whisper (offline)"""
        try:
            from faster_whisper import WhisperModel
            
            model_size = self.config.get("whisper_model", "base")
            device = self.config.get("device", "cpu")
            
            self.logger.info(f"Loading Whisper model: {model_size}")
            
            # Use local models directory
            from pathlib import Path
            project_root = Path(__file__).parent.parent
            models_dir = project_root / "models"
            local_model_path = models_dir / model_size
            
            if local_model_path.exists():
                self.logger.info(f"Found local model at: {local_model_path}")
                model = WhisperModel(str(local_model_path), device=device, compute_type="int8")
            else:
                self.logger.info(f"Model not found locally. Downloading to: {models_dir}")
                model = WhisperModel(model_size, device=device, compute_type="int8", download_root=str(models_dir))
            
            self.logger.info(f"Transcribing with Whisper: {audio_file}")
            segments, info = model.transcribe(
                str(audio_file),
                language=language if language != "auto" else None,
                beam_size=5
            )
            
            # Combine all segments
            transcription = " ".join([segment.text for segment in segments])
            
            self.logger.info(f"Whisper transcription complete: {len(transcription)} chars")
            return transcription
            
        except Exception as e:
            self.logger.error(f"Whisper transcription failed: {e}")
            return f"[Transcription Error: {str(e)}]"
    
    def _transcribe_with_google(self, audio_file, language="en-US"):
        """Transcribe using Google Speech Recognition (cloud)"""
        try:
            import speech_recognition as sr
            from pydub import AudioSegment
            
            self.logger.info(f"Preparing audio for Google Speech: {audio_file}")
            
            # Convert to WAV if needed
            audio_path = Path(audio_file)
            if audio_path.suffix.lower() != '.wav':
                self.logger.info("Converting to WAV format...")
                audio = AudioSegment.from_file(str(audio_file))
                wav_path = audio_path.with_suffix('.wav')
                audio.export(str(wav_path), format='wav')
                audio_file = wav_path
            
            # Initialize recognizer
            recognizer = sr.Recognizer()
            
            # Load audio
            with sr.AudioFile(str(audio_file)) as source:
                self.logger.info("Loading audio data...")
                audio_data = recognizer.record(source)
            
            # Get API key if provided
            api_key = self.config.get("google_api_key")
            
            # Transcribe
            self.logger.info(f"Transcribing with Google Speech (language: {language})...")
            
            if api_key:
                transcription = recognizer.recognize_google(
                    audio_data,
                    language=language,
                    key=api_key
                )
            else:
                # Use free tier
                transcription = recognizer.recognize_google(
                    audio_data,
                    language=language
                )
            
            self.logger.info(f"Google transcription complete: {len(transcription)} chars")
            return transcription
            
        except sr.UnknownValueError:
            self.logger.warning("Google Speech could not understand audio")
            return "[No speech detected]"
        except sr.RequestError as e:
            self.logger.error(f"Google Speech API error: {e}")
            return f"[API Error: {str(e)}]"
        except Exception as e:
            self.logger.error(f"Google transcription failed: {e}")
            return f"[Transcription Error: {str(e)}]"
    
    def get_supported_languages(self):
        """Get list of supported languages for current engine"""
        if self.engine == "whisper":
            return {
                "auto": "Auto-detect",
                "en": "English",
                "es": "Spanish",
                "fr": "French",
                "de": "German",
                "it": "Italian",
                "pt": "Portuguese",
                "ru": "Russian",
                "ja": "Japanese",
                "zh": "Chinese",
                "hi": "Hindi",
                "mr": "Marathi",
                "ar": "Arabic"
            }
        elif self.engine == "google":
            return {
                "en-US": "English (US)",
                "en-GB": "English (UK)",
                "hi-IN": "Hindi",
                "mr-IN": "Marathi",
                "es-ES": "Spanish",
                "fr-FR": "French",
                "de-DE": "German",
                "ja-JP": "Japanese",
                "zh-CN": "Chinese (Simplified)",
                "ar-SA": "Arabic"
            }
        return {}


# Quick test
if __name__ == "__main__":
    # Test Whisper
    service_whisper = TranscriptionService(engine="whisper", config={"whisper_model": "tiny"})
    print("Whisper languages:", service_whisper.get_supported_languages())
    
    # Test Google
    service_google = TranscriptionService(engine="google")
    print("Google languages:", service_google.get_supported_languages())
