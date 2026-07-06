import time
import os
import yaml
import cv2
import numpy as np
import logging
from typing import Tuple, List, Optional, Dict, Any
import pyautogui

from airtouch.config.loader import load_config
from airtouch.capture.camera import Camera
from airtouch.tracking.hand_tracker import HandTracker, HandLandmarks

logger = logging.getLogger("AirTouchCalibration")

class Calibrator:
    """Manages the guided calibration process and coordinate mapping."""
    
    def __init__(self, config_path: str = "config/calibration.yaml") -> None:
        self.config_path: str = config_path
        self.x_min: float = 0.30
        self.x_max: float = 0.70
        self.y_min: float = 0.35
        self.y_max: float = 0.65
        
        # Get total virtual screen dimensions (supports multi-monitor setups)
        width, height = pyautogui.size()
        self.screen_width: int = width
        self.screen_height: int = height
        
        self.load_calibration()
 
    def load_calibration(self) -> None:
        """Loads calibration bounds from YAML file if it exists."""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r") as f:
                    data = yaml.safe_load(f) or {}
                    cal = data.get("calibration", {})
                    self.x_min = float(cal.get("x_min", 0.30))
                    self.x_max = float(cal.get("x_max", 0.70))
                    self.y_min = float(cal.get("y_min", 0.35))
                    self.y_max = float(cal.get("y_max", 0.65))
                    self.screen_width = int(cal.get("screen_width", self.screen_width))
                    self.screen_height = int(cal.get("screen_height", self.screen_height))
                
                # Self-heal inverted/narrow boundaries once during loading
                if self.x_max <= self.x_min + 0.05:
                    logger.warning("Inverted or narrow X calibration bounds detected. Falling back to defaults [0.30 - 0.70].")
                    self.x_min = 0.30
                    self.x_max = 0.70
                if self.y_max <= self.y_min + 0.05:
                    logger.warning("Inverted or narrow Y calibration bounds detected. Falling back to defaults [0.35 - 0.65].")
                    self.y_min = 0.35
                    self.y_max = 0.65
                    
                logger.info(f"Loaded calibration bounds: X [{self.x_min:.2f} - {self.x_max:.2f}], Y [{self.y_min:.2f} - {self.y_max:.2f}]")
            except Exception as e:
                logger.warning(f"Failed to load calibration file: {e}. Using defaults.")

    def save_calibration(self) -> None:
        """Saves current calibration bounds to YAML file."""
        data = {
            "calibration": {
                "x_min": float(self.x_min),
                "x_max": float(self.x_max),
                "y_min": float(self.y_min),
                "y_max": float(self.y_max),
                "screen_width": int(self.screen_width),
                "screen_height": int(self.screen_height)
            }
        }
        try:
            # Create config directory if not present
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, "w") as f:
                yaml.dump(data, f, default_flow_style=False)
            logger.info(f"Saved calibration bounds to {self.config_path}")
        except Exception as e:
            logger.error(f"Failed to save calibration bounds: {e}")

    def map_coordinates(self, x: float, y: float) -> Tuple[int, int]:
        """Maps a normalized landmark coordinate to the screen pixel coordinates.
        
        Args:
            x: Normalized x coordinate (0.0 to 1.0).
            y: Normalized y coordinate (0.0 to 1.0).
            
        Returns:
            Mapped screen pixel coordinate tuple (x_pixel, y_pixel).
        """
        # Clamp inputs
        x_clamped = max(self.x_min, min(x, self.x_max))
        y_clamped = max(self.y_min, min(y, self.y_max))
        
        x_range = self.x_max - self.x_min
        y_range = self.y_max - self.y_min
        
        # Calculate relative ratio
        rel_x = (x_clamped - self.x_min) / x_range
        rel_y = (y_clamped - self.y_min) / y_range
        
        # Map to screen pixels
        screen_x = int(rel_x * self.screen_width)
        screen_y = int(rel_y * self.screen_height)
        
        return screen_x, screen_y

