import time
from typing import Dict, Any

from airtouch.gestures.recognizer import GestureType, GestureEvent

class GestureStateMachine:
    """Manages gesture state transitions, enforces stability frames, and debounces action triggers."""
    
    def __init__(self, stability_frames: int = 4, click_debounce_ms: int = 300) -> None:
        """Initializes the gesture state machine.
        
        Args:
            stability_frames: Number of consecutive matching frames needed to update the stable gesture.
            click_debounce_ms: Cooldown window (ms) to prevent double click triggers.
        """
        self.stability_frames: int = stability_frames
        self.click_debounce_sec: float = click_debounce_ms / 1000.0
        
        self.current_state: GestureType = GestureType.NONE
        self.candidate_state: GestureType = GestureType.NONE
        self.consecutive_frames: int = 0
        
        # Action cooldown timestamps
        self.last_left_click_time: float = 0.0
        self.last_right_click_time: float = 0.0

    def update(self, event: GestureEvent) -> GestureType:
        """Updates the state machine with a new candidate frame event.
        
        Args:
            event: The newly classified raw GestureEvent candidate.
            
        Returns:
            The current stable GestureType after applying stability checks.
        """
        candidate = event.gesture_type
        
        if candidate == GestureType.NONE:
            self.current_state = GestureType.NONE
            self.candidate_state = GestureType.NONE
            self.consecutive_frames = 0
            return self.current_state
            
        if candidate == self.candidate_state:
            self.consecutive_frames += 1
        else:
            self.candidate_state = candidate
            self.consecutive_frames = 1
            
        if self.consecutive_frames >= self.stability_frames:
            self.current_state = self.candidate_state
            
        return self.current_state

    def should_trigger_click(self, click_type: str = "left") -> bool:
        """Checks if a click event is permitted to fire based on debouncing cooldowns.
        
        Args:
            click_type: "left" or "right" mouse click.
            
        Returns:
            True if click should trigger, False if within cooldown.
        """
        now = time.time()
        
        if click_type == "left":
            if now - self.last_left_click_time >= self.click_debounce_sec:
                self.last_left_click_time = now
                return True
        elif click_type == "right":
            if now - self.last_right_click_time >= self.click_debounce_sec:
                self.last_right_click_time = now
                return True
                
        return False
