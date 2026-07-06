import pytest
import time
from typing import List, Tuple, Union, Any

from airtouch.app.engine import AirTouchEngine
from airtouch.gestures.recognizer import GestureType
from airtouch.actions.backend import ActionBackend
# pyrefly: ignore [missing-import]
from tests.test_recognizer import create_mock_hand

class MockBackend(ActionBackend):
    """Logs action dispatches rather than calling OS inputs."""
    
    def __init__(self) -> None:
        self.actions: List[Union[str, Tuple[str, Any, ...]]] = []
        
    def move_cursor(self, x: int, y: int) -> None:
        self.actions.append(("move", x, y))
        
    def click(self, button: str = "left") -> None:
        self.actions.append(("click", button))
        
    def drag_start(self, x: int, y: int) -> None:
        self.actions.append(("drag_start", x, y))
        
    def drag_end(self) -> None:
        self.actions.append("drag_end")
        
    def scroll(self, dy: int) -> None:
        self.actions.append(("scroll", dy))

    def press_key(self, key: str) -> None:
        self.actions.append(("press_key", key))

    def execute_command(self, cmd: str) -> None:
        self.actions.append(("execute_command", cmd))

def test_engine_integration_pipeline_point() -> None:
    """Verifies that 5 consecutive POINT frames trigger cursor move after stability validation."""
    engine = AirTouchEngine()
    mock_backend = MockBackend()
    engine.controller.backend = mock_backend
    
    # We set stability frames to 3 for faster test transitions
    engine.state_machine.stability_frames = 3
    engine.calibrator.x_min = 0.0
    engine.calibrator.x_max = 1.0
    engine.calibrator.y_min = 0.0
    engine.calibrator.y_max = 1.0
    
    t0 = time.time()
    
    # Feed 5 frames of POINT
    for i in range(5):
        hand = create_mock_hand(
            index_tip=(0.45, 0.1, 0.0),    # Extended index
            middle_tip=(0.5, 0.55, 0.0),   # Curled middle
            ring_tip=(0.55, 0.55, 0.0),
            pinky_tip=(0.6, 0.57, 0.0)
        )
        
        # Pipeline execution
        raw_event = engine.recognizer.recognize(hand, t0 + i * 0.03)
        stable_gesture = engine.state_machine.update(raw_event)
        
        screen_pixel_coords = None
        ry = None
        if raw_event.cursor_pos is not None:
            rx, ry = raw_event.cursor_pos
            smoothed_x, smoothed_y = engine.cursor_filter.filter(t0 + i * 0.03, (rx, ry))
            screen_pixel_coords = engine.calibrator.map_coordinates(smoothed_x, smoothed_y)
            
        engine.controller.handle_gesture(stable_gesture, screen_pixel_coords, raw_y=ry)
        
    # Check that moves were dispatched
    moves = [action for action in mock_backend.actions if action[0] == "move"]
    assert len(moves) == 3  # Frame 3, 4, 5 (since stability threshold is 3)
    assert moves[0][1] > 0
    assert moves[0][2] > 0

def test_engine_integration_pipeline_pinch_click() -> None:
    """Verifies that a PINCH transition triggers a left click backend call."""
    engine = AirTouchEngine()
    mock_backend = MockBackend()
    engine.controller.backend = mock_backend
    engine.state_machine.stability_frames = 2
    
    t0 = time.time()
    
    # Feed 3 frames of PINCH
    for i in range(3):
        hand = create_mock_hand(
            index_tip=(0.4, 0.4, 0.0),
            thumb_tip=(0.4, 0.4, 0.0)
        )
        
        raw_event = engine.recognizer.recognize(hand, t0 + i * 0.03)
        stable_gesture = engine.state_machine.update(raw_event)
        
        screen_pixel_coords = None
        ry = None
        if raw_event.cursor_pos is not None:
            rx, ry = raw_event.cursor_pos
            smoothed_x, smoothed_y = engine.cursor_filter.filter(t0 + i * 0.03, (rx, ry))
            screen_pixel_coords = engine.calibrator.map_coordinates(smoothed_x, smoothed_y)
            
        engine.controller.handle_gesture(stable_gesture, screen_pixel_coords, raw_y=ry)
        
    clicks = [action for action in mock_backend.actions if action[0] == "click"]
    assert len(clicks) == 1
    assert clicks[0][1] == "left"
