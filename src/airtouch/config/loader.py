import os
import yaml
from dataclasses import dataclass
from typing import Tuple, Dict, Any

@dataclass
class CaptureConfig:
    """Configuration for camera capture layer."""
    device_index: int
    resolution: Tuple[int, int]
    target_fps: int
    adaptive_fps: bool
    cpu_throttle_threshold: float
    min_fps: int

@dataclass
class TrackingConfig:
    """Configuration for on-device landmark inference tracking layer."""
    max_hands: int
    min_detection_confidence: float
    min_tracking_confidence: float

@dataclass
class GesturesConfig:
    """Configuration for gesture recognition geometry thresholds."""
    pinch_click_threshold: float
    drag_dwell_frames: int
    scroll_speed_scale: float
    palm_open_spread_threshold: float

@dataclass
class ActionsConfig:
    """Configuration for OS input actions simulation."""
    cursor_smoothing_factor: float
    click_cooldown_ms: int

@dataclass
class CalibrationConfig:
    """Configuration for screen coordinate calibration."""
    x_min: float
    x_max: float
    y_min: float
    y_max: float
    screen_width: int
    screen_height: int

@dataclass
class AirTouchConfig:
    """Master configuration for the AirTouch application."""
    capture: CaptureConfig
    tracking: TrackingConfig
    gestures: GesturesConfig
    actions: ActionsConfig
    calibration: CalibrationConfig

def load_config(config_path: str) -> AirTouchConfig:
    """Loads a YAML configuration file and parses it into typed dataclasses.
    
    Args:
        config_path: The filesystem path to the YAML configuration file.
        
    Returns:
        An AirTouchConfig object containing validated config sub-objects.
        
    Raises:
        FileNotFoundError: If the config path does not exist.
        ValueError: If the configuration structure is invalid.
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found at: {config_path}")
        
    with open(config_path, "r") as f:
        try:
            data = yaml.safe_load(f) or {}
        except yaml.YAMLError as e:
            raise ValueError(f"Failed to parse YAML file: {e}")
            
    # Extract sections with defaults for resilience
    cap_data = data.get("capture", {})
    track_data = data.get("tracking", {})
    gest_data = data.get("gestures", {})
    act_data = data.get("actions", {})
    cal_data = data.get("calibration", {})
    
    # Cast resolution list to tuple
    res = cap_data.get("resolution", [640, 480])
    resolution_tuple = (int(res[0]), int(res[1]))
    
    capture = CaptureConfig(
        device_index=int(cap_data.get("device_index", 0)),
        resolution=resolution_tuple,
        target_fps=int(cap_data.get("target_fps", 30)),
        adaptive_fps=bool(cap_data.get("adaptive_fps", True)),
        cpu_throttle_threshold=float(cap_data.get("cpu_throttle_threshold", 80.0)),
        min_fps=int(cap_data.get("min_fps", 10))
    )
    
    tracking = TrackingConfig(
        max_hands=int(track_data.get("max_hands", 2)),
        min_detection_confidence=float(track_data.get("min_detection_confidence", 0.7)),
        min_tracking_confidence=float(track_data.get("min_tracking_confidence", 0.6))
    )
    
    gestures = GesturesConfig(
        pinch_click_threshold=float(gest_data.get("pinch_click_threshold", 0.05)),
        drag_dwell_frames=int(gest_data.get("drag_dwell_frames", 8)),
        scroll_speed_scale=float(gest_data.get("scroll_speed_scale", 3.0)),
        palm_open_spread_threshold=float(gest_data.get("palm_open_spread_threshold", 0.12))
    )
    
    actions = ActionsConfig(
        cursor_smoothing_factor=float(act_data.get("cursor_smoothing_factor", 0.4)),
        click_cooldown_ms=int(act_data.get("click_cooldown_ms", 300))
    )
    
    calibration = CalibrationConfig(
        x_min=float(cal_data.get("x_min", 0.15)),
        x_max=float(cal_data.get("x_max", 0.85)),
        y_min=float(cal_data.get("y_min", 0.15)),
        y_max=float(cal_data.get("y_max", 0.85)),
        screen_width=int(cal_data.get("screen_width", 1920)),
        screen_height=int(cal_data.get("screen_height", 1080))
    )
    
    return AirTouchConfig(
        capture=capture,
        tracking=tracking,
        gestures=gestures,
        actions=actions,
        calibration=calibration
    )

def save_config(config: AirTouchConfig, config_path: str) -> None:
    """Saves an AirTouchConfig instance back into a YAML file."""
    data = {
        "capture": {
            "device_index": config.capture.device_index,
            "resolution": list(config.capture.resolution),
            "target_fps": config.capture.target_fps,
            "adaptive_fps": config.capture.adaptive_fps,
            "cpu_throttle_threshold": config.capture.cpu_throttle_threshold,
            "min_fps": config.capture.min_fps,
        },
        "tracking": {
            "max_hands": config.tracking.max_hands,
            "min_detection_confidence": config.tracking.min_detection_confidence,
            "min_tracking_confidence": config.tracking.min_tracking_confidence,
        },
        "gestures": {
            "pinch_click_threshold": config.gestures.pinch_click_threshold,
            "drag_dwell_frames": config.gestures.drag_dwell_frames,
            "scroll_speed_scale": config.gestures.scroll_speed_scale,
            "palm_open_spread_threshold": config.gestures.palm_open_spread_threshold,
        },
        "actions": {
            "cursor_smoothing_factor": config.actions.cursor_smoothing_factor,
            "click_cooldown_ms": config.actions.click_cooldown_ms,
        },
        "calibration": {
            "x_min": config.calibration.x_min,
            "x_max": config.calibration.x_max,
            "y_min": config.calibration.y_min,
            "y_max": config.calibration.y_max,
            "screen_width": config.calibration.screen_width,
            "screen_height": config.calibration.screen_height,
        }
    }
    with open(config_path, "w") as f:
        yaml.dump(data, f, default_flow_style=False)
