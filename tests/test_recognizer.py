import pytest
import time
from airtouch.tracking.hand_tracker import HandLandmarks, Landmark3D
from airtouch.gestures.recognizer import GestureRecognizer, GestureType, GestureEvent

def create_mock_hand(
    wrist: tuple = (0.5, 0.9, 0.0),
    middle_mcp: tuple = (0.5, 0.5, 0.0),
    index_tip: tuple = (0.45, 0.55, 0.0),
    middle_tip: tuple = (0.5, 0.55, 0.0),
    ring_tip: tuple = (0.55, 0.55, 0.0),
    pinky_tip: tuple = (0.6, 0.57, 0.0),
    thumb_tip: tuple = (0.35, 0.6, 0.0),
    handedness: str = "Right"
) -> HandLandmarks:
    """Helper to build a 21-landmark mock hand with custom tips."""
    landmarks = [Landmark3D(x=0.0, y=0.0, z=0.0) for _ in range(21)]
    # Wrist (0)
    landmarks[0] = Landmark3D(x=wrist[0], y=wrist[1], z=wrist[2])
    # Thumb (1-4)
    landmarks[1] = Landmark3D(x=0.4, y=0.8, z=0.0)
    landmarks[2] = Landmark3D(x=0.35, y=0.75, z=0.0)
    landmarks[3] = Landmark3D(x=0.35, y=0.7, z=0.0)
    landmarks[4] = Landmark3D(x=thumb_tip[0], y=thumb_tip[1], z=thumb_tip[2])
    
    # Index (5-8)
    landmarks[5] = Landmark3D(x=0.45, y=0.5, z=0.0)  # Index MCP
    landmarks[6] = Landmark3D(x=0.45, y=0.45, z=0.0)
    landmarks[7] = Landmark3D(x=0.45, y=0.4, z=0.0)
    landmarks[8] = Landmark3D(x=index_tip[0], y=index_tip[1], z=index_tip[2])
    
    # Middle (9-12)
    landmarks[9] = Landmark3D(x=middle_mcp[0], y=middle_mcp[1], z=middle_mcp[2])  # Middle MCP
    landmarks[10] = Landmark3D(x=0.5, y=0.45, z=0.0)
    landmarks[11] = Landmark3D(x=0.5, y=0.4, z=0.0)
    landmarks[12] = Landmark3D(x=middle_tip[0], y=middle_tip[1], z=middle_tip[2])
    
    # Ring (13-16)
    landmarks[13] = Landmark3D(x=0.55, y=0.5, z=0.0)  # Ring MCP
    landmarks[14] = Landmark3D(x=0.55, y=0.45, z=0.0)
    landmarks[15] = Landmark3D(x=0.55, y=0.4, z=0.0)
    landmarks[16] = Landmark3D(x=ring_tip[0], y=ring_tip[1], z=ring_tip[2])
    
    # Pinky (17-20)
    landmarks[17] = Landmark3D(x=0.6, y=0.52, z=0.0)  # Pinky MCP
    landmarks[18] = Landmark3D(x=0.6, y=0.48, z=0.0)
    landmarks[19] = Landmark3D(x=0.6, y=0.44, z=0.0)
    landmarks[20] = Landmark3D(x=pinky_tip[0], y=pinky_tip[1], z=pinky_tip[2])
    
    return HandLandmarks(landmarks=landmarks, handedness=handedness, confidence=0.9)

def test_recognize_fist() -> None:
    """Verifies that all curled fingers trigger a FIST gesture."""
    recognizer = GestureRecognizer()
    hand = create_mock_hand(
        index_tip=(0.45, 0.55, 0.0),   # Close to base 5
        middle_tip=(0.5, 0.55, 0.0),   # Close to base 9
        ring_tip=(0.55, 0.55, 0.0),   # Close to base 13
        pinky_tip=(0.6, 0.57, 0.0)    # Close to base 17
    )
    event = recognizer.recognize(hand, time.time())
    assert event.gesture_type == GestureType.FIST

