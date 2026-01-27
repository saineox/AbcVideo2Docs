#!/usr/bin/env python
"""
Smart GPU Package Installer
Detects available hardware and installs only the necessary packages.
Supports: NVIDIA CUDA, Intel OpenVINO, AMD ROCm
"""

import subprocess
import sys
import os
import platform

def run_command(cmd, capture=True):
    """Run a shell command"""
    try:
        if capture:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
            return result.returncode == 0, result.stdout + result.stderr
        else:
            return subprocess.call(cmd, shell=True) == 0, ""
    except Exception as e:
        return False, str(e)

def detect_nvidia_gpu():
    """Check if NVIDIA GPU is available"""
    success, output = run_command("nvidia-smi")
    if success:
        # Extract GPU name
        for line in output.split('\n'):
            if 'NVIDIA' in line and ('RTX' in line or 'GTX' in line or 'Tesla' in line or 'Quadro' in line):
                return True, line.strip()
        return True, "NVIDIA GPU detected"
    return False, "No NVIDIA GPU"

def detect_intel_gpu():
    """Check if Intel GPU is available"""
    if platform.system() == "Windows":
        success, output = run_command("wmic path win32_VideoController get name")
        if success and 'Intel' in output:
            for line in output.split('\n'):
                if 'Intel' in line:
                    return True, line.strip()
    else:
        success, output = run_command("lspci | grep -i 'VGA.*Intel'")
        if success and output.strip():
            return True, output.strip()
    return False, "No Intel GPU"

def detect_amd_gpu():
    """Check if AMD GPU is available"""
    if platform.system() == "Windows":
        success, output = run_command("wmic path win32_VideoController get name")
        if success and ('AMD' in output or 'Radeon' in output):
            for line in output.split('\n'):
                if 'AMD' in line or 'Radeon' in line:
                    return True, line.strip()
    else:
        success, output = run_command("lspci | grep -i 'VGA.*AMD'")
        if success and output.strip():
            return True, output.strip()
    return False, "No AMD GPU"

def detect_intel_cpu():
    """Check if Intel CPU is available (for OpenVINO acceleration)"""
    if platform.system() == "Windows":
        success, output = run_command("wmic cpu get name")
        if success and 'Intel' in output:
            for line in output.split('\n'):
                if 'Intel' in line:
                    return True, line.strip()
    else:
        success, output = run_command("cat /proc/cpuinfo | grep 'model name' | head -1")
        if success and 'Intel' in output:
            return True, output.strip()
    return False, "No Intel CPU"

def pip_install(package, extra_args=""):
    """Install a package using pip"""
    cmd = f"{sys.executable} -m pip install {package} {extra_args}"
    print(f"  Installing: {package}")
    success, output = run_command(cmd, capture=False)
    return success

def main():
    print("\n" + "="*60)
    print("🔍 Smart GPU Package Installer")
    print("="*60)
    
    # Detect hardware
    print("\n📊 Detecting hardware...")
    
    nvidia_available, nvidia_info = detect_nvidia_gpu()
    intel_gpu_available, intel_gpu_info = detect_intel_gpu()
    amd_available, amd_info = detect_amd_gpu()
    intel_cpu_available, intel_cpu_info = detect_intel_cpu()
    
    print(f"\n  NVIDIA GPU: {'✅ ' + nvidia_info if nvidia_available else '❌ Not detected'}")
    print(f"  Intel GPU:  {'✅ ' + intel_gpu_info if intel_gpu_available else '❌ Not detected'}")
    print(f"  AMD GPU:    {'✅ ' + amd_info if amd_available else '❌ Not detected'}")
    print(f"  Intel CPU:  {'✅ ' + intel_cpu_info if intel_cpu_available else '❌ Not detected'}")
    
    # Install base packages (always needed)
    print("\n📦 Installing base packages...")
    pip_install("faster-whisper>=1.0.0")
    pip_install("ctranslate2>=4.0.0")
    
    # Install GPU-specific packages
    packages_installed = []
    
    if nvidia_available:
        print("\n🟢 Installing NVIDIA CUDA support...")
        # Install PyTorch with CUDA
        success = pip_install("torch", "--index-url https://download.pytorch.org/whl/cu118")
        if success:
            packages_installed.append("NVIDIA CUDA (PyTorch)")
        else:
            print("  ⚠️ CUDA installation failed, will use CPU")
    
    if intel_cpu_available or intel_gpu_available:
        print("\n🔵 Installing Intel OpenVINO support...")
        success = pip_install("openvino>=2023.3.0")
        if success:
            packages_installed.append("Intel OpenVINO")
        
        if intel_gpu_available:
            # Optional: Intel Extension for PyTorch
            print("  Installing Intel GPU extensions...")
            pip_install("intel-extension-for-pytorch", "2>/dev/null || true")
    
    if amd_available and not nvidia_available:
        print("\n🔴 Installing AMD ROCm support...")
        print("  ⚠️ AMD ROCm requires manual installation:")
        print("     pip install torch --index-url https://download.pytorch.org/whl/rocm5.6")
        packages_installed.append("AMD ROCm (manual install required)")
    
    if not nvidia_available and not intel_cpu_available and not intel_gpu_available and not amd_available:
        print("\n⚪ No GPU detected, using CPU-only mode")
        packages_installed.append("CPU (fallback)")
    
    # Summary
    print("\n" + "="*60)
    print("✅ Installation Complete!")
    print("="*60)
    print("\nInstalled acceleration support:")
    for pkg in packages_installed:
        print(f"  • {pkg}")
    
    if not packages_installed:
        print("  • CPU-only (default)")
    
    print("\n💡 Whisper will automatically use the best available acceleration.")
    print("="*60 + "\n")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
