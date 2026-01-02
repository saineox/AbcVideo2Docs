import json
import os
import sys
from src.utils import setup_logging
from src.documenter import VideoDocumenter

def load_config(config_path="config/settings.json"):
    if not os.path.exists(config_path):
        print(f"Config not found at {config_path}, utilizing defaults")
        return {}
    with open(config_path, "r") as f:
        return json.load(f)

def create_folder_shortcuts(input_dir, output_dir, logger):
    """
    Create Windows shortcuts (.lnk) between input and output folders.
    - Creates 'Open Outputs ➜' shortcut in input folder
    - Creates 'Open Inputs ➜' shortcut in output folder
    """
    try:
        import subprocess
        
        # Ensure directories exist
        os.makedirs(input_dir, exist_ok=True)
        os.makedirs(output_dir, exist_ok=True)
        
        # Get absolute paths
        input_abs = os.path.abspath(input_dir)
        output_abs = os.path.abspath(output_dir)
        
        # Create shortcut in inputs folder pointing to outputs
        output_shortcut = os.path.join(input_abs, "📂 Open Outputs.lnk")
        if not os.path.exists(output_shortcut):
            _create_shortcut(output_abs, output_shortcut, "Open output folder with processed documents")
            logger.info(f"Created shortcut: {output_shortcut}")
        
        # Create shortcut in outputs folder pointing to inputs
        input_shortcut = os.path.join(output_abs, "📂 Open Inputs.lnk")
        if not os.path.exists(input_shortcut):
            _create_shortcut(input_abs, input_shortcut, "Open input folder with source videos")
            logger.info(f"Created shortcut: {input_shortcut}")
            
        return True
    except Exception as e:
        logger.warning(f"Could not create folder shortcuts: {e}")
        return False

def _create_shortcut(target_path, shortcut_path, description=""):
    """Create a Windows shortcut (.lnk) file using PowerShell."""
    # PowerShell script to create shortcut
    ps_script = f'''
$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("{shortcut_path}")
$Shortcut.TargetPath = "{target_path}"
$Shortcut.Description = "{description}"
$Shortcut.Save()
'''
    
    import subprocess
    result = subprocess.run(
        ["powershell", "-Command", ps_script],
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        raise Exception(f"PowerShell error: {result.stderr}")

def main():
    # Load settings
    config = load_config()
    
    # Setup Logging
    log_file = config.get("log_file", "logs/app.log")
    logger = setup_logging(log_file)
    
    logger.info("Application Started")
    
    # Interactive settings prompt
    print("\n🎬 Video Documentation Project")
    print("="*60)
    
    try:
        from src.settings_prompt import prompt_settings
        settings_modified = prompt_settings()
        if settings_modified:
            # Reload configuration after changes
            config = load_config()
            logger.info("Configuration reloaded after user modifications.")
    except KeyboardInterrupt:
        print("\n\n⚠️  Program cancelled by user.")
        return
    except Exception as e:
        logger.warning(f"Settings prompt failed: {e}. Using default settings.")
    
    logger.info(f"Loaded configuration: {config}")

    # Create folder shortcuts if enabled
    if config.get("create_folder_shortcuts", True):
        input_dir = config.get("input_directory", "inputs")
        output_dir = config.get("output_directory", "outputs")
        create_folder_shortcuts(input_dir, output_dir, logger)

    # Initialize Documenter
    try:
        app = VideoDocumenter(config)
        app.run()
    except Exception as e:
        logger.critical(f"Application crashed: {e}")
        import traceback
        logger.critical(traceback.format_exc())

if __name__ == "__main__":
    main()
