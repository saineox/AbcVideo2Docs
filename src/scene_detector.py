"""
Smart scene detection for intelligent screenshot capture.
Detects significant changes in video content to avoid duplicate screenshots.
"""

import cv2
import numpy as np
import logging
from skimage.metrics import structural_similarity as ssim

logger = logging.getLogger("VideoDocs")


class SceneDetector:
    """
    Intelligent scene change detection using multiple methods.
    """
    
    def __init__(self, method='hybrid', sensitivity=0.3, min_interval=5, max_interval=120):
        """
        Initialize scene detector.
        
        Args:
            method: 'histogram' (fast), 'ssim' (precise), 'hybrid' (recommended)
            sensitivity: 0.1 (very sensitive) to 0.9 (only major changes)
            min_interval: Minimum seconds between screenshots
            max_interval: Maximum seconds between screenshots (force capture)
        """
        self.method = method
        self.sensitivity = sensitivity
        self.min_interval = min_interval
        self.max_interval = max_interval
    
    def detect_scene_changes(self, video_path, max_analysis_time=60):
        """
        Analyze video and return timestamps where content changes significantly.
        
        Args:
            video_path: Path to video file
            max_analysis_time: Maximum seconds to spend analyzing (default 60s)
        
        Returns:
            List of timestamps (in seconds) where screenshots should be taken
            None if detection fails
        """
        timestamps = []
        
        try:
            import time
            start_time = time.time()
            
            cap = cv2.VideoCapture(video_path)
            
            # Check if video opened successfully
            if not cap.isOpened():
                logger.error("Failed to open video file for scene detection")
                cap.release()
                return None
            
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = total_frames / fps if fps > 0 else 0
            
            if fps <= 0 or total_frames <= 0:
                logger.error("Could not read video properties for scene detection")
                cap.release()
                return None
            
            logger.info(f"Analyzing video: {duration:.1f}s, {fps:.1f} fps, {total_frames} frames")
            logger.info(f"Scene detection: method={self.method}, sensitivity={self.sensitivity}")
            
            # Sample every second for analysis
            sample_interval = max(1, int(fps))
            
            prev_frame = None
            last_capture_time = -self.min_interval  # Allow first frame
            frame_count = 0
            
            while True:
                # Check timeout
                elapsed = time.time() - start_time
                if elapsed > max_analysis_time:
                    logger.warning(f"Scene detection timeout after {elapsed:.1f}s - using partial results")
                    break
                
                ret, frame = cap.read()
                if not ret:
                    break
                
                current_time = frame_count / fps
                
                # Check if we should analyze this frame
                if frame_count % sample_interval == 0:
                    # Force capture if max_interval exceeded
                    if current_time - last_capture_time >= self.max_interval:
                        timestamps.append(current_time)
                        last_capture_time = current_time
                        prev_frame = self._prepare_frame(frame)
                        logger.debug(f"Forced capture at {current_time:.1f}s (max interval)")
                    
                    # Check for scene change
                    elif prev_frame is not None:
                        if current_time - last_capture_time >= self.min_interval:
                            try:
                                if self._is_scene_change(prev_frame, frame):
                                    timestamps.append(current_time)
                                    last_capture_time = current_time
                                    prev_frame = self._prepare_frame(frame)
                                    logger.debug(f"Scene change detected at {current_time:.1f}s")
                            except Exception as e:
                                logger.warning(f"Error comparing frames at {current_time:.1f}s: {e}")
                    else:
                        # First frame
                        timestamps.append(current_time)
                        last_capture_time = current_time
                        prev_frame = self._prepare_frame(frame)
                
                frame_count += 1
            
            cap.release()
            
            logger.info(f"Scene detection complete: {len(timestamps)} scenes detected in {duration:.1f}s video")
            return timestamps if timestamps else None
            
        except Exception as e:
            logger.error(f"Scene detection failed: {e}")
            try:
                cap.release()
            except:
                pass
            return None
    
    def _prepare_frame(self, frame):
        """Prepare frame for comparison (resize, convert to grayscale)."""
        # Resize to speed up comparison
        small = cv2.resize(frame, (320, 240))
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        return gray
    
    def _is_scene_change(self, frame1, frame2):
        """
        Determine if there's a significant change between two frames.
        
        Args:
            frame1: Previous frame (grayscale)
            frame2: Current frame (BGR)
        
        Returns:
            True if significant change detected
        """
        frame2_gray = self._prepare_frame(frame2)
        
        if self.method == 'histogram':
            return self._histogram_diff(frame1, frame2_gray)
        elif self.method == 'ssim':
            return self._ssim_diff(frame1, frame2_gray)
        elif self.method == 'hybrid':
            # Fast histogram check first
            if self._histogram_diff(frame1, frame2_gray):
                # Verify with SSIM for accuracy
                return self._ssim_diff(frame1, frame2_gray)
            return False
        else:
            return self._histogram_diff(frame1, frame2_gray)
    
    def _histogram_diff(self, frame1, frame2):
        """Compare frames using histogram difference (fast)."""
        hist1 = cv2.calcHist([frame1], [0], None, [256], [0, 256])
        hist2 = cv2.calcHist([frame2], [0], None, [256], [0, 256])
        
        # Normalize histograms
        hist1 = cv2.normalize(hist1, hist1).flatten()
        hist2 = cv2.normalize(hist2, hist2).flatten()
        
        # Calculate correlation (higher = more similar)
        correlation = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
        
        # Convert to difference (lower = more similar)
        difference = 1.0 - correlation
        
        # Check against threshold
        return difference > self.sensitivity
    
    def _ssim_diff(self, frame1, frame2):
        """Compare frames using structural similarity (precise)."""
        try:
            # Calculate SSIM
            similarity, _ = ssim(frame1, frame2, full=True)
            
            # Convert to difference
            difference = 1.0 - similarity
            
            # Check against threshold
            return difference > self.sensitivity
        except Exception as e:
            logger.warning(f"SSIM comparison failed: {e}")
            # Fallback to histogram
            return self._histogram_diff(frame1, frame2)


def get_scene_detector(method='hybrid', sensitivity=0.3, min_interval=5, max_interval=120):
    """
    Factory function to create a scene detector.
    
    Args:
        method: Detection method
        sensitivity: Change sensitivity threshold
        min_interval: Minimum seconds between captures
        max_interval: Maximum seconds between captures
    """
    return SceneDetector(method, sensitivity, min_interval, max_interval)


if __name__ == "__main__":
    # Test
    import sys
    if len(sys.argv) > 1:
        detector = SceneDetector(method='hybrid', sensitivity=0.3)
        timestamps = detector.detect_scene_changes(sys.argv[1])
        if timestamps:
            print(f"Detected {len(timestamps)} scene changes:")
            for t in timestamps:
                print(f"  {t:.1f}s")
    else:
        print("Usage: python scene_detector.py <video_path>")
