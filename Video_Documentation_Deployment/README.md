# Video Documentation Project

**Smart, Automated Video-to-Document Converter**

This tool automatically generates professional training documentation from video files. It extracts audio for transcription, captures screenshots at regular intervals, performs **OCR on screenshots**, detects **Linux commands**, and compiles everything into a synchronized **Word Document (.docx)**.

## Key Features
-   **🎤 Whisper Transcription**: Uses OpenAI's Whisper (via faster-whisper) for accurate, offline transcription with punctuation.
-   **📄 Native DOCX Output**: Generates editable Word documents.
-   **🔍 OCR Text Extraction**: Uses EasyOCR to extract on-screen text from screenshots.
-   **💻 Command Detection**: Automatically identifies and highlights Linux/Unix commands.
-   **🧹 Smart Deduplication**: Skips duplicate screenshots and repetitive OCR text.
-   **📊 Executive Summary**: Each document starts with a summary of duration, segments, commands, and word count.
-   **📂 Nested Folder Support**: Mirrors the folder structure of `inputs/` to `outputs/`.
-   **🎥 Multi-Format Support**: Supports `.mp4`, `.avi`, `.mov`, `.mkv`, `.ts`, and `.ts5` video files.
-   **🚀 Hardware Acceleration**: Utilizes Intel QuickSync via FFmpeg.
-   **⚡ Parallel Processing**: Processes multiple videos simultaneously.

## Project Structure
-   `inputs/`: Drop your video files here.
-   `outputs/`: Generated Word docs and images appear here.
-   `config/`: Contains `settings.json` for configuration.
-   `logs/`: Runtime logs (`app.log`).
-   `src/`: Core Python source code.

## Setup
1.  **Dependencies**: Python 3.10+ required.
2.  **Install Libraries**:
    ```bash
    pip install -r requirements.txt
    ```
3.  **First Run**: Whisper model will download automatically (~150MB for base model).

## Usage
1.  Place your videos in the `inputs` folder.
2.  Run the application:
    ```bash
    python main.py
    ```
3.  Find your documentation in the `outputs/` folder.

## Configuration (`config/settings.json`)

```json
{
    "frame_interval_seconds": 60,
    "video_extensions": [".mp4", ".avi", ".mov", ".mkv", ".ts", ".ts5"],
    "max_workers": 4,
    "hardware_acceleration": "auto",
    "ocr_enabled": true,
    "deduplication": {
        "enabled": true,
        "image_similarity_threshold": 0.95,
        "ocr_similarity_threshold": 0.90
    },
    "command_detection": {
        "enabled": true,
        "highlight_commands": true,
        "generate_index": true
    },
    "transcription": {
        "engine": "whisper",
        "whisper_model": "base"
    }
}
```

### Key Settings

| Setting | Description |
|---------|-------------|
| `transcription.engine` | `"whisper"` (recommended) or `"google"` (requires internet) |
| `transcription.whisper_model` | `"tiny"`, `"base"`, `"small"`, `"medium"`, `"large-v2"` |
| `deduplication.enabled` | Skip duplicate screenshots and OCR text |
| `command_detection.enabled` | Detect and highlight Linux commands |
| `ocr_enabled` | Extract text from screenshots |

## Transcription Engines

### Whisper (Recommended)
- **Offline**: No internet required
- **Accurate**: Better accuracy than Google API
- **Punctuation**: Adds punctuation automatically
- **Fast**: Uses faster-whisper (4x faster than original)
- **No Temp Files**: Processes video directly

### Google Speech API (Fallback)
- Requires internet connection
- Rate limits apply
- No punctuation
- Extracts audio to temp file

## Output Document Structure

1.  **Executive Summary** - Duration, segments, commands, words
2.  **Segments** - Screenshot, OCR Text (with commands), Transcription
3.  **Command Reference** - Alphabetized list of all detected commands
