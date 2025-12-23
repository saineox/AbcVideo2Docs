"""
Image utilities for screenshot deduplication and comparison.
Uses perceptual hashing to detect similar/duplicate images.
"""

import logging
from PIL import Image

try:
    import imagehash
    IMAGEHASH_AVAILABLE = True
except ImportError:
    IMAGEHASH_AVAILABLE = False

logger = logging.getLogger("VideoDocs")


class ImageDeduplicator:
    def __init__(self, similarity_threshold=0.95):
        """
        Initialize with a similarity threshold (0.0 to 1.0).
        Images with similarity >= threshold are considered duplicates.
        """
        self.similarity_threshold = similarity_threshold
        self.previous_hash = None
        self.previous_path = None
        
    def is_duplicate(self, image_path):
        """
        Check if the current image is a duplicate of the previous one.
        Returns (is_duplicate: bool, similarity: float)
        """
        if not IMAGEHASH_AVAILABLE:
            return False, 0.0
            
        try:
            img = Image.open(image_path)
            current_hash = imagehash.phash(img)
            
            if self.previous_hash is None:
                self.previous_hash = current_hash
                self.previous_path = image_path
                return False, 0.0
            
            # Calculate similarity (hash difference)
            # phash returns hamming distance; lower = more similar
            # Max hamming distance for 64-bit hash is 64
            hash_diff = current_hash - self.previous_hash
            similarity = 1.0 - (hash_diff / 64.0)
            
            is_dup = similarity >= self.similarity_threshold
            
            # Update previous hash for next comparison
            self.previous_hash = current_hash
            self.previous_path = image_path
            
            return is_dup, similarity
            
        except Exception as e:
            logger.error(f"Error comparing images: {e}")
            return False, 0.0
    
    def reset(self):
        """Reset the deduplicator state for a new video."""
        self.previous_hash = None
        self.previous_path = None


def get_image_deduplicator(threshold=0.95):
    return ImageDeduplicator(similarity_threshold=threshold)
