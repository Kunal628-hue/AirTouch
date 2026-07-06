import time
import logging
from typing import Tuple, Optional, Any

from airtouch.actions.backend import ActionBackend
from airtouch.gestures.recognizer import GestureType, GestureEvent

logger = logging.getLogger("AirTouchActionController")

class ActionController:
    """Orchestrates gesture-to-OS action mappings, maintaining drag states and scroll deltas."""
    
    DEFAULT_BINDINGS = {
        GestureType.POINT: "move_cursor",
        GestureType.PINCH: "click",
        GestureType.RIGHT_CLICK: "right_click",
        GestureType.FIST: "drag",
        GestureType.PINCH_HOLD: "drag",
        GestureType.TWO_FINGER_SCROLL: "scroll",
        GestureType.SWIPE_LEFT: "log:swipe_left",
        GestureType.SWIPE_RIGHT: "open_item",
        GestureType.QUIT: "quit_app"
    }

    def __init__(self, backend: ActionBackend) -> None:
        """Initializes ActionController with the selected backend.
        
        Args:
            backend: An instance of ActionBackend.
        """
        self.backend: ActionBackend = backend
        self.is_dragging: bool = False
        
        # Load default bindings initially
        self.bindings = self.DEFAULT_BINDINGS.copy()
        
        # State tracking for relative motion (e.g. scroll)
        self.prev_scroll_y: Optional[float] = None
        self.prev_gesture: GestureType = GestureType.NONE
        
        # Timing trackers to prevent action spam
        self.last_click_time: float = 0.0
        self.last_point_pos: Optional[Tuple[int, int]] = None

    def update_bindings(self, raw_bindings: dict) -> None:
        """Updates active profile bindings.
        
        Args:
            raw_bindings: Dict mapping gesture name strings to action strings.
        """
        new_bindings = self.DEFAULT_BINDINGS.copy()
        for k, v in raw_bindings.items():
            try:
                # Convert string key (e.g., 'POINT') to GestureType enum
                new_bindings[GestureType[k]] = v
            except KeyError:
                logger.warning(f"Invalid gesture name in profile config: {k}")
        self.bindings = new_bindings
        logger.info(f"ActionController bindings updated: {self.bindings}")

    def handle_gesture(
        self, 
        gesture_type: GestureType, 
        screen_pos: Optional[Tuple[int, int]], 
        raw_y: Optional[float] = None,
        scroll_speed_scale: float = 3.0
    ) -> None:
        """Translates a stable GestureType and coordinate into concrete OS actions.
        
        Args:
            gesture_type: The stabilized GestureType from the state machine.
            screen_pos: Optional screen coordinate tuple (x, y) in pixels.
            raw_y: Optional raw normalized y-coordinate for scroll velocity calculation.
            scroll_speed_scale: Scaling factor for vertical scrolling speed.
        """
        now = time.time()
        action = self.bindings.get(gesture_type, "none")
        
        # 1. Manage Drag Transitions
        # If we are dragging but the active action is no longer drag, release the drag.
        if self.is_dragging and action != "drag":
            logger.info("Ending mouse drag operation.")
            self.backend.drag_end()
            self.is_dragging = False
 
        # 2. Reset scroll history if we transition out of scroll action
        if action != "scroll":
            self.prev_scroll_y = None
 
        # 3. Action Dispatch Matrix
        if action == "move_cursor" and screen_pos is not None:
            self.last_point_pos = screen_pos
            self.backend.move_cursor(screen_pos[0], screen_pos[1])
            
        elif action == "click":
            # Single Left Click: fire on enter transition
            if self.prev_gesture != gesture_type and (now - self.last_click_time > 0.3):
                logger.info("Executing Left Click.")
                self.backend.click("left")
                self.last_click_time = now
                
        elif action == "right_click":
            # Single Right Click: fire on enter transition
            if self.prev_gesture != gesture_type and (now - self.last_click_time > 0.3):
                logger.info("Executing Right Click.")
                self.backend.click("right")
                self.last_click_time = now
                
        elif action == "drag" and screen_pos is not None:
            # Drag Mode
            if not self.is_dragging:
                # Use last pointing position to anchor drag start exactly on target
                drag_pos = self.last_point_pos or screen_pos
                logger.info(f"Starting mouse drag at position {drag_pos}")
                self.backend.drag_start(drag_pos[0], drag_pos[1])
                self.is_dragging = True
            else:
                self.backend.move_cursor(screen_pos[0], screen_pos[1])
                
        elif action == "scroll" and raw_y is not None:
            # Vertical Scrolling
            if self.prev_scroll_y is not None:
                dy = raw_y - self.prev_scroll_y
                # Scale dy to pixel scroll units
                # Ignore sudden jumps (which happen during hand-shape transition)
                if abs(dy) < 0.04:
                    scroll_units = int(-dy * 300 * scroll_speed_scale)
                    if scroll_units != 0:
                        self.backend.scroll(scroll_units)
            self.prev_scroll_y = raw_y
            
        elif action == "quit_app":
            # Quit active foreground application (Command+Q on macOS, Alt+F4 on Windows)
            if self.prev_gesture != gesture_type:
                logger.info("Executing Quit Active App action.")
                import sys
                import pyautogui
                try:
                    if sys.platform == "darwin":
                        pyautogui.hotkey("command", "q")
                    else:
                        pyautogui.hotkey("alt", "f4")
                except Exception as e:
                    logger.error(f"Failed to quit active app: {e}")
                    
        elif action == "open_item":
            # Open selected file/folder (Command+O on macOS, Enter on Windows)
            if self.prev_gesture != gesture_type:
                logger.info("Executing Open Item action.")
                import sys
                import pyautogui
                try:
                    if sys.platform == "darwin":
                        pyautogui.hotkey("command", "o")
                    else:
                        pyautogui.press("enter")
                except Exception as e:
                    logger.error(f"Failed to open item: {e}")
                    
        elif action.startswith("key:"):
            # Trigger custom keyboard hotkey simulation
            if self.prev_gesture != gesture_type:
                key = action.split(":", 1)[1]
                logger.info(f"Simulating keyboard key press: {key}")
                self.backend.press_key(key)
                
        elif action.startswith("cmd:"):
            # Execute background system shell command
            if self.prev_gesture != gesture_type:
                cmd = action.split(":", 1)[1]
                logger.info(f"Executing system shell command: {cmd}")
                self.backend.execute_command(cmd)
                
        elif action.startswith("log:"):
            # Log action message
            if self.prev_gesture != gesture_type:
                logger.info(f"Action Logged: {action}")
            
        self.prev_gesture = gesture_type
