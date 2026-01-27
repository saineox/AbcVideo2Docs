"""
Offline Dependency Downloader for Live Meeting Recorder
Downloads all required packages for offline installation
Includes optional GPU acceleration packages based on target hardware
"""

import os
import subprocess
import sys
import platform

def create_offline_dir():
    """Create offline packages directory"""
    offline_dir = "offline_packages"
    os.makedirs(offline_dir, exist_ok=True)
    return offline_dir

def detect_nvidia_gpu():
    """Check if NVIDIA GPU is available"""
    try:
        result = subprocess.run("nvidia-smi", shell=True, capture_output=True, timeout=10)
        return result.returncode == 0
    except:
        return False

def detect_intel_cpu():
    """Check if Intel CPU is available"""
    if platform.system() == "Windows":
        try:
            result = subprocess.run("wmic cpu get name", shell=True, capture_output=True, text=True, timeout=10)
            return "Intel" in result.stdout
        except:
            return False
    return False

def detect_amd_gpu():
    """Check if AMD GPU is available"""
    if platform.system() == "Windows":
        try:
            result = subprocess.run("wmic path win32_VideoController get name", shell=True, capture_output=True, text=True, timeout=10)
            return "AMD" in result.stdout or "Radeon" in result.stdout
        except:
            return False
    return False

def download_base_dependencies(offline_dir):
    """Download base dependencies (always needed)"""
    print("\n📥 Downloading base dependencies...")
    
    requirements = [
        "requirements.txt"
    ]
    
    for req_file in requirements:
        if os.path.exists(req_file):
            print(f"\n  📦 Processing {req_file}...")
            cmd = [
                sys.executable, "-m", "pip", "download",
                "-r", req_file,
                "-d", offline_dir
            ]
            try:
                subprocess.run(cmd, check=True)
                print(f"  ✅ Downloaded from {req_file}")
            except subprocess.CalledProcessError as e:
                print(f"  ❌ Error downloading from {req_file}: {e}")
        else:
            print(f"  ⚠️ {req_file} not found, skipping...")

def download_gpu_packages(offline_dir, gpu_type):
    """Download GPU-specific packages"""
    
    if gpu_type == "nvidia":
        print("\n🟢 Downloading NVIDIA CUDA packages...")
        packages = [
            "torch", "torchvision", "torchaudio"
        ]
        index_url = "https://download.pytorch.org/whl/cu118"
        
        for pkg in packages:
            cmd = [
                sys.executable, "-m", "pip", "download",
                pkg,
                "-d", offline_dir,
                "--index-url", index_url
            ]
            try:
                subprocess.run(cmd, check=True)
                print(f"  ✅ Downloaded {pkg}")
            except:
                print(f"  ⚠️ Could not download {pkg}")
    
    elif gpu_type == "intel":
        print("\n🔵 Downloading Intel OpenVINO packages...")
        packages = ["openvino"]
        
        for pkg in packages:
            cmd = [
                sys.executable, "-m", "pip", "download",
                pkg,
                "-d", offline_dir
            ]
            try:
                subprocess.run(cmd, check=True)
                print(f"  ✅ Downloaded {pkg}")
            except:
                print(f"  ⚠️ Could not download {pkg}")
    
    elif gpu_type == "amd":
        print("\n🔴 AMD ROCm packages...")
        print("  ⚠️ AMD ROCm requires manual download from:")
        print("     https://download.pytorch.org/whl/rocm5.6")
        print("  Download torch, torchvision, torchaudio for your platform")

def download_dependencies(offline_dir):
    """Download all dependencies"""
    print("=" * 60)
    print("Live Meeting Recorder - Offline Dependency Downloader")
    print("=" * 60)
    
    # Detect hardware
    print("\n📊 Detecting hardware...")
    nvidia = detect_nvidia_gpu()
    intel = detect_intel_cpu()
    amd = detect_amd_gpu()
    
    print(f"  NVIDIA GPU: {'✅ Detected' if nvidia else '❌ Not found'}")
    print(f"  Intel CPU:  {'✅ Detected' if intel else '❌ Not found'}")
    print(f"  AMD GPU:    {'✅ Detected' if amd else '❌ Not found'}")
    
    # Download base packages
    download_base_dependencies(offline_dir)
    
    # Download GPU packages based on detected hardware
    print("\n" + "=" * 60)
    print("🚀 GPU Acceleration Packages")
    print("=" * 60)
    
    if nvidia:
        download_gpu_packages(offline_dir, "nvidia")
    
    if intel:
        download_gpu_packages(offline_dir, "intel")
    
    if amd:
        download_gpu_packages(offline_dir, "amd")
    
    if not nvidia and not intel and not amd:
        print("  ℹ️ No GPU detected - CPU packages only")
        print("  💡 To download GPU packages for another machine, use:")
        print("     --nvidia  : Download NVIDIA CUDA packages")
        print("     --intel   : Download Intel OpenVINO packages")
        print("     --amd     : Download AMD ROCm instructions")
        print("     --all     : Download all GPU packages")
    
    # Whisper models info
    print("\n" + "=" * 60)
    print("📥 Whisper Models (Optional)")
    print("=" * 60)
    print("Models can be downloaded after installation via the UI")
    print("Or pre-download using:")
    # print('  python -c "from huggingface_hub import snapshot_download; snapshot_download(\'Systran/faster-whisper-base\')"')
    
    try:
        print("  Downloading 'base' model to local 'models' folder...")
        from huggingface_hub import snapshot_download
        from pathlib import Path
        
        # Define local models directory
        project_root = Path(__file__).parent.parent
        models_dir = project_root / "models"
        models_dir.mkdir(exist_ok=True)
        
        # Download
        snapshot_download(
            repo_id="Systran/faster-whisper-base",
            local_dir=str(models_dir / "base"),
            local_dir_use_symlinks=False
        )
        print("  ✅ Model 'base' downloaded successfully!")
    except ImportError:
        print("  ⚠️ huggingface_hub not installed. Cannot download model.")
        print("  Run this script again after installing dependencies.")
    except Exception as e:
        print(f"  ❌ Error downloading model: {e}")
    
    # Summary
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
    
    # Check command line arguments for forced GPU downloads
    args = sys.argv[1:]
    
    if "--nvidia" in args or "--all" in args:
        download_base_dependencies(offline_dir)
        download_gpu_packages(offline_dir, "nvidia")
    elif "--intel" in args or "--all" in args:
        download_base_dependencies(offline_dir)
        download_gpu_packages(offline_dir, "intel")
    elif "--amd" in args or "--all" in args:
        download_base_dependencies(offline_dir)
        download_gpu_packages(offline_dir, "amd")
    else:
        download_dependencies(offline_dir)

if __name__ == "__main__":
    main()

