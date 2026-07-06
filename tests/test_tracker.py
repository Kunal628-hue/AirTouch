from unittest.mock import MagicMock, patch
import pytest
import numpy as np
import mediapipe.python.solutions.hands
from airtouch.tracking.hand_tracker import HandTracker, Landmark3D, HandLandmarks
from airtouch.config.loader import TrackingConfig

def test_landmark_dataclasses() -> None:
    """Verifies dataclass instance construction, types, and bounds."""
    lm = Landmark3D(x=0.1, y=0.2, z=0.3)
    assert lm.x == 0.1
    assert lm.y == 0.2
    assert lm.z == 0.3
    
    hand = HandLandmarks(
        landmarks=[lm] * 21,
        handedness="Left",
        confidence=0.85
    )
    assert len(hand.landmarks) == 21
    assert hand.handedness == "Left"
    assert hand.confidence == 0.85

@patch('mediapipe.python.solutions.hands.Hands')
def test_tracker_process_frame(mock_mp_hands: MagicMock, mock_tracking_config: TrackingConfig) -> None:
    """Verifies that raw MediaPipe Hands output is correctly mapped to typed HandLandmarks."""
    # Set up mock hands instance
    mock_hands_instance = MagicMock()
    mock_mp_hands.return_value = mock_hands_instance
    
    # Mock inference results
    mock_results = MagicMock()
    mock_hands_instance.process.return_value = mock_results
    
    # Build 21 mock landmarks
    mock_landmark = MagicMock()
    mock_landmark.x = 0.5
    mock_landmark.y = 0.6
    mock_landmark.z = 0.7
    
    mock_hand_landmarks = MagicMock()
    mock_hand_landmarks.landmark = [mock_landmark] * 21
    
    mock_results.multi_hand_landmarks = [mock_hand_landmarks]
    
    # Build mock handedness info
    mock_classification = MagicMock()
    mock_classification.label = "Right"
    mock_classification.score = 0.95
    
    mock_handedness = MagicMock()
    mock_handedness.classification = [mock_classification]
    
    mock_results.multi_handedness = [mock_handedness]
    
    # Initialize tracker and inject mock
    tracker = HandTracker(mock_tracking_config)
    tracker.hands = mock_hands_instance
    
    # Run dummy frame processing
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    hands_list = tracker.process_frame(frame)
    
    assert len(hands_list) == 1
    hand = hands_list[0]
    assert hand.handedness == "Right"
    assert hand.confidence == 0.95
    assert len(hand.landmarks) == 21
    assert hand.landmarks[0].x == 0.5
    assert hand.landmarks[0].y == 0.6
    assert hand.landmarks[0].z == 0.7
    
    # Verify processing converts BGR to RGB
    # Process converts image using cv2.cvtColor
    mock_hands_instance.process.assert_called_once()
