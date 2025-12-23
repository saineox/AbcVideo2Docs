"""
Snapshot Manager - Track and compare screenshot states over time.

This module provides functionality to:
- Track snapshot metadata (OCR text, regions, timestamps)
- Detect screen clearing events
- Compare consecutive snapshots
- Store snapshot history for reference
"""

import hashlib
from typing import Dict, List, Optional, Any
from difflib import SequenceMatcher


class SnapshotManager:
    """Manages snapshot state tracking and comparison."""
    
    def __init__(self, max_history: int = 3, clearing_threshold: float = 0.8):
        """
        Initialize the snapshot manager.
        
        Args:
            max_history: Maximum number of previous snapshots to retain
            clearing_threshold: Threshold for detecting screen clearing (0.0-1.0)
                               If text length reduces by this percentage, consider it cleared
        """
        self.max_history = max_history
        self.clearing_threshold = clearing_threshold
        self.snapshot_history: List[Dict[str, Any]] = []
        self.current_index = 0
    
    def reset(self):
        """Reset the snapshot history (called at start of each video)."""
        self.snapshot_history.clear()
        self.current_index = 0
    
    def _calculate_text_hash(self, text: str) -> str:
        """Calculate SHA256 hash of text content."""
        return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate similarity ratio between two text strings.
        
        Returns:
            Float between 0.0 (completely different) and 1.0 (identical)
        """
        if not text1 and not text2:
            return 1.0
        if not text1 or not text2:
            return 0.0
        
        return SequenceMatcher(None, text1, text2).ratio()
    
    def _detect_screen_cleared(self, previous_text: str, current_text: str) -> bool:
        """
        Detect if the screen was likely cleared between snapshots.
        
        Args:
            previous_text: OCR text from previous snapshot
            current_text: OCR text from current snapshot
        
        Returns:
            True if screen clearing is detected
        """
        if not previous_text:
            return False
        
        prev_len = len(previous_text.strip())
        curr_len = len(current_text.strip())
        
        # If current text is significantly shorter (e.g., >80% reduction)
        if prev_len > 0:
            reduction_ratio = 1 - (curr_len / prev_len)
            if reduction_ratio >= self.clearing_threshold:
                return True
        
        # Additional heuristic: Check for common clearing patterns
        # If previous had content but current is nearly empty
        if prev_len > 50 and curr_len < 10:
            return True
        
        return False
    
    def _generate_diff(self, previous_text: str, current_text: str) -> Dict[str, Any]:
        """
        Generate a diff between two text snapshots.
        
        Returns:
            Dictionary containing:
            - added_lines: List of lines added
            - removed_lines: List of lines removed
            - similarity: Similarity ratio (0.0-1.0)
        """
        prev_lines = previous_text.split('\n') if previous_text else []
        curr_lines = current_text.split('\n') if current_text else []
        
        # Find added and removed lines (simple approach)
        prev_set = set(prev_lines)
        curr_set = set(curr_lines)
        
        added = list(curr_set - prev_set)
        removed = list(prev_set - curr_set)
        
        similarity = self._calculate_similarity(previous_text, current_text)
        
        return {
            'added_lines': added,
            'removed_lines': removed,
            'lines_added_count': len(added),
            'lines_removed_count': len(removed),
            'similarity': similarity
        }
    
    def store_snapshot(
        self,
        timestamp: float,
        frame_index: int,
        ocr_text: str,
        regions_detected: Optional[List[Dict]] = None,
        image_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Store a snapshot and generate metadata including comparison with previous.
        
        Args:
            timestamp: Timestamp in seconds
            frame_index: Frame index number
            ocr_text: Extracted OCR text
            regions_detected: List of detected regions (terminal/code blocks)
            image_path: Path to the screenshot image
        
        Returns:
            Dictionary containing snapshot metadata and comparison results
        """
        # Get previous snapshot for comparison
        previous_snapshot = self.get_previous_state()
        
        # Calculate metadata
        text_hash = self._calculate_text_hash(ocr_text)
        text_length = len(ocr_text.strip())
        
        # Detect screen clearing
        cleared_detected = False
        if previous_snapshot:
            cleared_detected = self._detect_screen_cleared(
                previous_snapshot.get('ocr_text', ''),
                ocr_text
            )
        
        # Generate diff with previous snapshot
        changes = None
        if previous_snapshot:
            changes = self._generate_diff(
                previous_snapshot.get('ocr_text', ''),
                ocr_text
            )
        
        # Create snapshot state
        snapshot_state = {
            'timestamp': timestamp,
            'frame_index': frame_index,
            'ocr_text': ocr_text,
            'ocr_text_length': text_length,
            'ocr_text_hash': text_hash,
            'regions_detected': regions_detected or [],
            'image_path': image_path,
            'cleared_detected': cleared_detected,
            'changes_from_previous': changes
        }
        
        # Add to history
        self.snapshot_history.append(snapshot_state)
        
        # Maintain max history size
        if len(self.snapshot_history) > self.max_history:
            self.snapshot_history.pop(0)
        
        self.current_index += 1
        
        return snapshot_state
    
    def get_previous_state(self, offset: int = 1) -> Optional[Dict[str, Any]]:
        """
        Get the previous snapshot state.
        
        Args:
            offset: How many snapshots back (1 = immediate previous, 2 = two snapshots ago)
        
        Returns:
            Previous snapshot state dictionary or None if not available
        """
        if len(self.snapshot_history) >= offset:
            return self.snapshot_history[-offset]
        return None
    
    def get_snapshot_history(self) -> List[Dict[str, Any]]:
        """Get the full snapshot history."""
        return self.snapshot_history.copy()
    
    def get_changes_summary(self, snapshot_state: Dict[str, Any]) -> str:
        """
        Generate a human-readable summary of changes from previous snapshot.
        
        Args:
            snapshot_state: The current snapshot state
        
        Returns:
            Formatted string summarizing changes
        """
        if not snapshot_state.get('changes_from_previous'):
            return "First snapshot - no previous state"
        
        changes = snapshot_state['changes_from_previous']
        cleared = snapshot_state.get('cleared_detected', False)
        similarity = changes.get('similarity', 0.0)
        added = changes.get('lines_added_count', 0)
        removed = changes.get('lines_removed_count', 0)
        
        summary_parts = []
        
        if cleared:
            summary_parts.append("⚠ Screen clearing detected")
        
        if similarity >= 0.95:
            summary_parts.append("Minimal changes")
        elif similarity >= 0.70:
            summary_parts.append("Moderate changes")
        else:
            summary_parts.append("Significant changes")
        
        if added > 0 or removed > 0:
            summary_parts.append(f"{added} lines added, {removed} lines removed")
        
        summary_parts.append(f"Similarity: {similarity:.1%}")
        
        return " | ".join(summary_parts)


def get_snapshot_manager(max_history: int = 3, clearing_threshold: float = 0.8) -> SnapshotManager:
    """
    Factory function to create a SnapshotManager instance.
    
    Args:
        max_history: Maximum number of previous snapshots to retain
        clearing_threshold: Threshold for detecting screen clearing
    
    Returns:
        SnapshotManager instance
    """
    return SnapshotManager(max_history, clearing_threshold)
