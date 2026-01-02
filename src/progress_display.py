"""
Progress Display Module
Professional visual progress tracking for video documentation processing.
"""

import sys
import time
from datetime import datetime, timedelta

class ProgressDisplay:
    """
    Visual progress display for video processing pipeline.
    Shows real-time status with progress bars and timing.
    """
    
    def __init__(self, total_videos=1):
        self.total_videos = total_videos
        self.current_video = 0
        self.current_video_name = ""
        self.start_time = None
        self.video_start_time = None
        self.stages = {
            "scene_detection": "🔍 Scene Analysis",
            "screenshot": "📸 Screenshots",
            "transcription": "🎙️ Transcription",
            "ocr": "📝 OCR Text",
            "document": "📄 Document"
        }
        # Define stage order for subtask counting
        self.stage_order = ["scene_detection", "screenshot", "transcription", "ocr", "document"]
        self.current_stage = None
        self.current_stage_index = 0
        self.total_stages = len(self.stage_order)
        self.stage_progress = 0
        self.stage_total = 100
    
    def start(self):
        """Start the overall process timer."""
        self.start_time = datetime.now()
        self._clear_line()
        print("\n" + "="*60)
        print("🎬 VIDEO DOCUMENTATION PROCESSING")
        print("="*60)
        print(f"📁 Total Videos: {self.total_videos}")
        print(f"⏱️  Started: {self.start_time.strftime('%H:%M:%S')}")
        print("="*60 + "\n")
    
    def start_video(self, video_name, video_index=None):
        """Start processing a new video."""
        self.video_start_time = datetime.now()
        self.current_stage_index = 0  # Reset subtask counter
        
        if video_index is not None:
            self.current_video = video_index
        else:
            self.current_video += 1
        
        # Truncate long names
        if len(video_name) > 40:
            self.current_video_name = video_name[:37] + "..."
        else:
            self.current_video_name = video_name
        
        remaining = self.total_videos - self.current_video + 1
        print(f"\n{'─'*60}")
        print(f"📹 [{self.current_video}/{self.total_videos}] {self.current_video_name}")
        print(f"   (After this: {remaining - 1} videos remaining)")
        print(f"{'─'*60}")
    
    def update_stage(self, stage_key, message=None, progress=None, total=None):
        """Update the current processing stage."""
        self.current_stage = stage_key
        
        if progress is not None:
            self.stage_progress = progress
        if total is not None:
            self.stage_total = total
        
        stage_name = self.stages.get(stage_key, f"⚙️ {stage_key}")
        
        # Build progress bar
        if self.stage_total > 0:
            pct = min(100, int((self.stage_progress / self.stage_total) * 100))
            bar_width = 30
            filled = int(bar_width * pct / 100)
            bar = "█" * filled + "░" * (bar_width - filled)
            progress_str = f"[{bar}] {pct:3d}%"
        else:
            progress_str = "[Processing...]"
        
        # Build status line
        if message:
            status = f"   {stage_name}: {message}"
        else:
            status = f"   {stage_name} {progress_str}"
        
        self._update_line(status)
    
    def complete_stage(self, stage_key, result_message=None):
        """Mark a stage as complete."""
        stage_name = self.stages.get(stage_key, f"⚙️ {stage_key}")
        
        # Update stage index
        if stage_key in self.stage_order:
            self.current_stage_index = self.stage_order.index(stage_key) + 1
        
        subtask_str = f"[{self.current_stage_index}/{self.total_stages}]"
        
        if result_message:
            print(f"   ✅ {subtask_str} {stage_name}: {result_message}")
        else:
            print(f"   ✅ {subtask_str} {stage_name}: Complete")
    
    def error_stage(self, stage_key, error_message):
        """Mark a stage as failed."""
        stage_name = self.stages.get(stage_key, f"⚙️ {stage_key}")
        print(f"   ❌ {stage_name}: {error_message}")
    
    def complete_video(self, success=True, output_file=None):
        """Mark current video as complete."""
        elapsed = datetime.now() - self.video_start_time
        elapsed_str = self._format_duration(elapsed)
        
        remaining = self.total_videos - self.current_video
        
        if success:
            print(f"\n   ✅ COMPLETE in {elapsed_str}")
            if output_file:
                print(f"   📄 Output: {output_file}")
        else:
            print(f"\n   ❌ FAILED after {elapsed_str}")
        
        # Show remaining count
        if remaining > 0:
            print(f"\n   📊 Progress: {self.current_video}/{self.total_videos} done | {remaining} remaining")
        else:
            print(f"\n   📊 Progress: {self.current_video}/{self.total_videos} done | All complete! 🎉")
    
    def finish(self):
        """Finish the overall process."""
        total_elapsed = datetime.now() - self.start_time
        elapsed_str = self._format_duration(total_elapsed)
        
        print("\n" + "="*60)
        print("🎉 PROCESSING COMPLETE")
        print("="*60)
        print(f"📹 Videos Processed: {self.current_video}/{self.total_videos}")
        print(f"⏱️  Total Time: {elapsed_str}")
        print(f"✅ Finished: {datetime.now().strftime('%H:%M:%S')}")
        print("="*60 + "\n")
    
    def _update_line(self, text):
        """Update the current line (for progress updates)."""
        # Use carriage return to overwrite the line
        sys.stdout.write(f"\r{text:<70}")
        sys.stdout.flush()
    
    def _clear_line(self):
        """Clear the current line."""
        sys.stdout.write("\r" + " "*70 + "\r")
        sys.stdout.flush()
    
    def _format_duration(self, delta):
        """Format a timedelta as a readable string."""
        total_seconds = int(delta.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        
        if hours > 0:
            return f"{hours}h {minutes}m {seconds}s"
        elif minutes > 0:
            return f"{minutes}m {seconds}s"
        else:
            return f"{seconds}s"


class SimpleProgress:
    """Simplified progress display for single operations."""
    
    def __init__(self, description, total=100):
        self.description = description
        self.total = total
        self.current = 0
        self.start_time = datetime.now()
        print(f"\n{description}...")
    
    def update(self, current, message=None):
        """Update progress."""
        self.current = current
        pct = min(100, int((current / self.total) * 100)) if self.total > 0 else 0
        
        bar_width = 40
        filled = int(bar_width * pct / 100)
        bar = "█" * filled + "░" * (bar_width - filled)
        
        if message:
            status = f"   [{bar}] {pct:3d}% - {message}"
        else:
            status = f"   [{bar}] {pct:3d}%"
        
        sys.stdout.write(f"\r{status:<70}")
        sys.stdout.flush()
    
    def complete(self, message=None):
        """Mark as complete."""
        elapsed = datetime.now() - self.start_time
        elapsed_sec = elapsed.total_seconds()
        
        sys.stdout.write("\r" + " "*70 + "\r")
        if message:
            print(f"   ✅ {self.description}: {message} ({elapsed_sec:.1f}s)")
        else:
            print(f"   ✅ {self.description}: Complete ({elapsed_sec:.1f}s)")


def get_progress_display(total_videos=1):
    """Factory function to get a progress display instance."""
    return ProgressDisplay(total_videos)


def get_simple_progress(description, total=100):
    """Factory function to get a simple progress display."""
    return SimpleProgress(description, total)


# Demo/test
if __name__ == "__main__":
    print("Testing Progress Display...")
    
    # Test full progress display
    progress = ProgressDisplay(total_videos=2)
    progress.start()
    
    # Video 1
    progress.start_video("TestVideo_Long_Name_That_Gets_Truncated.mp4")
    
    progress.update_stage("scene_detection", "Analyzing frames...")
    time.sleep(0.5)
    progress.complete_stage("scene_detection", "12 scenes detected")
    
    progress.update_stage("screenshot", progress=0, total=12)
    for i in range(12):
        progress.update_stage("screenshot", progress=i+1, total=12)
        time.sleep(0.1)
    progress.complete_stage("screenshot", "12 screenshots")
    
    progress.update_stage("transcription", "Processing audio...")
    time.sleep(0.5)
    progress.complete_stage("transcription", "45 segments")
    
    progress.update_stage("ocr", progress=0, total=12)
    for i in range(12):
        progress.update_stage("ocr", progress=i+1, total=12)
        time.sleep(0.05)
    progress.complete_stage("ocr", "234 words extracted")
    
    progress.update_stage("document", "Building document...")
    time.sleep(0.3)
    progress.complete_stage("document", "Saved to outputs/")
    
    progress.complete_video(success=True, output_file="outputs/TestVideo.docx")
    
    # Video 2
    progress.start_video("AnotherVideo.mp4")
    progress.update_stage("scene_detection", "Analyzing...")
    time.sleep(0.3)
    progress.error_stage("scene_detection", "Failed to open video")
    progress.complete_video(success=False)
    
    progress.finish()
    
    print("\nTesting Simple Progress...")
    sp = SimpleProgress("Downloading model", total=100)
    for i in range(100):
        sp.update(i+1, f"File {i+1}/100")
        time.sleep(0.02)
    sp.complete("All files downloaded")
