"""
Whisper Model Manager
Handles downloading and checking available Whisper models
"""

import os
import json
from pathlib import Path
from huggingface_hub import snapshot_download
from tqdm import tqdm


class WhisperModelManager:
    """Manages Whisper model downloads and availability"""
    
    AVAILABLE_MODELS = {
        "tiny": {"size": "~75 MB", "speed": "⚡⚡⚡⚡⚡", "quality": "⭐⭐"},
        "base": {"size": "~150 MB", "speed": "⚡⚡⚡⚡", "quality": "⭐⭐⭐"},
        "small": {"size": "~500 MB", "speed": "⚡⚡⚡", "quality": "⭐⭐⭐⭐"},
        "medium": {"size": "~1.5 GB", "speed": "⚡⚡", "quality": "⭐⭐⭐⭐⭐"},
        "large-v3": {"size": "~3 GB", "speed": "⚡", "quality": "⭐⭐⭐⭐⭐"}
    }
    
    def __init__(self):
        """Initialize model manager"""
        # Hugging Face cache directory
        self.cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
        
    def get_downloaded_models(self):
        """Get list of already downloaded models"""
        downloaded = []
        
        for model_name in self.AVAILABLE_MODELS.keys():
            if self.is_model_downloaded(model_name):
                downloaded.append(model_name)
        
        return downloaded
    
    def is_model_downloaded(self, model_name):
        """Check if a specific model is downloaded"""
        model_repo = f"Systran/faster-whisper-{model_name}"
        
        # Check if model exists in cache
        if not self.cache_dir.exists():
            return False
        
        # Look for the model in cache
        for folder in self.cache_dir.iterdir():
            if folder.is_dir() and model_repo.replace("/", "--") in folder.name:
                return True
        
        return False
    
    def download_model(self, model_name, progress_callback=None):
        """
        Download a Whisper model with progress tracking
        
        Args:
            model_name: Name of the model (tiny, base, small, medium, large-v3)
            progress_callback: Function to call with progress updates
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            model_repo = f"Systran/faster-whisper-{model_name}"
            
            if progress_callback:
                progress_callback(f"📥 Starting download: {model_name}")
            
            # Download with progress
            snapshot_download(
                repo_id=model_repo,
                local_dir_use_symlinks=False
            )
            
            if progress_callback:
                progress_callback(f"✅ Download complete: {model_name}")
            
            return True
            
        except Exception as e:
            if progress_callback:
                progress_callback(f"❌ Download failed: {str(e)}")
            return False
    
    def get_model_info(self, model_name):
        """Get information about a model"""
        info = self.AVAILABLE_MODELS.get(model_name, {})
        info["downloaded"] = self.is_model_downloaded(model_name)
        info["name"] = model_name
        return info
    
    def get_all_models_info(self):
        """Get information about all models"""
        models_info = []
        for model_name in self.AVAILABLE_MODELS.keys():
            models_info.append(self.get_model_info(model_name))
        return models_info


# Quick test
if __name__ == "__main__":
    manager = WhisperModelManager()
    print("Downloaded models:", manager.get_downloaded_models())
    
    for model in manager.get_all_models_info():
        status = "✅" if model["downloaded"] else "❌"
        print(f"{status} {model['name']}: {model['size']} - Speed: {model['speed']}, Quality: {model['quality']}")
