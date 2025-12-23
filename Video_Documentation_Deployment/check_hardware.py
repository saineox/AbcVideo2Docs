import platform
import subprocess
import os
import sys

def check_cpu():
    processor = platform.processor()
    print(f"Processor: {processor}")
    return "Intel" in processor

def check_ffmpeg_qsv():
    try:
        # Check standard ffmpeg help for qsv
        # Note: imageio-ffmpeg might not include a full ffmpeg build with qsv.
        result = subprocess.run(["ffmpeg", "-decoders"], capture_output=True, text=True)
        return "h264_qsv" in result.stdout
    except FileNotFoundError:
        # Try asking imageio
        try:
            import imageio_ffmpeg
            ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
            print(f"ImageIO FFmpeg Path: {ffmpeg_path}")
            result = subprocess.run([ffmpeg_path, "-decoders"], capture_output=True, text=True)
            return "h264_qsv" in result.stdout
        except Exception as e:
            print(f"Error checking ffmpeg: {e}")
            return False

if __name__ == "__main__":
    is_intel = check_cpu()
    has_qsv = check_ffmpeg_qsv()
    
    print(f"Is Intel CPU: {is_intel}")
    print(f"Has FFmpeg QSV Support: {has_qsv}")
