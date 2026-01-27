
import sys
import os
import logging

# Add current dir to path
sys.path.append(os.getcwd())

try:
    from src.documenter import VideoDocumenter
    print("Successfully imported VideoDocumenter")
except ImportError as e:
    print(f"Failed to import VideoDocumenter: {e}")
    sys.exit(1)

# Mock Config
config = {
    "transcription": {
        "enabled": True,
        "engine": "google",
        "language": "en-US"
    },
    "processing": {
        "output_format": "docx",
        "include_screenshots": True
    },
    "ocr_enabled": False,
    "input_directory": ".",
    "output_directory": "."
}

print("Initializing VideoDocumenter with engine='google'...")

try:
    doc = VideoDocumenter(config)
    
    print(f"Documenter Initialized.")
    print(f"transcription_engine: {doc.transcription_engine}")
    print(f"use_whisper: {doc.use_whisper}")
    
    if doc.transcriber:
        print(f"Transcriber Type: {type(doc.transcriber).__name__}")
    else:
        print("Transcriber: None")

    if doc.use_whisper == False and doc.transcription_engine == "google":
        print("PASS: Logic correctly identifies Google engine.")
    else:
        print("FAIL: Logic failed to identify Google engine.")

except Exception as e:
    print(f"Exception during initialization: {e}")
    import traceback
    traceback.print_exc()
