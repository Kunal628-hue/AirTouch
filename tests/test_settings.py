import os
import pytest
import yaml
from airtouch.config.loader import load_config, save_config, AirTouchConfig, CaptureConfig

def test_config_missing_file() -> None:
    """Verifies that loading a non-existent configuration path raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        load_config("non_existent_config_file_path_1234.yaml")

def test_config_malformed_yaml(tmp_path) -> None:
    """Verifies that loading a corrupted YAML file raises ValueError."""
    corrupted_file = tmp_path / "corrupted_config.yaml"
    with open(corrupted_file, "w") as f:
        f.write("capture:\n  device_index: [unclosed_list_bracket\n")
        
    with pytest.raises(ValueError):
        load_config(str(corrupted_file))

def test_config_save_load_roundtrip(tmp_path, mock_capture_config, mock_tracking_config) -> None:
    """Verifies that saving config and reloading it yields identical parameter values."""
    temp_file = tmp_path / "temp_config.yaml"
    
    # Load default settings class structure
    from airtouch.config.loader import GesturesConfig, ActionsConfig, CalibrationConfig
    
    gestures = GesturesConfig(
        pinch_click_threshold=0.07,
        drag_dwell_frames=5,
        scroll_speed_scale=2.5,
        palm_open_spread_threshold=0.15
    )
    actions = ActionsConfig(
        cursor_smoothing_factor=0.6,
        click_cooldown_ms=250
    )
    calibration = CalibrationConfig(
        x_min=0.1, x_max=0.9, y_min=0.1, y_max=0.9,
        screen_width=1920, screen_height=1080
    )
    
    config = AirTouchConfig(
        capture=mock_capture_config,
        tracking=mock_tracking_config,
        gestures=gestures,
        actions=actions,
        calibration=calibration
    )
    
    # Save config
    save_config(config, str(temp_file))
    assert os.path.exists(temp_file)
    
    # Load config and assert fields
    loaded = load_config(str(temp_file))
    
    assert loaded.capture.device_index == config.capture.device_index
    assert loaded.capture.resolution == config.capture.resolution
    assert loaded.capture.target_fps == config.capture.target_fps
    assert loaded.capture.adaptive_fps == config.capture.adaptive_fps
    
    assert loaded.tracking.max_hands == config.tracking.max_hands
    assert loaded.tracking.min_detection_confidence == config.tracking.min_detection_confidence
    
    assert loaded.gestures.pinch_click_threshold == pytest.approx(0.07)
    assert loaded.gestures.drag_dwell_frames == 5
    assert loaded.gestures.scroll_speed_scale == pytest.approx(2.5)
    
    assert loaded.actions.cursor_smoothing_factor == pytest.approx(0.6)
    assert loaded.actions.click_cooldown_ms == 250
    
    assert loaded.calibration.x_min == pytest.approx(0.1)
    assert loaded.calibration.x_max == pytest.approx(0.9)
    assert loaded.calibration.screen_width == 1920
