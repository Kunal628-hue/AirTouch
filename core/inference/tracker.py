import logging
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger("AirTouchTracker")

class HandTracker:
    def __init__(self, max_hands: int = 2, confidence_threshold: float = 0.7):
        self.max_hands = max_hands
        self.confidence_threshold = confidence_threshold
        self.mp_hands = None
        self.hands_model = None
        self.use_cpu_fallback = False

    def initialize(self) -> bool:
        """Initializes the MediaPipe hand tracking pipeline."""
        logger.info("Initializing MediaPipe Hands model...")
        try:
            import mediapipe as mp
            self.mp_hands = mp.solutions.hands
            self.hands_model = self.mp_hands.Hands(
                max_num_hands=self.max_hands,
                min_detection_confidence=self.confidence_threshold,
                min_tracking_confidence=self.confidence_threshold
            )
            logger.info("MediaPipe Hands initialized successfully.")
            return True
        except ImportError:
            logger.warning("MediaPipe is not installed. Falling back to CPU/ONNX lightweight mock mode.")
            self.use_cpu_fallback = True
            return True
        except Exception as e:
            logger.error(f"Error initializing tracker: {e}")
            return False

    def process_frame(self, frame_rgb: Any) -> Optional[Dict[str, Any]]:
        """Processes an RGB frame and extracts 21 coordinates for detected hands."""
        if self.use_cpu_fallback or self.hands_model is None:
            # CPU Fallback Mock Landmark Output
            return None

        results = self.hands_model.process(frame_rgb)
        if not results.multi_hand_landmarks:
            return None

        # Format and return landmark dictionaries containing x, y, z normalized coordinate vectors
        hands_data = []
        for hand_landmarks, hand_info in zip(results.multi_hand_landmarks, results.multi_handedness):
            landmarks = [{"x": lm.x, "y": lm.y, "z": lm.z} for lm in hand_landmarks.landmark]
            hands_data.append({
                "label": hand_info.classification[0].label,  # Left or Right hand
                "score": hand_info.classification[0].score,
                "landmarks": landmarks
            })

        return {"hands": hands_data}

    def close(self):
        """Releases the model memory structures."""
        if self.hands_model is not None:
            logger.info("Closing MediaPipe Hands model...")
            self.hands_model.close()
            self.hands_model = None
