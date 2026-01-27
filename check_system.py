#!/usr/bin/env python3
"""
Pre-flight System Check for Live Recorder
Verifies all dependencies and system requirements before running the app.
"""

import sys
import subprocess
import platform

def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    print(f"Python Version: {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 11):
        print("  ❌ FAIL: Python 3.11 or higher required")
        return False
    print("  ✅ OK: Python version compatible")
    return True

def check_ffmpeg():
    """Check if FFmpeg is installed"""
    try:
        result = subprocess.run(['ffmpeg', '-version'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            # Extract version
            version_line = result.stdout.split('\n')[0]
            print(f"FFmpeg: {version_line}")
            print("  ✅ OK: FFmpeg available")
            return True
    except FileNotFoundError:
        pass
    except Exception as e:
        pass
    
    print("FFmpeg: Not found")
    print("  ❌ FAIL: FFmpeg required for audio/video recording")
    print("  Download from: https://ffmpeg.org/download.html")
    return False

def check_audio_devices():
    """Check if audio devices are available"""
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        input_devices = [d for d in devices if d['max_input_channels'] > 0]
        print(f"Audio Devices: {len(input_devices)} input device(s) found")
        if input_devices:
            print(f"  Default: {sd.query_devices(kind='input')['name']}")
            print("  ✅ OK: Audio input available")
            return True
        else:
            print("  ⚠️ WARNING: No audio input devices found")
            return True  # Not fatal
    except Exception as e:
        print(f"Audio Devices: Error - {e}")
        print("  ⚠️ WARNING: Could not query audio devices")
        return True  # Not fatal

def check_gpu():
    """Check for GPU availability"""
    print("GPU Acceleration:")
    
    # Check NVIDIA CUDA
    cuda_available = False
    try:
        result = subprocess.run(['nvidia-smi'], capture_output=True, timeout=10)
        cuda_available = result.returncode == 0
    except:
        pass
    
    if cuda_available:
        print("  ✅ NVIDIA CUDA: Available")
    else:
        print("  ℹ️ NVIDIA CUDA: Not detected")
    
    # Check Intel
    intel_available = False
    try:
        result = subprocess.run(
            ['wmic', 'path', 'win32_VideoController', 'get', 'name'],
            capture_output=True, text=True, timeout=10
        )
        if 'Intel' in result.stdout:
            intel_available = True
    except:
        pass
    
    if intel_available:
        print("  ✅ Intel GPU: Detected")
    else:
        print("  ℹ️ Intel GPU: Not detected")
    
    print("  ℹ️ CPU mode will be used if no GPU acceleration")
    return True

def check_dependencies():
    """Check if all required packages are importable"""
    print("\nDependency Check:")
    
    packages = [
        ('streamlit', 'streamlit'),
        ('mss', 'mss'),
        ('sounddevice', 'sounddevice'),
        ('soundfile', 'soundfile'),
        ('cv2', 'opencv-python'),
        ('PIL', 'Pillow'),
        ('imagehash', 'imagehash'),
        ('faster_whisper', 'faster-whisper'),
        ('numpy', 'numpy'),
        ('easyocr', 'easyocr'),
        ('docx', 'python-docx'),
    ]
    
    all_ok = True
    for module_name, package_name in packages:
        try:
            __import__(module_name)
            print(f"  ✅ {package_name}")
        except ImportError as e:
            print(f"  ❌ {package_name}: {e}")
            all_ok = False
    
    return all_ok

def check_whisper_model():
    """Check if Whisper model is downloaded"""
    print("\nWhisper Model Check:")
    try:
        from huggingface_hub import scan_cache_dir
        cache_info = scan_cache_dir()
        
        whisper_models = [r for r in cache_info.repos 
                         if 'whisper' in r.repo_id.lower()]
        
        if whisper_models:
            for model in whisper_models:
                print(f"  ✅ {model.repo_id} ({model.size_on_disk_str})")
            return True
        else:
            print("  ⚠️ No Whisper models cached")
            print("  ℹ️ Model will be downloaded on first use")
            return True
    except Exception as e:
        print(f"  ⚠️ Could not check models: {e}")
        return True

def main():
    print("=" * 60)
    print("Live Recorder - System Check")
    print("=" * 60)
    print(f"Platform: {platform.system()} {platform.release()}")
    print()
    
    checks = [
        ("Python Version", check_python_version),
        ("FFmpeg", check_ffmpeg),
        ("Audio Devices", check_audio_devices),
        ("GPU Acceleration", check_gpu),
        ("Dependencies", check_dependencies),
        ("Whisper Model", check_whisper_model),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"  ❌ Error: {e}")
            results.append((name, False))
        print()
    
    # Summary
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status}: {name}")
    
    print()
    if passed == total:
        print("🎉 All checks passed! You can run the application.")
        print("   Run: run_app.bat")
    else:
        print(f"⚠️ {total - passed} check(s) failed. Please fix the issues above.")
    
    print("=" * 60)
    return 0 if passed == total else 1

if __name__ == "__main__":
    sys.exit(main())
