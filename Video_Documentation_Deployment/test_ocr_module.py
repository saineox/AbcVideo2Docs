from src.ocr_utils import get_ocr_handler
import os
import glob

def test_ocr():
    with open("test_result.txt", "w") as f:
        f.write("Testing OCR Handler...\n")
        handler = get_ocr_handler()
        
        if not handler.reader:
            f.write("FAIL: handler.reader is None. OCR not available.\n")
            return

        # Find a sample image
        images = glob.glob("outputs/**/images/*.png", recursive=True)
        if not images:
            f.write("FAIL: No sample images found in outputs/\n")
            return

        sample = images[0]
        f.write(f"Testing on image: {sample}\n")
        
        text = handler.extract_text(sample)
        f.write("--- Extracted Text ---\n")
        f.write(text + "\n")
        f.write("----------------------\n")
        
        if text:
            f.write("SUCCESS: Text extracted.\n")
        else:
            f.write("WARNING: No text extracted.\n")

if __name__ == "__main__":
    test_ocr()
