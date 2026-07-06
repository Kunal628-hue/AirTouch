from typing import Tuple

class MotionCalibrator:
    def __init__(self):
        # Range of motion bounding box (normalized values between 0.0 and 1.0)
        self.min_x = 0.2
        self.max_x = 0.8
        self.min_y = 0.2
        self.max_y = 0.8
        
        # Output screen size
        self.screen_width = 1920
        self.screen_height = 1080

    def calibrate_bounds(self, samples_x: list, samples_y: list):
        """Fits normalized coordinate bounds dynamically to a user's range of motion."""
        if not samples_x or not samples_y:
            return
        self.min_x = min(samples_x)
        self.max_x = max(samples_x)
        self.min_y = min(samples_y)
        self.max_y = max(samples_y)

    def map_to_screen(self, norm_x: float, norm_y: float) -> Tuple[int, int]:
        """Translates a tracking coordinate into target screen pixel space."""
        # Clamp to bounds
        clamped_x = max(self.min_x, min(norm_x, self.max_x))
        clamped_y = max(self.min_y, min(norm_y, self.max_y))
        
        # Scale to range
        range_x = self.max_x - self.min_x
        range_y = self.max_y - self.min_y
        
        rel_x = (clamped_x - self.min_x) / (range_x if range_x > 0 else 1)
        rel_y = (clamped_y - self.min_y) / (range_y if range_y > 0 else 1)
        
        screen_x = int(rel_x * self.screen_width)
        screen_y = int(rel_y * self.screen_height)
        
        return screen_x, screen_y
