import collections
import math
import logging
from typing import Optional, List, Tuple

logger = logging.getLogger("AirTouchFatigueTracker")

class FatigueTracker:
    """Monitors raw coordinate variance to auto-adapt filtering and gesture parameters."""
    
    def __init__(
        self, 
        window_size: int = 100, 
        baseline_size: int = 150, 
        threshold_ratio: float = 1.5
    ) -> None:
        self.window_size = window_size
        self.baseline_size = baseline_size
        self.threshold_ratio = threshold_ratio
        self.enabled = False
        
        # History buffers
        self.history: collections.deque = collections.deque(maxlen=window_size)
        self.baseline_variances: List[float] = []
        self.baseline_variance: Optional[float] = None

    def _calculate_variance(self) -> float:
        """Computes current variance across historical coordinates."""
        if len(self.history) < 2:
            return 0.0
            
        n = len(self.history)
        mean_x = sum(p[0] for p in self.history) / n
        mean_y = sum(p[1] for p in self.history) / n
        
        variance = sum((p[0] - mean_x) ** 2 + (p[1] - mean_y) ** 2 for p in self.history) / n
        return variance

    def update(self, x: float, y: float) -> Optional[float]:
        """Appends raw coordinate and returns fatigue ratio if active.
        
        Returns:
            The fatigue ratio (current_var / baseline_var) if fatigue is detected,
            or None if baseline is building or variance is within normal bounds.
        """
        if not self.enabled:
            return None
            
        self.history.append((x, y))
        
        # Calculate current window variance
        current_variance = self._calculate_variance()
        
        if self.baseline_variance is None:
            # Build session baseline variance
            if len(self.history) >= self.window_size:
                self.baseline_variances.append(current_variance)
                if len(self.baseline_variances) >= self.baseline_size:
                    # Establish baseline mean variance (exclude initial zero values)
                    valid_variances = [v for v in self.baseline_variances if v > 1e-7]
                    if valid_variances:
                        self.baseline_variance = sum(valid_variances) / len(valid_variances)
                        logger.info(f"Fatigue baseline variance established: {self.baseline_variance:.6f}")
                    else:
                        self.baseline_variance = 1e-4  # Safe default fall back
            return None
            
        # Baseline is established, monitor fatigue ratio
        if current_variance > self.threshold_ratio * self.baseline_variance:
            ratio = current_variance / self.baseline_variance
            return ratio
            
        return None

    def reset(self) -> None:
        """Resets tracking buffers to rebuild session baseline."""
        self.history.clear()
        self.baseline_variances.clear()
        self.baseline_variance = None
