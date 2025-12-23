# Implementation Plan: DOCX Upgrade & Synchronization

## Goal
Replace the Markdown output with a professional `.docx` Word document containing embedded screenshots and synchronized transcription.

## Requirements
-   **Library**: `python-docx` for document generation.
-   **Logic**: "Interleaved" processing. Instead of separate passes for audio and video, we will process the timeline linearly.

## Proposed Code Structure (New `process_video` logic)
```python
def process_video_synchronized(self, video_path):
    # 1. Setup DOCX
    doc = Document()
    doc.add_heading(video_name, 0)
    
    # 2. Iterate by Time Interval (e.g., 60s)
    duration = get_duration(video_path)
    for t in range(0, duration, interval):
        
        # A. Capture Screenshot at time `t`
        image_path = capture_frame(video, t)
        
        # B. Transcribe Audio from `t` to `t + interval`
        audio_chunk = extract_audio_chunk(video, t, t + interval)
        text = transcribe(audio_chunk)
        
        # C. Write to Doc
        doc.add_picture(image_path, width=Inches(6))
        doc.add_paragraph(f"Timestamp: {t}s", style='Caption')
        doc.add_paragraph(text)
        
    # 3. Save
    doc.save(output_path)
```

## Changes Required
1.  **`requirements.txt`**: Add `python-docx`.
2.  **`src/documenter.py`**:
    -   Import `docx`.
    -   Rewrite `transcribe_audio_chunked` to accept start/end times or pre-cut chunks (using `pydub` might be cleaner here to slice the wav file, or `speech_recognition`'s `offset` and `duration` params).
    -   Rewrite `process_video` to use the loop above.

## Verification
-   Run on `TechRec 0009.mp4`.
-   Open the resulting `.docx` (User action) or verify file size > 0 (My action).
