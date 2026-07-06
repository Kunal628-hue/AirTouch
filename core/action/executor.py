import sys
import logging
from typing import Tuple

logger = logging.getLogger("AirTouchExecutor")

class ActionExecutor:
    def __init__(self):
        self.use_fallback = False
        try:
            import pyautogui
            # Disable PyAutoGUI fail-safe for custom virtual desk margins if preferred
            pyautogui.FAILSAFE = False
        except ImportError:
            logger.warning("PyAutoGUI not installed. Running in mock action mode.")
            self.use_fallback = True

    def move_cursor(self, x: int, y: int):
        """Moves cursor to a specific screen coordinate."""
        if self.use_fallback:
            return
        import pyautogui
        pyautogui.moveTo(x, y)

    def click(self, button: str = 'left'):
        """Triggers a mouse click."""
        if self.use_fallback:
            logger.info(f"Mock Click: {button}")
            return
        import pyautogui
        pyautogui.click(button=button)

    def drag_to(self, x: int, y: int):
        """Simulates dragging the cursor from its current position to (x, y)."""
        if self.use_fallback:
            return
        import pyautogui
        pyautogui.dragTo(x, y, button='left')

    def scroll(self, amount: int, direction: str = 'vertical'):
        """Simulates scrolling up, down, or sideways."""
        if self.use_fallback:
            return
        import pyautogui
        # In pyautogui, positive is up, negative is down
        pyautogui.scroll(amount)

    def send_hotkey(self, *keys: str):
        """Simulates a combination of keys (e.g., cmd + tab or alt + tab)."""
        if self.use_fallback:
            logger.info(f"Mock Hotkey: {keys}")
            return
        import pyautogui
        pyautogui.hotkey(*keys)
