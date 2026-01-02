"""
Offline Dependency Downloader for Live Meeting Recorder
Downloads all required packages for offline installation
"""

import os
import subprocess
import sys

def create_offline_dir():
    """Create offline packages directory"""
    offline_dir = "live_recorder_offline"
    os.makedirs(offline_dir, exist_ok=True)
    return offline_dir

def download_dependencies(offline_dir):
    """Download all dependencies"""
    print("=" * 60)
    print("Live Meeting Recorder - Offline Dependency Downloader")
    print("=" * 60)
    
    # Requirements files
    requirements = [
        "live_recorder/requirements_live.txt",
        "requirements.txt"  # Main app requirements
    ]
    
    for req_file in requirements:
        if os.path.exists(req_file):
            print(f"\n📥 Downloading dependencies from {req_file}...")
            
            cmd = [
                sys.executable, "-m", "pip", "download",
                "-r", req_file,
                "-d", offline_dir,
                "--no-deps"  # Download specified packages only
            ]
            
            try:
                subprocess.run(cmd, check=True)
                print(f"✅ Downloaded from {req_file}")
            except subprocess.CalledProcessError as e:
                print(f"❌ Error downloading from {req_file}: {e}")
        else:
            print(f"⚠️ {req_file} not found, skipping...")
    
    # Download Whisper models (optional but recommended)
    print("\n" + "=" * 60)
    print("📥 Downloading Whisper Models (Optional)")
    print("=" * 60)
    print("Models can be downloaded after installation via the UI")
    print("Or pre-download using:")
    print("  python -c \"from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-base')\"")
    
    print("\n" + "=" * 60)
    print("✅ Offline package download complete!")
    print("=" * 60)
    print(f"📁 Packages saved to: {offline_dir}")
    print("\nTo install offline:")
    print(f"  pip install --no-index --find-links={offline_dir} -r live_recorder/requirements_live.txt")
    print(f"  pip install --no-index --find-links={offline_dir} -r requirements.txt")

def main():
    """Main function"""
    offline_dir = create_offline_dir()
    download_dependencies(offline_dir)

if __name__ == "__main__":
    main()
