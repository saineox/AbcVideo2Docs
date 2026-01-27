# GPU Detection and Auto-Configuration for Whisper
# Supports: NVIDIA CUDA, Intel OpenVINO, AMD ROCm, CPU

import os
import logging

logger = logging.getLogger(__name__)

def detect_gpu_backend():
    """
    Detect the best available GPU/acceleration backend for Whisper.
    Returns: tuple (device, compute_type, backend_name)
    
    Priority:
    1. NVIDIA CUDA (fastest for RTX/GTX GPUs)
    2. Intel OpenVINO (good for Intel CPUs and Intel GPUs)
    3. AMD ROCm (for AMD GPUs)
    4. CPU (fallback)
    """
    
    # Try NVIDIA CUDA first
    try:
        import torch
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            logger.info(f"✅ NVIDIA CUDA detected: {gpu_name}")
            return "cuda", "float16", f"NVIDIA CUDA ({gpu_name})"
    except ImportError:
        pass
    except Exception as e:
        logger.debug(f"CUDA check failed: {e}")
    
    # Try Intel OpenVINO
    try:
        import openvino
        logger.info("✅ Intel OpenVINO detected")
        # Check for Intel GPU
        try:
            from openvino.runtime import Core
            core = Core()
            devices = core.available_devices
            if "GPU" in devices:
                logger.info("✅ Intel GPU available via OpenVINO")
                return "auto", "int8", "Intel OpenVINO (GPU)"
            else:
                logger.info("✅ Intel OpenVINO (CPU acceleration)")
                return "auto", "int8", "Intel OpenVINO (CPU)"
        except:
            return "auto", "int8", "Intel OpenVINO"
    except ImportError:
        pass
    except Exception as e:
        logger.debug(f"OpenVINO check failed: {e}")
    
    # Try AMD ROCm
    try:
        import torch
        if torch.cuda.is_available() and "AMD" in torch.cuda.get_device_name(0):
            gpu_name = torch.cuda.get_device_name(0)
            logger.info(f"✅ AMD ROCm detected: {gpu_name}")
            return "cuda", "float16", f"AMD ROCm ({gpu_name})"
    except:
        pass
    
    # Fallback to CPU
    logger.info("ℹ️ Using CPU (no GPU acceleration detected)")
    return "cpu", "int8", "CPU"


def get_whisper_config(user_preference="auto"):
    """
    Get Whisper configuration based on user preference and available hardware.
    
    Args:
        user_preference: "auto", "cuda", "openvino", "cpu"
    
    Returns:
        dict with device, compute_type, backend_name
    """
    
    if user_preference == "auto":
        device, compute_type, backend = detect_gpu_backend()
    elif user_preference == "cuda":
        try:
            import torch
            if torch.cuda.is_available():
                gpu_name = torch.cuda.get_device_name(0)
                device, compute_type, backend = "cuda", "float16", f"NVIDIA CUDA ({gpu_name})"
            else:
                logger.warning("⚠️ CUDA requested but not available, falling back to CPU")
                device, compute_type, backend = "cpu", "int8", "CPU (CUDA unavailable)"
        except:
            logger.warning("⚠️ CUDA requested but PyTorch not installed with CUDA")
            device, compute_type, backend = "cpu", "int8", "CPU (CUDA unavailable)"
    elif user_preference == "openvino" or user_preference == "qsv":
        try:
            import openvino
            device, compute_type, backend = "auto", "int8", "Intel OpenVINO"
        except:
            logger.warning("⚠️ OpenVINO requested but not installed")
            device, compute_type, backend = "cpu", "int8", "CPU (OpenVINO unavailable)"
    else:
        device, compute_type, backend = "cpu", "int8", "CPU"
    
    return {
        "device": device,
        "compute_type": compute_type,
        "backend_name": backend
    }


def print_gpu_info():
    """Print detailed GPU information for debugging"""
    print("\n" + "="*50)
    print("GPU/Acceleration Detection Report")
    print("="*50)
    
    # Check NVIDIA
    print("\n🟢 NVIDIA CUDA:")
    try:
        import torch
        if torch.cuda.is_available():
            print(f"   ✅ Available: {torch.cuda.get_device_name(0)}")
            print(f"   Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
        else:
            print("   ❌ Not available")
    except ImportError:
        print("   ❌ PyTorch not installed with CUDA")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Check Intel OpenVINO
    print("\n🔵 Intel OpenVINO:")
    try:
        import openvino
        print(f"   ✅ Available: v{openvino.__version__}")
        try:
            from openvino.runtime import Core
            core = Core()
            print(f"   Devices: {', '.join(core.available_devices)}")
        except:
            pass
    except ImportError:
        print("   ❌ Not installed")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    
    # Best option
    device, compute_type, backend = detect_gpu_backend()
    print(f"\n✨ Best Available: {backend}")
    print(f"   Device: {device}, Compute Type: {compute_type}")
    print("="*50 + "\n")


if __name__ == "__main__":
    print_gpu_info()
