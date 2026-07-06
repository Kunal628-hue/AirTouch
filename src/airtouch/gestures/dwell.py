import time
import math
from typing import Optional, Tuple

class DwellTracker:
    """Tracks cursor coordinates to trigger click events when held in a small region."""
    
    def __init__(self, dwell_time_ms: float = 800.0, radius_px: float = 15.0) -> None:
        self.dwell_time_ms = float(dwell_time_ms)
        self.radius_px = float(radius_px)
        self.enabled = True
        
        # State tracking
        self.dwell_start_time: Optional[float] = None
        self.dwell_base_pos: Optional[Tuple[int, int]] = None
        self.clicked_this_dwell = False

    def update(self, x: int, y: int) -> bool:
        """Updates tracker with current cursor pixel coordinate.
        
        Returns:
            True if a dwell click should be dispatched, False otherwise.
        """
        if not self.enabled:
            return False
            
        now = time.time()
        
        if self.dwell_start_time is None or self.dwell_base_pos is None:
            self.dwell_start_time = now
            self.dwell_base_pos = (x, y)
            self.clicked_this_dwell = False
            return False
            
        # Calculate Euclidean distance from base coordinate
        bx, by = self.dwell_base_pos
        dist = math.sqrt((x - bx) ** 2 + (y - by) ** 2)
        
        if dist <= self.radius_px:
            elapsed = now - self.dwell_start_time
            if elapsed >= (self.dwell_time_ms / 1000.0):
                if not self.clicked_this_dwell:
                    self.clicked_this_dwell = True
                    return True
        else:
            # Re-anchor base coordinate when moving out of bounds
            self.dwell_start_time = now
            self.dwell_base_pos = (x, y)
            self.clicked_this_dwell = False
            
        return False

    def reset(self) -> None:
        """Resets the active dwell tracker timers."""
        self.dwell_start_time = None
        self.dwell_base_pos = None
        self.clicked_this_dwell = False
