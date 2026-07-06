import logging
from dataclasses import dataclass
from typing import List, Optional
import cv2
import numpy as np

from airtouch.config.loader import TrackingConfig

logger = logging.getLogger("AirTouchHandTracker")

@dataclass
class Landmark3D:
    """Represents a single 3D coordinate point."""
    x: float
    y: float
    z: float

@dataclass
class HandLandmarks:
    """Contains landmarks, classification, and confidence for a single hand."""
    landmarks: List[Landmark3D]
    handedness: str  # "Left" or "Right"
    confidence: float

class HandTracker:
    """Wraps MediaPipe Hands to detect and track hand landmarks in camera frames."""
    
    def __init__(self, config: TrackingConfig) -> None:
        """Initializes the MediaPipe Hands object using parameters from config.
        
        Args:
            config: TrackingConfig containing model thresholds and max hands limits.
        """
        self.max_hands: int = config.max_hands
        self.min_detection_confidence: float = config.min_detection_confidence
        self.min_tracking_confidence: float = config.min_tracking_confidence
        
        self.mp_hands: Optional[Any] = None
        self.hands: Optional[Any] = None
        
        self._initialize_model()

    def _initialize_model(self) -> None:
        """Loads the MediaPipe Hands package and initializes the model."""
        try:
            import mediapipe.python.solutions.hands as mp_hands
            self.mp_hands = mp_hands
            self.hands = self.mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=self.max_hands,
                model_complexity=1,
                min_detection_confidence=self.min_detection_confidence,
                min_tracking_confidence=self.min_tracking_confidence
            )
            logger.info("MediaPipe Hands model successfully loaded.")
        except ImportError:
            logger.error("MediaPipe is not installed. Hand tracking will not be functional.")
            self.hands = None

    def process_frame(self, frame: np.ndarray) -> List[HandLandmarks]:
        """Runs hand tracking inference on a single BGR image.
        
        Args:
            frame: A BGR OpenCV image array.
            
        Returns:
            A list of HandLandmarks, one for each tracked hand.
        """
        if self.hands is None:
            return []

        # Convert the BGR image to RGB before processing.
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(frame_rgb)
        
        if not results.multi_hand_landmarks:
            return []

        hands_list: List[HandLandmarks] = []
        
        for hand_landmarks, handedness_info in zip(results.multi_hand_landmarks, results.multi_handedness):
            # Extract the 21 landmarks
            points: List[Landmark3D] = []
            for lm in hand_landmarks.landmark:
                points.append(Landmark3D(x=float(lm.x), y=float(lm.y), z=float(lm.z)))
            
            # Extract handedness and confidence
            # MediaPipe multi_handedness has a list of classifications
            classification = handedness_info.classification[0]
            hand_label = classification.label  # "Left" or "Right"
            confidence = float(classification.score)
            
            hands_list.append(
                HandLandmarks(
                    landmarks=points,
                    handedness=hand_label,
                    confidence=confidence
                )
            )
            
        return hands_list

    def close(self) -> None:
        """Closes the MediaPipe Hands tracker session to release resources."""
        if self.hands is not None:
            logger.info("Closing MediaPipe Hands instance.")
            self.hands.close()
            self.hands = None
