"""
Hardware Detection Script for Video Documentation Project
Checks CPU, GPU, and available acceleration options
"""

import platform
import subprocess
import os
import sys

def check_cpu():
    """Check CPU information"""
    processor = platform.processor()
    print(f"Processor: {processor}")
    return "Intel" in processor or "intel" in processor.lower()

def check_ffmpeg_qsv():
    """Check if FFmpeg has Intel Quick Sync Video support"""
    try:
        result = subprocess.run(["ffmpeg", "-decoders"], capture_output=True, text=True)
        return "h264_qsv" in result.stdout
    except FileNotFoundError:
        try:
            import imageio_ffmpeg
            ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
            print(f"ImageIO FFmpeg Path: {ffmpeg_path}")
            result = subprocess.run([ffmpeg_path, "-decoders"], capture_output=True, text=True)
            return "h264_qsv" in result.stdout
        except Exception as e:
            print(f"FFmpeg check error: {e}")
            return False

def check_openvino():
    """Check if OpenVINO is available for Intel GPU inference"""
    try:
        import openvino as ov
        core = ov.Core()
        devices = core.available_devices
        print(f"OpenVINO devices: {devices}")
        
        has_gpu = "GPU" in devices
        has_cpu = "CPU" in devices
        
        if has_gpu:
            print("✅ Intel GPU detected via OpenVINO")
        return has_gpu, has_cpu, devices
    except ImportError:
        print("⚠️  OpenVINO not installed")
        return False, False, []
    except Exception as e:
        print(f"OpenVINO check error: {e}")
        return False, False, []

def check_optimum_intel():
    """Check if Optimum Intel is available for Whisper acceleration"""
    try:
        from optimum.intel import OVModelForSpeechSeq2Seq
        print("✅ Optimum Intel available for Whisper acceleration")
        return True
    except ImportError:
        print("⚠️  Optimum Intel not installed")
        return False
    except Exception as e:
        print(f"Optimum Intel check error: {e}")
        return False

def check_whisper():
    """Check Whisper availability"""
    try:
        from faster_whisper import WhisperModel
        print("✅ Faster-Whisper available")
        return True
    except ImportError:
        print("❌ Faster-Whisper not installed")
        return False

def check_easyocr():
    """Check EasyOCR availability"""
    try:
        import easyocr
        print("✅ EasyOCR available")
        return True
    except ImportError:
        print("❌ EasyOCR not installed")
        return False

def get_recommended_config():
    """Get recommended configuration based on hardware"""
    is_intel = check_cpu()
    has_gpu, has_cpu, devices = check_openvino()
    has_optimum = check_optimum_intel()
    
    config = {
        "whisper_device": "cpu",
        "compute_type": "int8",
        "use_openvino": False
    }
    
    if has_gpu and has_optimum:
        config["whisper_device"] = "gpu"
        config["use_openvino"] = True
        config["compute_type"] = "float16"
    elif has_cpu and has_optimum:
        config["use_openvino"] = True
        config["whisper_device"] = "cpu"
    
    return config

if __name__ == "__main__":
    print("=" * 60)
    print("Video Documentation Project - Hardware Check")
    print("=" * 60)
    print()
    
    print("--- CPU ---")
    is_intel = check_cpu()
    print(f"Is Intel CPU: {is_intel}")
    print()
    
    print("--- FFmpeg (Video Acceleration) ---")
    has_qsv = check_ffmpeg_qsv()
    print(f"Has FFmpeg QSV: {has_qsv}")
    print()
    
    print("--- Intel GPU (AI Acceleration) ---")
    has_gpu, has_cpu, devices = check_openvino()
    print()
    
    print("--- AI Libraries ---")
    has_whisper = check_whisper()
    has_ocr = check_easyocr()
    has_optimum = check_optimum_intel()
    print()
    
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    config = get_recommended_config()
    
    print(f"""
System:
  - Intel CPU: {'✅ Yes' if is_intel else '❌ No'}
  - FFmpeg QSV: {'✅ Available' if has_qsv else '❌ Not available'}
  - OpenVINO GPU: {'✅ Available' if has_gpu else '❌ Not available'}

AI Modules:
  - Whisper: {'✅ Installed' if has_whisper else '❌ Not installed'}
  - EasyOCR: {'✅ Installed' if has_ocr else '❌ Not installed'}
  - Optimum Intel: {'✅ Installed' if has_optimum else '❌ Not installed'}

Recommended Configuration:
  - Whisper Device: {config['whisper_device']}
  - Compute Type: {config['compute_type']}
  - Use OpenVINO: {config['use_openvino']}
""")
    
    if has_gpu:
        print("🚀 Intel GPU acceleration is available!")
        print("   Update settings.json: \"use_openvino\": true")
    elif has_cpu and has_optimum:
        print("⚡ OpenVINO CPU acceleration is available!")
        print("   This is faster than default CPU mode.")
    else:
        print("💻 Running in standard CPU mode.")
        print("   Install OpenVINO for acceleration: pip install openvino optimum[openvino]")
