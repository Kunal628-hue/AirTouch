import yaml
import os
import time
from enum import Enum, auto
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict, Any

from airtouch.tracking.hand_tracker import HandLandmarks, Landmark3D
from airtouch.gestures.geometry import (
    euclidean_distance_3d, 
    normalized_distance, 
    calculate_hand_size, 
    is_finger_extended
)

class GestureType(Enum):
    POINT = auto()
    PINCH = auto()
    PINCH_HOLD = auto()
    RIGHT_CLICK = auto()
    TWO_FINGER_SCROLL = auto()
    PALM_OPEN_HOLD = auto()
    FIST = auto()
    SWIPE_LEFT = auto()
    SWIPE_RIGHT = auto()
    QUIT = auto()
    NONE = auto()

@dataclass
class GestureEvent:
    """Represents a classified gesture event."""
    gesture_type: GestureType
    confidence: float
    hand_side: str
    cursor_pos: Optional[Tuple[float, float]] = None  # Normalized (x, y) coordinates

class GestureRecognizer:
    """Classifies HandLandmarks into GestureEvents using configurable geometric rules."""
    
    def __init__(self, config_path: str = "config/gestures.yaml") -> None:
        """Loads gesture classification thresholds from config."""
        self.config_path = config_path
        self.thresholds: Dict[str, Any] = {}
        self._load_config()
        
        # Swipe tracking states: maps hand side -> list of (wrist_x, wrist_y, timestamp)
        self.motion_history: Dict[str, List[Tuple[float, float, float]]] = {
            "Left": [],
            "Right": []
        }
        # Palm open hold start timer: maps hand side -> timestamp
        self.palm_open_start_time: Dict[str, Optional[float]] = {
            "Left": None,
            "Right": None
        }
        # Last swipe trigger time to cooldown swipes: maps hand side -> timestamp
        self.last_swipe_time: Dict[str, float] = {
            "Left": 0.0,
            "Right": 0.0
        }

    def _load_config(self) -> None:
        """Loads configuration from YAML file or falls back to defaults."""
        self.config_data: Dict[str, Any] = {}
        if os.path.exists(self.config_path):
            with open(self.config_path, "r") as f:
                self.config_data = yaml.safe_load(f) or {}
                self.thresholds = self.config_data.get("thresholds", {})
        
        # Ensure default fallbacks if missing
        self.pinch_click = float(self.thresholds.get("pinch_click", 0.05))
        self.right_click = float(self.thresholds.get("right_click", 0.05))
        self.fist_curl = float(self.thresholds.get("fist_curl", 0.8))
        self.point_extension = float(self.thresholds.get("point_extension", 0.8))
        self.palm_open_spread = float(self.thresholds.get("palm_open_spread", 1.2))
        self.palm_open_hold_time = float(self.thresholds.get("palm_open_hold_time", 1.5))
        self.swipe_velocity = float(self.thresholds.get("swipe_velocity_threshold", 0.2))
        self.swipe_min_dist = float(self.thresholds.get("swipe_min_distance", 0.15))
        self.swipe_window = float(self.thresholds.get("swipe_time_window", 0.3))

    def _detect_swipe(self, hand_side: str, wrist: Landmark3D, now: float) -> Optional[GestureType]:
        """Tracks wrist history and detects left/right swipes based on velocity.
        
        Returns:
            SWIPE_LEFT, SWIPE_RIGHT, or None.
        """
        history = self.motion_history[hand_side]
        history.append((wrist.x, wrist.y, now))
        
        # Evict records older than the time window
        self.motion_history[hand_side] = [
            record for record in history if now - record[2] <= self.swipe_window
        ]
        history = self.motion_history[hand_side]
        
        if len(history) < 3:
            return None
            
        # Cooldown check to prevent multiple swipes back-to-back
        if now - self.last_swipe_time[hand_side] < 0.8:
            return None

        oldest = history[0]
        newest = history[-1]
        
        dx = newest[0] - oldest[0]
        dt = newest[2] - oldest[2]
        
        if dt > 0.05:
            velocity = abs(dx) / dt
            # Check displacement and velocity thresholds
            if abs(dx) >= self.swipe_min_dist and velocity >= self.swipe_velocity:
                self.last_swipe_time[hand_side] = now
                # Clear history after gesture trigger
                self.motion_history[hand_side] = []
                # In camera/flipped space: moving left means x decreases (negative dx)
                if dx < 0:
                    return GestureType.SWIPE_LEFT
                else:
                    return GestureType.SWIPE_RIGHT
                    
        return None

    def recognize(self, hand_landmarks: HandLandmarks, timestamp: float) -> GestureEvent:
        """Classifies hand landmark geometries into a specific GestureEvent.
        
        Args:
            hand_landmarks: The tracked landmarks structure.
            timestamp: The frame's current timestamp (time.time()).
            
        Returns:
            A populated GestureEvent.
        """
        landmarks = hand_landmarks.landmarks
        side = hand_landmarks.handedness
        confidence = hand_landmarks.confidence
        
        if len(landmarks) < 21:
            return GestureEvent(GestureType.NONE, 0.0, side)
            
        hand_size = calculate_hand_size(landmarks)
        
        # 1. Wrist Swipe check
        swipe = self._detect_swipe(side, landmarks[0], timestamp)
        if swipe is not None:
            return GestureEvent(swipe, confidence, side)
            
        # 2. Extract finger extensions
        index_extended = is_finger_extended(landmarks, 5, 8, hand_size, self.point_extension)
        middle_extended = is_finger_extended(landmarks, 9, 12, hand_size, self.point_extension)
        ring_extended = is_finger_extended(landmarks, 13, 16, hand_size, self.point_extension)
        pinky_extended = is_finger_extended(landmarks, 17, 20, hand_size, self.point_extension)
        
        # 3-Finger Right Click: Index, Middle, and Ring extended, Pinky curled
        if index_extended and middle_extended and ring_extended and not pinky_extended:
            return GestureEvent(GestureType.RIGHT_CLICK, confidence, side)
        
        # 3. Pinch & Click checks (Thumb tip [4] close to Finger tip)
        thumb_tip = landmarks[4]
        index_tip = landmarks[8]
        middle_tip = landmarks[12]
        ring_tip = landmarks[16]
        pinky_tip = landmarks[20]
        
        dist_thumb_index = normalized_distance(thumb_tip, index_tip, hand_size)
        dist_thumb_middle = normalized_distance(thumb_tip, middle_tip, hand_size)
        
        if dist_thumb_index < self.pinch_click:
            # Check if this is a pinch click (index and thumb meet)
            return GestureEvent(
                GestureType.PINCH, 
                confidence, 
                side, 
                cursor_pos=(index_tip.x, index_tip.y)
            )
            
        if dist_thumb_middle < self.right_click:
            # Check for thumb-middle pinch click (right click)
            return GestureEvent(GestureType.RIGHT_CLICK, confidence, side)
            
        # 4. Fist check (all major fingers curled close to base)
        # Distance between knuckle base and finger tips is low
        idx_base_dist = normalized_distance(landmarks[5], index_tip, hand_size)
        mid_base_dist = normalized_distance(landmarks[9], middle_tip, hand_size)
        ring_base_dist = normalized_distance(landmarks[13], ring_tip, hand_size)
        pnk_base_dist = normalized_distance(landmarks[17], pinky_tip, hand_size)
        
        is_fist = (
            idx_base_dist < self.fist_curl and 
            mid_base_dist < self.fist_curl and 
            ring_base_dist < self.fist_curl and 
            pnk_base_dist < self.fist_curl
        )
        if is_fist:
            return GestureEvent(
                GestureType.FIST, 
                confidence, 
                side, 
                cursor_pos=(landmarks[9].x, landmarks[9].y)
            )
            
        # 5. Open Palm Hold check (all fingers extended and spread out)
        is_palm_open = (
            index_extended and 
            middle_extended and 
            ring_extended and 
            pinky_extended
        )
        
        if is_palm_open:
            start_time = self.palm_open_start_time[side]
            if start_time is None:
                self.palm_open_start_time[side] = timestamp
            elif timestamp - start_time >= self.palm_open_hold_time:
                # Trigger PALM_OPEN_HOLD event
                self.palm_open_start_time[side] = None  # Reset timer
                return GestureEvent(GestureType.PALM_OPEN_HOLD, confidence, side)
        else:
            self.palm_open_start_time[side] = None

        # 6. Two Finger Scroll (Index & Middle extended, Ring & Pinky curled)
        if index_extended and middle_extended and not ring_extended and not pinky_extended:
            # Cursor pos tracked by average of index and middle fingertip coordinates
            avg_x = (index_tip.x + middle_tip.x) / 2.0
            avg_y = (index_tip.y + middle_tip.y) / 2.0
            return GestureEvent(GestureType.TWO_FINGER_SCROLL, confidence, side, cursor_pos=(avg_x, avg_y))
            
        # 7. Point Cursor Tracking (Index extended, others curled)
        if index_extended and not middle_extended and not ring_extended and not pinky_extended:
            return GestureEvent(
                GestureType.POINT, 
                confidence, 
                side, 
                cursor_pos=(index_tip.x, index_tip.y)
            )
            
        # 8. Quit gesture (Pinky extended, Index, Middle, Ring curled)
        if pinky_extended and not index_extended and not middle_extended and not ring_extended:
            return GestureEvent(GestureType.QUIT, confidence, side)
            
        return GestureEvent(GestureType.NONE, 0.0, side)
