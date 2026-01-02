"""
Speaker diarization module using pyannote.audio.
Identifies and labels different speakers in audio/video files.
"""

import os
import logging
from pathlib import Path

logger = logging.getLogger("VideoDocs")

# Check if pyannote.audio is available
PYANNOTE_AVAILABLE = False

try:
    from pyannote.audio import Pipeline
    PYANNOTE_AVAILABLE = True
except ImportError:
    logger.warning("pyannote.audio not installed. Speaker diarization unavailable.")


class SpeakerDiarizer:
    """
    Speaker diarization using pyannote.audio.
    Identifies who is speaking when in audio/video files.
    """
    
    def __init__(self, min_speakers=None, max_speakers=None):
        """
        Initialize speaker diarization pipeline.
        
        Args:
            min_speakers: Minimum number of speakers (None = auto-detect)
            max_speakers: Maximum number of speakers (None = auto-detect)
        """
        self.pipeline = None
        self.min_speakers = min_speakers
        self.max_speakers = max_speakers
        
        if PYANNOTE_AVAILABLE:
            try:
                logger.info("Loading speaker diarization model...")
                # Use pre-trained pipeline
                self.pipeline = Pipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    use_auth_token=None  # Public model, no token needed
                )
                logger.info("Speaker diarization model loaded successfully.")
            except Exception as e:
                logger.error(f"Failed to load speaker diarization model: {e}")
                logger.warning("Speaker diarization will be disabled.")
    
    def identify_speakers(self, audio_path):
        """
        Identify speakers in audio/video file.
        
        Args:
            audio_path: Path to audio or video file
        
        Returns:
            List of speaker segments:
            [
                {"start": 0.5, "end": 3.2, "speaker": "SPEAKER_00"},
                {"start": 3.5, "end": 6.1, "speaker": "SPEAKER_01"},
                ...
            ]
        """
        if not self.pipeline:
            logger.warning("Speaker diarization not available.")
            return []
        
        try:
            logger.info("Running speaker diarization...")
            
            # Run diarization with optional num_speakers constraints
            diarization_params = {}
            if self.min_speakers is not None:
                diarization_params['min_speakers'] = self.min_speakers
            if self.max_speakers is not None:
                diarization_params['max_speakers'] = self.max_speakers
            
            diarization = self.pipeline(audio_path, **diarization_params)
            
            # Convert to simple list format
            segments = []
            for turn, _, speaker in diarization.itertracks(yield_label=True):
                segments.append({
                    "start": turn.start,
                    "end": turn.end,
                    "speaker": speaker
                })
            
            # Log speaker summary
            unique_speakers = set(seg["speaker"] for seg in segments)
            logger.info(f"Detected {len(unique_speakers)} speaker(s): {', '.join(sorted(unique_speakers))}")
            
            return segments
            
        except Exception as e:
            logger.error(f"Speaker diarization failed: {e}")
            return []
    
    def get_speaker_at_time(self, speaker_segments, time_sec):
        """
        Get the speaker at a specific time.
        
        Args:
            speaker_segments: Output from identify_speakers()
            time_sec: Time in seconds
        
        Returns:
            Speaker label (e.g., "SPEAKER_00") or None
        """
        for seg in speaker_segments:
            if seg["start"] <= time_sec <= seg["end"]:
                return seg["speaker"]
        return None
    
    def merge_with_transcription(self, speaker_segments, transcription_segments):
        """
        Merge speaker labels with transcription segments.
        
        Args:
            speaker_segments: Output from identify_speakers()
            transcription_segments: List of transcription segments with start/end/text
        
        Returns:
            Transcription segments with speaker labels added
        """
        if not speaker_segments:
            return transcription_segments
        
        # Add speaker label to each transcription segment
        for trans_seg in transcription_segments:
            # Use middle of segment as reference point
            mid_time = (trans_seg["start"] + trans_seg["end"]) / 2
            speaker = self.get_speaker_at_time(speaker_segments, mid_time)
            
            # Map to friendly name (SPEAKER_00 → Speaker 1)
            if speaker:
                speaker_num = int(speaker.split("_")[-1]) + 1
                trans_seg["speaker"] = f"Speaker {speaker_num}"
            else:
                trans_seg["speaker"] = "Unknown"
        
        return transcription_segments
    
    @staticmethod
    def format_for_document(transcription_segments):
        """
        Format transcription with speaker labels for document output.
        
        Args:
            transcription_segments: Segments with speaker labels
        
        Returns:
            Formatted string with speaker labels and text
        """
        output = []
        current_speaker = None
        current_text = []
        start_time = None
        end_time = None
        
        for seg in transcription_segments:
            speaker = seg.get("speaker", "Unknown")
            
            if speaker != current_speaker:
                # Speaker changed - output previous speaker's text
                if current_speaker:
                    timestamp = f"[{_format_time(start_time)} - {_format_time(end_time)}]"
                    output.append(f"{timestamp} {current_speaker}:")
                    output.append(" ".join(current_text))
                    output.append("")  # Blank line
                
                # Start new speaker section
                current_speaker = speaker
                current_text = [seg["text"]]
                start_time = seg["start"]
                end_time = seg["end"]
            else:
                # Same speaker - append text
                current_text.append(seg["text"])
                end_time = seg["end"]
        
        # Output final speaker's text
        if current_speaker:
            timestamp = f"[{_format_time(start_time)} - {_format_time(end_time)}]"
            output.append(f"{timestamp} {current_speaker}:")
            output.append(" ".join(current_text))
        
        return "\n".join(output)


def _format_time(seconds):
    """Format seconds as MM:SS"""
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes:02d}:{secs:02d}"


def is_diarization_available():
    """Check if speaker diarization is available."""
    return PYANNOTE_AVAILABLE


if __name__ == "__main__":
    # Test
    if is_diarization_available():
        print("✓ Speaker diarization available")
    else:
        print("✗ Speaker diarization not available")
