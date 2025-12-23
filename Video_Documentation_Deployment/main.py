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

def main():
    # Load settings
    config = load_config()
    
    # Setup Logging
    log_file = config.get("log_file", "logs/app.log")
    logger = setup_logging(log_file)
    
    logger.info("Application Started")
    logger.info(f"Loaded configuration: {config}")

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
