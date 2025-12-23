"""
Region detection module for identifying terminal windows and code blocks in screenshots.
Uses computer vision techniques to find high-contrast text regions suitable for OCR.
"""

import logging
import numpy as np
import cv2
from typing import List, Dict, Tuple

logger = logging.getLogger("VideoDocs")

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    logger.warning("OpenCV not installed. Region detection will be disabled.")


class RegionDetector:
    def __init__(self, min_confidence=0.7):
        """
        Initialize the region detector.
        
        Args:
            min_confidence: Minimum confidence score (0.0-1.0) to accept a detected region
        """
        self.min_confidence = min_confidence
        
    def detect_terminal_regions(self, image_path: str) -> List[Dict]:
        """
        Detect terminal window regions in an image.
        Looks for dark rectangular areas with high-contrast text.
        
        Returns:
            List of detected regions with format:
            [{"bbox": (x, y, w, h), "confidence": float, "type": "terminal"}]
        """
        if not CV2_AVAILABLE:
            return []
        
        try:
            img = cv2.imread(image_path)
            if img is None:
                logger.warning(f"Failed to load image: {image_path}")
                return []
            
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            height, width = gray.shape
            
            regions = []
            
            # Method 1: Detect dark regions (common for terminals)
            # Threshold to find dark areas
            _, dark_mask = cv2.threshold(gray, 80, 255, cv2.THRESH_BINARY_INV)
            
            # Find contours in dark areas
            contours, _ = cv2.findContours(dark_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            for contour in contours:
                x, y, w, h = cv2.boundingRect(contour)
                
                # Filter by size: should be reasonably large (at least 20% of image)
                area_ratio = (w * h) / (width * height)
                if area_ratio < 0.15 or area_ratio > 0.95:
                    continue
                
                # Check aspect ratio: terminals are usually rectangular
                aspect_ratio = w / h if h > 0 else 0
                if aspect_ratio < 0.5 or aspect_ratio > 5.0:
                    continue
                
                # Analyze the region for text characteristics
                roi = gray[y:y+h, x:x+w]
                
                # Check for high contrast (text vs background)
                std_dev = np.std(roi)
                if std_dev < 20:  # Low contrast, probably not text
                    continue
                
                # Calculate confidence based on darkness and contrast
                mean_intensity = np.mean(roi)
                darkness_score = 1.0 - (mean_intensity / 255.0)
                contrast_score = min(std_dev / 80.0, 1.0)
                confidence = (darkness_score * 0.4 + contrast_score * 0.6)
                
                if confidence >= self.min_confidence:
                    regions.append({
                        "bbox": (x, y, w, h),
                        "confidence": confidence,
                        "type": "terminal"
                    })
            
            # Method 2: Detect high-contrast text regions (for light terminals or code editors)
            edges = cv2.Canny(gray, 50, 150)
            edge_contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            for contour in edge_contours:
                x, y, w, h = cv2.boundingRect(contour)
                
                # Similar filtering
                area_ratio = (w * h) / (width * height)
                if area_ratio < 0.15 or area_ratio > 0.95:
                    continue
                
                aspect_ratio = w / h if h > 0 else 0
                if aspect_ratio < 0.5 or aspect_ratio > 5.0:
                    continue
                
                roi = gray[y:y+h, x:x+w]
                
                # High edge density suggests text
                roi_edges = edges[y:y+h, x:x+w]
                edge_density = np.count_nonzero(roi_edges) / (w * h)
                
                if edge_density < 0.05:  # Too few edges
                    continue
                
                # Check for horizontal line patterns (typical in terminals/code)
                horizontal_projection = np.sum(roi_edges, axis=1)
                line_peaks = np.where(horizontal_projection > w * 0.3)[0]
                
                if len(line_peaks) < 3:  # Need at least a few lines
                    continue
                
                confidence = min(edge_density * 10, 1.0) * 0.8
                
                if confidence >= self.min_confidence:
                    # Check if this overlaps with existing regions
                    overlaps = False
                    for existing in regions:
                        ex, ey, ew, eh = existing["bbox"]
                        if self._bbox_overlap((x, y, w, h), (ex, ey, ew, eh)) > 0.5:
                            overlaps = True
                            break
                    
                    if not overlaps:
                        regions.append({
                            "bbox": (x, y, w, h),
                            "confidence": confidence,
                            "type": "code_editor"
                        })
            
            # Sort by confidence and return top regions
            regions.sort(key=lambda r: r["confidence"], reverse=True)
            logger.info(f"Detected {len(regions)} terminal/code regions in {image_path}")
            
            return regions[:3]  # Return top 3 regions max
            
        except Exception as e:
            logger.error(f"Error detecting regions in {image_path}: {e}")
            return []
    
    def _bbox_overlap(self, bbox1: Tuple, bbox2: Tuple) -> float:
        """Calculate overlap ratio between two bounding boxes."""
        x1, y1, w1, h1 = bbox1
        x2, y2, w2, h2 = bbox2
        
        # Calculate intersection
        x_left = max(x1, x2)
        y_top = max(y1, y2)
        x_right = min(x1 + w1, x2 + w2)
        y_bottom = min(y1 + h1, y2 + h2)
        
        if x_right < x_left or y_bottom < y_top:
            return 0.0
        
        intersection = (x_right - x_left) * (y_bottom - y_top)
        area1 = w1 * h1
        area2 = w2 * h2
        
        return intersection / min(area1, area2)
    
    def extract_region_image(self, image_path: str, bbox: Tuple) -> np.ndarray:
        """
        Extract a region from an image based on bounding box.
        
        Args:
            image_path: Path to the source image
            bbox: Bounding box (x, y, w, h)
            
        Returns:
            Cropped image as numpy array
        """
        if not CV2_AVAILABLE:
            return None
        
        try:
            img = cv2.imread(image_path)
            x, y, w, h = bbox
            return img[y:y+h, x:x+w]
        except Exception as e:
            logger.error(f"Error extracting region: {e}")
            return None


def get_region_detector(min_confidence=0.7):
    """Factory function to create a RegionDetector instance."""
    return RegionDetector(min_confidence=min_confidence)
