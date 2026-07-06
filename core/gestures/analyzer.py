import math
from typing import Dict, Any, Optional, List

class GestureAnalyzer:
    def __init__(self, click_threshold: float = 0.05):
        self.click_threshold = click_threshold  # Normalized distance

    def calculate_distance(self, p1: Dict[str, float], p2: Dict[str, float]) -> float:
        """Helper to calculate Euclidean distance between two 3D coordinates."""
        return math.sqrt((p1['x'] - p2['x'])**2 + (p1['y'] - p2['y'])**2 + (p1['z'] - p2['z'])**2)

    def analyze_landmarks(self, hands_data: Dict[str, Any]) -> List[str]:
        """Analyzes landmark coordinates and returns detected gestures."""
        detected_gestures = []
        for hand in hands_data.get("hands", []):
            landmarks = hand.get("landmarks", [])
            if len(landmarks) < 21:
                continue

            # Core Landmarks
            thumb_tip = landmarks[4]
            index_tip = landmarks[8]
            middle_tip = landmarks[12]
            
            # Left Click / Pinch check: Distance between thumb tip and index tip
            pinch_dist = self.calculate_distance(thumb_tip, index_tip)
            if pinch_dist < self.click_threshold:
                detected_gestures.append("pinch_left_click")

            # Right Click check: Distance between thumb tip and middle tip
            right_click_dist = self.calculate_distance(thumb_tip, middle_tip)
            if right_click_dist < self.click_threshold:
                detected_gestures.append("pinch_right_click")
                
            # Fist gesture (rough calculation: all fingers folded close to MCP joints)
            # Victory sign (index and middle extended, others closed)
            # Open palm (all fingers extended and separated)
            # Custom rule-based heuristics can be added here
            
        return detected_gestures
