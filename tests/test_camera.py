from unittest.mock import MagicMock, patch
import pytest
import numpy as np
import cv2
from airtouch.capture.camera import Camera
from airtouch.config.loader import CaptureConfig

def test_camera_initialization(mock_capture_config: CaptureConfig) -> None:
    """Verifies that properties are loaded correctly from config on initialization."""
    camera = Camera(mock_capture_config)
    assert camera.device_index == 0
    assert camera.resolution == (640, 480)
    assert camera.target_fps == 30
    assert camera.current_target_fps == 30.0
    assert camera.is_connected is False

@patch('psutil.cpu_percent')
def test_adaptive_fps_throttling(mock_cpu: MagicMock, mock_capture_config: CaptureConfig) -> None:
    """Verifies that the target FPS is throttled when CPU is overloaded, and restored when normal."""
    camera = Camera(mock_capture_config)
    camera.adaptive_fps = True
    camera.target_fps = 30
    camera.min_fps = 10
    camera.cpu_throttle_threshold = 80.0
    
    # Initially we should be at target FPS
    assert camera.current_target_fps == 30.0
    
    # Trigger high CPU load
    mock_cpu.return_value = 85.0
    
    # Run the cycle to trigger CPU check frame interval
    for _ in range(camera.cpu_check_frame_interval):
        camera._adapt_frame_rate()
        
    assert camera.current_target_fps == 10.0
    
    # Restore normal CPU load
    mock_cpu.return_value = 40.0
    
    # Run the cycle to trigger interval check again
    for _ in range(camera.cpu_check_frame_interval):
        camera._adapt_frame_rate()
        
    assert camera.current_target_fps == 30.0

@patch('cv2.VideoCapture')
def test_camera_open_success(mock_video_capture: MagicMock, mock_capture_config: CaptureConfig) -> None:
    """Verifies successful camera initialization calls correct OpenCV properties."""
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = True
    mock_video_capture.return_value = mock_cap
    
    camera = Camera(mock_capture_config)
    success = camera.open()
    
    assert success is True
    assert camera.is_connected is True
    mock_cap.set.assert_any_call(cv2.CAP_PROP_FRAME_WIDTH, 640)
    mock_cap.set.assert_any_call(cv2.CAP_PROP_FRAME_HEIGHT, 480)

@patch('cv2.VideoCapture')
def test_camera_open_failure(mock_video_capture: MagicMock, mock_capture_config: CaptureConfig) -> None:
    """Verifies that camera open failure updates states appropriately."""
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = False
    mock_video_capture.return_value = mock_cap
    
    camera = Camera(mock_capture_config)
    success = camera.open()
    
    assert success is False
    assert camera.is_connected is False
    assert camera.cap is None

@patch('cv2.VideoCapture')
@patch('time.sleep')  # Mock sleep so tests run instantly
def test_camera_read_disconnect(mock_sleep: MagicMock, mock_video_capture: MagicMock, mock_capture_config: CaptureConfig) -> None:
    """Verifies that read failures trigger camera release and transition to disconnected state."""
    mock_cap = MagicMock()
    mock_cap.isOpened.return_value = True
    # Simulate read failure: returns (False, None)
    mock_cap.read.return_value = (False, None)
    mock_video_capture.return_value = mock_cap
    
    camera = Camera(mock_capture_config)
    camera.open()
    
    # Attempt frame read
    success, frame = camera.read()
    
    assert success is False
    assert frame is None
    assert camera.is_connected is False
    mock_cap.release.assert_called_once()
