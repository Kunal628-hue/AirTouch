import pytest
from airtouch.config.loader import CaptureConfig, TrackingConfig

@pytest.fixture
def mock_capture_config() -> CaptureConfig:
    """Fixture containing a CaptureConfig stub."""
    return CaptureConfig(
        device_index=0,
        resolution=(640, 480),
        target_fps=30,
        adaptive_fps=True,
        cpu_throttle_threshold=80.0,
        min_fps=10
    )

@pytest.fixture
def mock_tracking_config() -> TrackingConfig:
    """Fixture containing a TrackingConfig stub."""
    return TrackingConfig(
        max_hands=2,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.6
    )
