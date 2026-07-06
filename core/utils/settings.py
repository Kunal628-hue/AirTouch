import json
import os
from typing import Dict, Any

class SettingsManager:
    def __init__(self, file_path: str = "settings.json"):
        self.file_path = file_path
        self.defaults = {
            "sensitivity": 1.0,
            "smoothing_factor": 0.5,
            "low_power_mode": False,
            "dwell_click_enabled": False,
            "dwell_time_threshold": 1.2,  # seconds
            "auto_blur_enabled": True
        }
        self.current_settings = self.defaults.copy()

    def load_settings(self) -> Dict[str, Any]:
        """Loads configuration from a local file, falling back to defaults if not found."""
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r') as f:
                    self.current_settings = json.load(f)
            except Exception:
                self.current_settings = self.defaults.copy()
        return self.current_settings

    def save_settings(self, updates: Dict[str, Any]):
        """Persists settings changes to file."""
        self.current_settings.update(updates)
        try:
            with open(self.file_path, 'w') as f:
                json.dump(self.current_settings, f, indent=4)
        except Exception as e:
            print(f"Error saving settings: {e}")
