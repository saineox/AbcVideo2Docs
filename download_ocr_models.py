"""
Download EasyOCR Models for Offline Installation
Run this on a computer WITH internet connection
"""

import os
import sys
from pathlib import Path
import shutil

def download_ocr_models():
    """Download EasyOCR models"""
    print("\n" + "="*60)
    print("Downloading EasyOCR Models")
    print("="*60)
    
    try:
        import easyocr
    except ImportError:
        print("❌ easyocr not installed.")
        print("Please run: pip install easyocr")
        return False
    
    # Default languages
    languages = ['en']
    
    print("\n📋 Default language: English (en)")
    extra = input("Add more languages? (e.g., 'hi,mr' for Hindi+Marathi, or press Enter): ").strip()
    
    if extra:
        languages.extend([lang.strip() for lang in extra.split(',')])
    
    print(f"\n📥 Downloading models for: {languages}")
    
    try:
        # This will download the models
        reader = easyocr.Reader(languages, gpu=False)
        print(f"✅ OCR models downloaded for: {languages}")
    except Exception as e:
        print(f"❌ Failed to download OCR models: {e}")
        return False
    
    # Package models
    print("\n📦 Packaging models for offline use...")
    
    src_dir = Path.home() / ".EasyOCR"
    dst_dir = Path("offline_ocr_models")
    
    if src_dir.exists():
        if dst_dir.exists():
            shutil.rmtree(dst_dir)
        shutil.copytree(src_dir, dst_dir)
        
        total_size = sum(f.stat().st_size for f in dst_dir.rglob("*") if f.is_file())
        print(f"✅ Packaged to: {dst_dir.absolute()}")
        print(f"   Size: {total_size / (1024*1024):.1f} MB")
    else:
        print("⚠️  EasyOCR cache not found")
        return False
    
    return True

if __name__ == "__main__":
    print("="*60)
    print("Video Documentation Project")
    print("EasyOCR Model Downloader")
    print("="*60)
    
    if download_ocr_models():
        print("\n✅ OCR models downloaded successfully!")
        print("\nNext: Transfer 'offline_ocr_models' folder to target machine")
    else:
        print("\n❌ Download failed")
        sys.exit(1)