def test_recognize_point() -> None:
    """Verifies POINT gesture: index extended, other fingers curled."""
    recognizer = GestureRecognizer()
    # Hand size (Wrist 0 to Middle MCP 9) is 0.4.
    # Index MCP is at (0.45, 0.5, 0.0). We extend tip to (0.45, 0.1, 0.0).
    # Distance is 0.4 (equal to 1.0 * hand_size, which is > point_extension threshold 0.8).
    hand = create_mock_hand(
        index_tip=(0.45, 0.1, 0.0),    # Extended
        middle_tip=(0.5, 0.55, 0.0),   # Curled
        ring_tip=(0.55, 0.55, 0.0),    # Curled
        pinky_tip=(0.6, 0.57, 0.0)     # Curled
    )
    event = recognizer.recognize(hand, time.time())
    assert event.gesture_type == GestureType.POINT
    assert event.cursor_pos == pytest.approx((0.45, 0.1))

def test_recognize_pinch() -> None:
    """Verifies PINCH gesture: thumb tip and index tip are close."""
    recognizer = GestureRecognizer()
    # Index tip and thumb tip meet at (0.4, 0.4)
    hand = create_mock_hand(
        index_tip=(0.4, 0.4, 0.0),
        thumb_tip=(0.4, 0.4, 0.0)
    )
    event = recognizer.recognize(hand, time.time())
    assert event.gesture_type == GestureType.PINCH
    assert event.cursor_pos == pytest.approx((0.4, 0.4))

def test_recognize_right_click() -> None:
    """Verifies RIGHT_CLICK gesture: thumb tip and middle tip are close."""
    recognizer = GestureRecognizer()
    # Middle tip and thumb tip meet at (0.4, 0.4)
    hand = create_mock_hand(
        middle_tip=(0.4, 0.4, 0.0),
        thumb_tip=(0.4, 0.4, 0.0)
    )
    event = recognizer.recognize(hand, time.time())
    assert event.gesture_type == GestureType.RIGHT_CLICK

def test_recognize_scroll() -> None:
    """Verifies TWO_FINGER_SCROLL gesture: index and middle extended, others curled."""
    recognizer = GestureRecognizer()
    hand = create_mock_hand(
        index_tip=(0.45, 0.1, 0.0),    # Extended
        middle_tip=(0.5, 0.1, 0.0),     # Extended
        ring_tip=(0.55, 0.55, 0.0),    # Curled
        pinky_tip=(0.6, 0.57, 0.0)     # Curled
    )
    event = recognizer.recognize(hand, time.time())
    assert event.gesture_type == GestureType.TWO_FINGER_SCROLL

def test_recognize_palm_open() -> None:
    """Verifies PALM_OPEN_HOLD holds state transition timer correctly."""
    recognizer = GestureRecognizer()
    hand = create_mock_hand(
        index_tip=(0.45, 0.1, 0.0),
        middle_tip=(0.5, 0.1, 0.0),
        ring_tip=(0.55, 0.1, 0.0),
        pinky_tip=(0.6, 0.12, 0.0)
    )
    
    t0 = time.time()
    # Initial classification checks timer start
    event = recognizer.recognize(hand, t0)
    assert event.gesture_type == GestureType.NONE
    
    # 0.5 seconds later (threshold is 1.5s)
    event = recognizer.recognize(hand, t0 + 0.5)
    assert event.gesture_type == GestureType.NONE
    
    # 1.6 seconds later
    event = recognizer.recognize(hand, t0 + 1.6)
    assert event.gesture_type == GestureType.PALM_OPEN_HOLD

def test_swipe_detection() -> None:
    """Verifies horizontal velocity triggers SWIPE_LEFT / SWIPE_RIGHT correctly."""
    recognizer = GestureRecognizer()
    t0 = time.time()
    
    # Simulate moving wrist rapidly to the left (x decreases)
    # Target window is 0.3s. Trigger threshold is dx > 0.15, velocity > 0.2
    h1 = create_mock_hand(wrist=(0.6, 0.9, 0.0))
    recognizer.recognize(h1, t0)
    
    h2 = create_mock_hand(wrist=(0.5, 0.9, 0.0))
    recognizer.recognize(h2, t0 + 0.1)
    
    h3 = create_mock_hand(wrist=(0.3, 0.9, 0.0))
    event = recognizer.recognize(h3, t0 + 0.2)
    # dx = 0.3 - 0.6 = -0.3. dt = 0.2. velocity = 1.5. dx > min_dist (0.15).
    assert event.gesture_type == GestureType.SWIPE_LEFT
