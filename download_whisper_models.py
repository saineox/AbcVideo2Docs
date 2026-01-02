"""
Download Whisper Models for Offline Installation
Run this on a computer WITH internet connection
"""

import os
import sys
from pathlib import Path
import shutil

def download_whisper_models():
    """Download Faster-Whisper models"""
    print("\n" + "="*60)
    print("Downloading Faster-Whisper Models")
    print("="*60)
    
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("❌ faster-whisper not installed.")
        print("Please run: pip install faster-whisper")
        return False
    
    print("\n📋 Model sizes available:")
    print("   1. tiny   - ~75 MB  (fastest)")
    print("   2. base   - ~150 MB (recommended) ⭐")
    print("   3. small  - ~500 MB (better accuracy)")
    print("   4. medium - ~1.5 GB (very good)")
    print("   5. large  - ~3 GB   (best accuracy)")
    
    model_choice = input("\nWhich model to download? (1-5, default=2): ").strip()
    
    model_map = {
        '1': 'tiny',
        '2': 'base',
        '3': 'small',
        '4': 'medium',
        '5': 'large-v3',
        '': 'base'
    }
    
    model_size = model_map.get(model_choice, 'base')
    print(f"\n📥 Downloading {model_size} model...")
    
    try:
        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        print(f"✅ {model_size} model downloaded successfully")
    except Exception as e:
        print(f"❌ Failed to download {model_size}: {e}")
        return False
    
    # Package models
    print("\n📦 Packaging models for offline use...")
    
    src_dir = Path.home() / ".cache" / "huggingface"
    dst_dir = Path("offline_whisper_models")
    
    if src_dir.exists():
        if dst_dir.exists():
            shutil.rmtree(dst_dir)
        shutil.copytree(src_dir, dst_dir)
        
        total_size = sum(f.stat().st_size for f in dst_dir.rglob("*") if f.is_file())
        print(f"✅ Packaged to: {dst_dir.absolute()}")
        print(f"   Size: {total_size / (1024*1024):.1f} MB")
    else:
        print("⚠️  Whisper cache not found")
        return False
    
    return True

if __name__ == "__main__":
    print("="*60)
    print("Video Documentation Project")
    print("Whisper Model Downloader")
    print("="*60)
    
    if download_whisper_models():
        print("\n✅ Whisper models downloaded successfully!")
        print("\nNext: Transfer 'offline_whisper_models' folder to target machine")
    else:
        print("\n❌ Download failed")
        sys.exit(1)