def run_guided_calibration(app_config_path: str = "config/default.yaml") -> None:
    """Executes a 15-second guided calibration flow using OpenCV window overlay."""
    logger.info("Starting Guided Calibration Flow...")
    
    app_config = load_config(app_config_path)
    camera = Camera(app_config.capture)
    tracker = HandTracker(app_config.tracking)
    
    if not camera.open():
        logger.error("Failed to open camera for calibration.")
        return
        
    stages = [
        "TOP-LEFT",
        "TOP-RIGHT",
        "BOTTOM-RIGHT",
        "BOTTOM-LEFT"
    ]
    
    stage_coords: List[List[Tuple[float, float]]] = [[] for _ in range(4)]
    current_stage_idx = 0
    frames_per_stage = 45  # Capture 45 frames (approx 1.5 seconds) per corner
    
    cv2.namedWindow("Guided Calibration", cv2.WINDOW_NORMAL)
    
    try:
        while current_stage_idx < 4:
            success, frame = camera.read()
            if not success or frame is None:
                continue
                
            frame = cv2.flip(frame, 1)
            h, w, _ = frame.shape
            
            stage_name = stages[current_stage_idx]
            collected = len(stage_coords[current_stage_idx])
            progress = int((collected / frames_per_stage) * 100)
            
            # Text overlay instructions
            cv2.putText(
                frame, 
                "AIRTOUCH GUIDED CALIBRATION", 
                (20, 40), 
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.7, 
                (255, 255, 0), 
                2
            )
            cv2.putText(
                frame, 
                f"Move index finger to: {stage_name}", 
                (20, 80), 
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.6, 
                (0, 255, 255), 
                2
            )
            cv2.putText(
                frame, 
                f"Progress: {progress}% (Keep Hand Still)", 
                (20, 120), 
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.5, 
                (255, 255, 255), 
                1
            )
            
            # Run hand tracking
            hands = tracker.process_frame(frame)
            if not hands:
                cv2.putText(
                    frame, 
                    "WARNING: No hand detected in frame!", 
                    (20, 160), 
                    cv2.FONT_HERSHEY_SIMPLEX, 
                    0.5, 
                    (0, 0, 255), 
                    1
                )
            else:
                # Capture index finger tip (landmark 8)
                index_tip = hands[0].landmarks[8]
                stage_coords[current_stage_idx].append((index_tip.x, index_tip.y))
                
                # Draw tracker spot on frame
                pt = (int(index_tip.x * w), int(index_tip.y * h))
                cv2.circle(frame, pt, 10, (0, 255, 0), -1)
                
                if len(stage_coords[current_stage_idx]) >= frames_per_stage:
                    logger.info(f"Finished capturing coordinates for {stage_name}")
                    current_stage_idx += 1
                    time.sleep(1.0)  # Pause to let user adjust position
            
            cv2.imshow("Guided Calibration", frame)
            
            if cv2.waitKey(1) & 0xFF == 27:  # ESC to cancel
                logger.info("Calibration cancelled by user.")
                break
                
    finally:
        camera.release()
        tracker.close()
        cv2.destroyAllWindows()
        
    if current_stage_idx == 4:
        # Calculate bounds from averaged coordinates
        averages = []
        for stage_list in stage_coords:
            avg_x = sum([c[0] for c in stage_list]) / len(stage_list)
            avg_y = sum([c[1] for c in stage_list]) / len(stage_list)
            averages.append((avg_x, avg_y))
            
        # Top-Left, Top-Right, Bottom-Right, Bottom-Left
        tl, tr, br, bl = averages
        
        x_min = (tl[0] + bl[0]) / 2.0
        x_max = (tr[0] + br[0]) / 2.0
        y_min = (tl[1] + tr[1]) / 2.0
        y_max = (bl[1] + br[1]) / 2.0
        
        calibrator = Calibrator()
        calibrator.x_min = float(np.clip(x_min, 0.0, 1.0))
        calibrator.x_max = float(np.clip(x_max, 0.0, 1.0))
        calibrator.y_min = float(np.clip(y_min, 0.0, 1.0))
        calibrator.y_max = float(np.clip(y_max, 0.0, 1.0))
        calibrator.save_calibration()
        logger.info("Calibration completed successfully!")

if __name__ == "__main__":
    run_guided_calibration()
