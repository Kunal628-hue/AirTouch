import logging
from typing import Dict, Any, Callable

logger = logging.getLogger("AirTouchRegistry")

class GestureRegistry:
    def __init__(self):
        # Default gesture maps
        self.gesture_map = {
            "pinch_left_click": "left_click",
            "pinch_right_click": "right_click",
            "open_palm": "toggle_tracking",
            "fist": "drag_mode",
            "thumbs_up": "volume_up",
            "thumbs_down": "volume_down"
        }
        self.current_context = "global"

    def get_action(self, gesture_name: str) -> str:
        """Returns the corresponding system action mapped to the given gesture."""
        return self.gesture_map.get(gesture_name, "none")

    def update_context(self, app_name: str):
        """Swaps gesture maps depending on foreground applications (context awareness)."""
        logger.info(f"Updating active gesture set context to: {app_name}")
        self.current_context = app_name
        if app_name == "PowerPoint" or app_name == "Keynote":
            # Presentation gesture set
            self.gesture_map["swipe_left"] = "next_slide"
            self.gesture_map["swipe_right"] = "previous_slide"
        else:
            # Global fallbacks
            self.gesture_map["swipe_left"] = "switch_desktop_left"
            self.gesture_map["swipe_right"] = "switch_desktop_right"
