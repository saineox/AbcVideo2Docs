# Implementation Plan: Phase 2 - Recursion & Speed

## Goals
1.  **Nested Support**: Recursively find videos in `inputs/` and mirror their folder structure in `outputs/`.
2.  **Parallel Processing**: Use multi-threading/multi-processing to maximize CPU/IO usage.
3.  **Configurable Workers**: Allow user to define max workers (default to CPU count).

## Technical Implementation

### 1. Refactor `VideoDocumenter.run()`
-   **Discovery**: Switch from `glob.glob("*.mp4")` to `glob.glob("**/*.mp4", recursive=True)`.
-   **Path Logic**:
    ```python
    rel_path = os.path.relpath(video_path, self.input_dir)
    target_subdir = os.path.join(self.output_dir, os.path.dirname(rel_path))
    os.makedirs(target_subdir, exist_ok=True)
    ```
-   **Concurrency**:
    -   Use `concurrent.futures.ProcessPoolExecutor`.
    -   Add `max_workers` to config.

### 2. File Organization
-   Generate `[VideoName].docx` inside the corresponding output subfolder.

## Verification
1.  Create `inputs/Subfolder_Test/`.
2.  Move a video there.
3.  Run `main.py` with `max_workers=2`.
4.  Verify `outputs/Subfolder_Test/` exists and contains the DOCX.
