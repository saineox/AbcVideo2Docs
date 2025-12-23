import logging
import warnings

# Suppress warnings from EasyOCR/Pytorch if needed
warnings.filterwarnings("ignore", category=UserWarning)

logger = logging.getLogger("VideoDocs")

try:
    import easyocr
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    logger.warning("EasyOCR not installed. OCR functionality will be disabled.")

class OCRHandler:
    def __init__(self, languages=['en']):
        self.reader = None
        if OCR_AVAILABLE:
            try:
                # Initialize reader - this might download models on first run
                logger.info("Initializing EasyOCR... (this may take a moment)")
                self.reader = easyocr.Reader(languages, gpu=False) # Default to CPU for compatibility/safety
                logger.info("EasyOCR initialized successfully.")
            except Exception as e:
                logger.error(f"Failed to initialize EasyOCR: {e}")
                self.reader = None
        
    def extract_text(self, image_path):
        """
        Extracts text from the given image path (full image).
        Returns a formatted string of detected text.
        """
        if not self.reader:
            return ""

        try:
            # detail=0 returns just the text list
            result = self.reader.readtext(image_path, detail=0)
            if result:
                # Join detected lines with newlines
                return "\n".join(result)
            return ""
        except Exception as e:
            logger.error(f"Error during OCR on {image_path}: {e}")
            return ""
    
    def extract_text_from_region(self, image_path, bbox):
        """
        Extract text from a specific region of an image.
        
        Args:
            image_path: Path to the image file
            bbox: Bounding box tuple (x, y, w, h)
            
        Returns:
            Extracted text as string
        """
        if not self.reader:
            return ""
        
        try:
            # Load and crop the image to the region
            from PIL import Image
            img = Image.open(image_path)
            x, y, w, h = bbox
            cropped = img.crop((x, y, x + w, y + h))
            
            # Save temporarily or process directly
            import tempfile
            import os
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                tmp_path = tmp.name
                cropped.save(tmp_path)
            
            try:
                # Extract text from cropped region
                result = self.reader.readtext(tmp_path, detail=0)
                text = "\n".join(result) if result else ""
                return text
            finally:
                # Clean up temp file
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
                    
        except Exception as e:
            logger.error(f"Error extracting text from region in {image_path}: {e}")
            return ""
    
    def extract_text_with_regions(self, image_path, regions=None):
        """
        Extract text using region detection for targeted OCR.
        
        Args:
            image_path: Path to the image file
            regions: List of detected regions from RegionDetector
                     Each region: {"bbox": (x,y,w,h), "confidence": float, "type": str}
        
        Returns:
            Dictionary with structured OCR results:
            {
                "regions": [
                    {"type": "terminal", "text": str, "confidence": float},
                    ...
                ],
                "full_text": str  # Fallback full-image OCR if no regions
            }
        """
        result = {
            "regions": [],
            "full_text": ""
        }
        
        if not self.reader:
            return result
        
        # If regions are provided, extract text from each
        if regions and len(regions) > 0:
            logger.info(f"Extracting text from {len(regions)} detected regions")
            for region in regions:
                bbox = region["bbox"]
                region_text = self.extract_text_from_region(image_path, bbox)
                
                if region_text.strip():
                    result["regions"].append({
                        "type": region["type"],
                        "text": region_text,
                        "confidence": region["confidence"]
                    })
        
        # If no regions detected or region extraction failed, fall back to full OCR
        if not result["regions"]:
            logger.info("No regions with text found, using full-image OCR")
            result["full_text"] = self.extract_text(image_path)
        
        return result

def get_ocr_handler(languages=['en']):
    return OCRHandler(languages)
