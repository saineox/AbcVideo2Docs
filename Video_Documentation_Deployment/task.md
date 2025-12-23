# Task: Enhance Video Documentation Project

## Core Objectives
- [x] **Switch Output to DOCX**: Generate native Word documents instead of Markdown with links.
- [x] **Synchronize Content**: Interleave screenshots and transcription text chronologically (Screenshot T -> Text T..T+interval).
- [ ] **Capture Command Line**: Ensure critical screens are captured (via tighter intervals or ensuring sync).

## Implementation Steps
- [x] Update `requirements.txt` with `python-docx`.
- [x] Refactor `src/documenter.py`:
    - [x] Import `docx`.
    - [x] Merge audio extraction, transcription, and screenshot loops into a single chronological loop.
    - [x] Implement `generate_docx` method.
- [x] Update `main.py` to support the new class methods.
- [x] User Verification ("Keto Test").

## New Features (Phase 2)
- [x] **Nested Folder Support**: Process subdirectories in `inputs/` and mirror structure to `outputs/`.
- [x] **Parallel Processing**: Process multiple videos simultaneously to improve speed.

## Optimization (Phase 3)
- [x] **Hardware Acceleration**: Detect Intel CPU/GPU and enable QuickSync for ffmpeg/moviepy.
- [x] **Speed Improvements**: Optimize processing logic (e.g., faster audio extraction).
