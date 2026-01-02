"""
Interactive settings prompt for runtime configuration.
Allows users to modify translation and speaker diarization settings before processing.
"""

import os
import json
import logging

logger = logging.getLogger("VideoDocs")


class SettingsPrompt:
    """Interactive prompt for runtime settings configuration."""
    
    def __init__(self, settings_path="config/settings.json"):
        self.settings_path = settings_path
        self.settings = self._load_settings()
    
    def _load_settings(self):
        """Load settings from JSON file."""
        try:
            with open(self.settings_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load settings: {e}")
            return {}
    
    def _save_settings(self):
        """Save modified settings back to JSON file."""
        try:
            with open(self.settings_path, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=4)
            return True
        except Exception as e:
            logger.error(f"Failed to save settings: {e}")
            return False
    
    def show_current_settings(self):
        """Display current transcription and speaker settings."""
        print("\n" + "="*60)
        print("CURRENT SETTINGS")
        print("="*60)
        
        # Screenshot Mode
        smart_ss = self.settings.get('smart_screenshots', {})
        ss_enabled = smart_ss.get('enabled', True)
        if ss_enabled:
            method = smart_ss.get('detection_method', 'hybrid')
            sensitivity = smart_ss.get('sensitivity', 0.3)
            print(f"1. Screenshot Mode:      SMART ({method}, sensitivity={sensitivity})")
        else:
            interval = self.settings.get('frame_interval_seconds', 30)
            print(f"1. Screenshot Mode:      FIXED ({interval}s intervals)")
        
        # Transcription
        transcription = self.settings.get('transcription', {})
        
        trans_enabled = transcription.get('enabled', True)
        print(f"\n2. Transcription:        {'ENABLED' if trans_enabled else 'DISABLED'}")
        
        if trans_enabled:
            # Translation mode
            task = transcription.get('task', 'transcribe')
            if task == 'translate':
                print(f"   Translation:          ENABLED (non-English → English)")
            else:
                print(f"   Translation:          DISABLED (keep original language)")
            
            # Speaker diarization
            diarization = transcription.get('speaker_diarization', {})
            diar_enabled = diarization.get('enabled', False)
            print(f"   Speaker Detection:    {'ENABLED' if diar_enabled else 'DISABLED'}")
            
            # Whisper model
            model = transcription.get('whisper_model', 'base')
            print(f"   Whisper Model:        {model}")
        
        # OCR settings
        ocr_enabled = self.settings.get('ocr_enabled', True)
        ocr_langs = self.settings.get('ocr_languages', ['en'])
        print(f"\n3. OCR Text Extraction: {'ENABLED' if ocr_enabled else 'DISABLED'}")
        if ocr_enabled:
            print(f"   Languages:            {', '.join(ocr_langs)}")
        
        print("="*60 + "\n")
    
    def prompt_for_changes(self):
        """Ask user if they want to modify settings."""
        response = input("Do you want to modify these settings? (y/N): ").strip().lower()
        return response in ['y', 'yes']
    
    def interactive_configure(self):
        """Interactive configuration of key settings."""
        print("\n" + "="*60)
        print("INTERACTIVE CONFIGURATION")
        print("="*60)
        
        modified = False
        
        # 1. Screenshot Mode
        smart_ss = self.settings.get('smart_screenshots', {})
        current_smart = smart_ss.get('enabled', True)
        
        print("\n📸 Smart Screenshot Detection")
        print("   • SMART: Captures only when content changes (adaptive)")
        print("   • FIXED: Captures every X seconds (traditional)")
        
        if self._ask_yes_no("Use smart screenshot detection?", current_smart):
            smart_ss['enabled'] = True
            
            # Ask about sensitivity
            print("\n   Sensitivity: How much change triggers a screenshot?")
            print("   • High (0.2): Capture most changes, more screenshots")
            print("   • Medium (0.3): Balanced (recommended)")
            print("   • Low (0.5): Only major changes, fewer screenshots")
            
            sens_input = input("   Choose sensitivity (H/M/L) or press Enter for Medium: ").strip().upper()
            if sens_input == 'H':
                smart_ss['sensitivity'] = 0.2
                print("   ✓ High sensitivity selected")
            elif sens_input == 'L':
                smart_ss['sensitivity'] = 0.5
                print("   ✓ Low sensitivity selected")
            else:
                smart_ss['sensitivity'] = 0.3
                print("   ✓ Medium sensitivity selected")
            
            print("   ✓ Smart screenshots ENABLED")
        else:
            smart_ss['enabled'] = False
            interval = self.settings.get('frame_interval_seconds', 30)
            print(f"   ✓ Fixed interval ({interval}s) mode ENABLED")
        
        self.settings['smart_screenshots'] = smart_ss
        modified = True
        
        # 2. Transcription
        transcription = self.settings.get('transcription', {})
        
        if self._ask_yes_no("\nEnable audio transcription?", transcription.get('enabled', True)):

            transcription['enabled'] = True
            
            # 2. Translation mode
            current_task = transcription.get('task', 'transcribe')
            translate_enabled = current_task == 'translate'
            
            print("\n📢 Translation mode converts non-English audio to English text.")
            print("   • ENABLED:  Hindi/Marathi/etc → English translation")
            print("   • DISABLED: Keep original language (Hindi → Hindi text)")
            
            if self._ask_yes_no("Enable translation (non-English → English)?", translate_enabled):
                transcription['task'] = 'translate'
                print("   ✓ Translation ENABLED")
            else:
                transcription['task'] = 'transcribe'
                print("   ✓ Translation DISABLED (original language preserved)")
            
            # 3. Speaker diarization
            diarization = transcription.get('speaker_diarization', {})
            current_diar = diarization.get('enabled', False)
            
            print("\n🎤 Speaker diarization identifies different speakers in the audio.")
            print("   Output: [Speaker 1]: \"text\" | [Speaker 2]: \"text\"")
            
            if self._ask_yes_no("Enable speaker identification?", current_diar):
                diarization['enabled'] = True
                print("   ✓ Speaker diarization ENABLED")
            else:
                diarization['enabled'] = False
                print("   ✓ Speaker diarization DISABLED")
            
            transcription['speaker_diarization'] = diarization
            modified = True
        else:
            transcription['enabled'] = False
            print("   ✓ Transcription DISABLED")
            modified = True
        
        self.settings['transcription'] = transcription
        
        # 4. OCR settings
        current_ocr = self.settings.get('ocr_enabled', True)
        if self._ask_yes_no("\nEnable OCR text extraction from screenshots?", current_ocr):
            self.settings['ocr_enabled'] = True
            print("   ✓ OCR ENABLED")
        else:
            self.settings['ocr_enabled'] = False
            print("   ✓ OCR DISABLED")
            modified = True
        
        print("\n" + "="*60)
        
        return modified
    
    def _ask_yes_no(self, question, default=True):
        """
        Ask a yes/no question with a default value.
        Pressing Enter uses the default.
        """
        default_str = "Y/n" if default else "y/N"
        prompt = f"{question} ({default_str}): "
        
        response = input(prompt).strip().lower()
        
        if response == '':
            return default
        return response in ['y', 'yes']
    
    def run(self):
        """
        Main flow: Show settings, ask for changes, apply if needed.
        Returns: True if settings were modified, False otherwise
        """
        self.show_current_settings()
        
        if self.prompt_for_changes():
            modified = self.interactive_configure()
            
            if modified:
                print("\n💾 Saving updated settings...")
                if self._save_settings():
                    print("✅ Settings saved to config/settings.json")
                    return True
                else:
                    print("❌ Failed to save settings")
                    return False
        else:
            print("✓ Using default settings from config/settings.json\n")
            return False


def prompt_settings():
    """
    Convenience function to run interactive settings prompt.
    Returns: True if settings were modified
    """
    try:
        prompt = SettingsPrompt()
        return prompt.run()
    except KeyboardInterrupt:
        print("\n\n⚠️  Configuration cancelled by user.")
        return False
    except Exception as e:
        logger.error(f"Settings prompt failed: {e}")
        print(f"\n❌ Error during configuration: {e}")
        print("Using default settings from config file.\n")
        return False


if __name__ == "__main__":
    # Test the prompt
    prompt_settings()
