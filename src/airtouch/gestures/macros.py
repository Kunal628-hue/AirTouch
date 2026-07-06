import os
import math
import yaml
import logging
from typing import List, Tuple, Dict, Any, Optional

logger = logging.getLogger("AirTouchMacroManager")

def dtw_distance(s1: List[Tuple[float, float, float]], s2: List[Tuple[float, float, float]]) -> float:
    """Computes normalized Dynamic Time Warping distance between two 3D trajectories."""
    n, m = len(s1), len(s2)
    if n == 0 or m == 0:
        return float('inf')
        
    dp = [[float('inf')] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0
    
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            p1 = s1[i-1]
            p2 = s2[j-1]
            # 3D Euclidean distance
            dist = math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2 + (p1[2] - p2[2])**2)
            dp[i][j] = dist + min(dp[i-1][j], dp[i][j-1], dp[i-1][j-1])
            
    return dp[n][m] / (n + m)

class MacroManager:
    """Manages custom gesture macro recording, serialization, and DTW matching."""
    
    def __init__(self, macros_path: str = "config/macros.yaml", max_len: int = 30) -> None:
        self.macros_path = macros_path
        self.max_len = max_len
        self.macros: Dict[str, Dict[str, Any]] = {}
        
        # Recording states
        self.recording_name: Optional[str] = None
        self.recording_action_type: Optional[str] = None
        self.recording_action_value: Optional[str] = None
        self.recording_buffer: List[Tuple[float, float, float]] = []
        
        self.load_macros()

    def load_macros(self) -> None:
        """Loads macros from YAML file."""
        if os.path.exists(self.macros_path):
            try:
                with open(self.macros_path, "r") as f:
                    data = yaml.safe_load(f) or {}
                    self.macros = data.get("macros", {})
                logger.info(f"Loaded {len(self.macros)} custom gesture macros.")
            except Exception as e:
                logger.error(f"Failed to load macros: {e}")
        else:
            self.macros = {}

    def save_macros(self) -> None:
        """Saves macros back to YAML file."""
        os.makedirs(os.path.dirname(os.path.abspath(self.macros_path)), exist_ok=True)
        try:
            with open(self.macros_path, "w") as f:
                yaml.safe_dump({"macros": self.macros}, f)
            logger.info("Saved custom gesture macros successfully.")
        except Exception as e:
            logger.error(f"Failed to save macros: {e}")

    def start_recording(self, name: str, action_type: str, action_value: str) -> None:
        """Starts recording a custom trajectory for macro mapping."""
        self.recording_name = name
        self.recording_action_type = action_type
        self.recording_action_value = action_value
        self.recording_buffer.clear()
        logger.info(f"Started macro recording for '{name}' (type: {action_type}, value: {action_value})")

    def update_recording(self, rx: float, ry: float, rz: float) -> Optional[str]:
        """Appends a 3D relative point coordinate during recording.
        
        Returns:
            Success message string if recording reaches max length and is saved, None otherwise.
        """
        if self.recording_name is None:
            return None
            
        self.recording_buffer.append((rx, ry, rz))
        
        if len(self.recording_buffer) >= self.max_len:
            # Save macro
            self.macros[self.recording_name] = {
                "trajectory": list(self.recording_buffer),
                "action_type": self.recording_action_type,
                "action_value": self.recording_action_value
            }
            self.save_macros()
            
            # Clear states
            msg = f"Custom macro '{self.recording_name}' recorded and saved successfully."
            logger.info(msg)
            self.recording_name = None
            self.recording_buffer.clear()
            return msg
            
        return None

    def match_trajectory(
        self, 
        current_buffer: List[Tuple[float, float, float]], 
        threshold: float = 0.08
    ) -> Optional[Tuple[str, str, str]]:
        """Matches a rolling buffer sequence against all saved macro templates.
        
        Returns:
            A tuple of (macro_name, action_type, action_value) if matched, None otherwise.
        """
        if not self.macros or len(current_buffer) < max(2, self.max_len // 2):
            return None
            
        # Standardize current buffer length (downsample if longer than template max_len)
        s1 = current_buffer
        if len(s1) > self.max_len:
            step = len(s1) / self.max_len
            s1 = [s1[int(i * step)] for i in range(self.max_len)]
            
        best_match: Optional[str] = None
        min_dist = float('inf')
        
        for name, macro_info in self.macros.items():
            s2 = [tuple(p) for p in macro_info["trajectory"]]  # Ensure tuple format
            dist = dtw_distance(s1, s2)
            if dist < min_dist and dist < threshold:
                min_dist = dist
                best_match = name
                
        if best_match:
            info = self.macros[best_match]
            logger.info(f"DTW Match Triggered: '{best_match}' (distance: {min_dist:.4f})")
            return best_match, info["action_type"], info["action_value"]
            
        return None
