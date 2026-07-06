import math
import numpy as np
from typing import Optional, Tuple

class OneEuroFilter:
    """Adaptive first-order low-pass filter to smooth coordinates and eliminate high-frequency jitter."""
    
    def __init__(self, min_cutoff: float = 1.0, beta: float = 0.01, d_cutoff: float = 1.0) -> None:
        """Initializes One-Euro filter parameters.
        
        Args:
            min_cutoff: Minimum cutoff frequency (Hz) for lower velocities.
            beta: Speed coefficient. Higher values reduce lag at high speeds.
            d_cutoff: Cutoff frequency (Hz) for the derivative filter.
        """
        self.min_cutoff: float = min_cutoff
        self.beta: float = beta
        self.d_cutoff: float = d_cutoff
        
        self.x_prev: Optional[np.ndarray] = None
        self.dx_prev: Optional[np.ndarray] = None
        self.t_prev: Optional[float] = None

    def _alpha(self, dt: float, cutoff: float) -> float:
        """Computes exponential smoothing factor alpha."""
        tau = 1.0 / (2 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def filter(self, t: float, x: Tuple[float, float]) -> Tuple[float, float]:
        """Applies adaptive filtering to coordinate input (x, y) at timestamp t.
        
        Args:
            t: The current frame timestamp.
            x: A tuple of (x, y) coordinates.
            
        Returns:
            The filtered (x, y) coordinates.
        """
        x_arr = np.array(x, dtype=float)
        
        # Initialize filter state if it is the first sample
        if self.t_prev is None:
            self.x_prev = x_arr
            self.dx_prev = np.zeros_like(x_arr)
            self.t_prev = t
            return float(x_arr[0]), float(x_arr[1])
            
        dt = t - self.t_prev
        if dt <= 0:
            return float(self.x_prev[0]), float(self.x_prev[1])
            
        # 1. Filter derivative to estimate speed
        dx = (x_arr - self.x_prev) / dt
        alpha_d = self._alpha(dt, self.d_cutoff)
        dx_filtered = alpha_d * dx + (1.0 - alpha_d) * self.dx_prev
        
        # 2. Compute adaptive cutoff frequency based on velocity
        speed = np.linalg.norm(dx_filtered)
        cutoff = self.min_cutoff + self.beta * speed
        
        # 3. Filter position using computed cutoff frequency
        alpha = self._alpha(dt, cutoff)
        x_filtered = alpha * x_arr + (1.0 - alpha) * self.x_prev
        
        # 4. Save state
        self.x_prev = x_filtered
        self.dx_prev = dx_filtered
        self.t_prev = t
        
        return float(x_filtered[0]), float(x_filtered[1])
        
    def reset(self) -> None:
        """Resets the filter state history."""
        self.x_prev = None
        self.dx_prev = None
        self.t_prev = None
