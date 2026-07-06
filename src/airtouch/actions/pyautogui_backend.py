import logging
import pyautogui
from airtouch.actions.backend import ActionBackend

logger = logging.getLogger("AirTouchPyAutoGUIBackend")

class PyAutoGUIBackend(ActionBackend):
    """Concrete implementation of ActionBackend using PyAutoGUI."""
    
    def __init__(self) -> None:
        # Disable fail-safe to prevent termination when cursor hits corners (common during calibration/gestures)
        pyautogui.FAILSAFE = False
        # Set short pause to minimize overhead lag
        pyautogui.PAUSE = 0.005

    def move_cursor(self, x: int, y: int) -> None:
        """Moves cursor to screen coordinate (x, y) immediately."""
        try:
            pyautogui.moveTo(x, y)
        except Exception as e:
            logger.error(f"Failed to move cursor: {e}")

    def click(self, button: str = "left") -> None:
        """Clicks specified mouse button."""
        try:
            pyautogui.click(button=button)
        except Exception as e:
            logger.error(f"Failed to click {button}: {e}")

    def drag_start(self, x: int, y: int) -> None:
        """Triggers mouse left-click button down at coordinate (x, y)."""
        try:
            pyautogui.mouseDown(x, y, button="left")
        except Exception as e:
            logger.error(f"Failed to start drag: {e}")

    def drag_end(self) -> None:
        """Releases mouse left-click button."""
        try:
            pyautogui.mouseUp(button="left")
        except Exception as e:
            logger.error(f"Failed to end drag: {e}")

    def scroll(self, dy: int) -> None:
        """Scrolls vertically. In PyAutoGUI, positive is up, negative is down."""
        try:
            pyautogui.scroll(dy)
        except Exception as e:
            logger.error(f"Failed to scroll: {e}")

    def press_key(self, key: str) -> None:
        """Simulates a key press (e.g. 'left', 'right', 'space')."""
        try:
            pyautogui.press(key)
        except Exception as e:
            logger.error(f"Failed to press key {key}: {e}")

    def execute_command(self, cmd: str) -> None:
        """Executes a system shell command asynchronously."""
        try:
            import subprocess
            subprocess.Popen(cmd, shell=True)
        except Exception as e:
            logger.error(f"Failed to execute command '{cmd}': {e}")
