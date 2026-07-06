import time
import logging
from typing import Tuple, Optional, Any
import cv2
import numpy as np
import psutil

from airtouch.config.loader import CaptureConfig

logger = logging.getLogger("AirTouchCamera")

class Camera:
    """Manages OpenCV VideoCapture, error handling/reconnection, and CPU-load-based FPS adaptation."""
    
    def __init__(self, config: CaptureConfig) -> None:
        """Initializes camera properties from the provided CaptureConfig."""
        self.device_index: int = config.device_index
        self.resolution: Tuple[int, int] = config.resolution
        self.target_fps: int = config.target_fps
        self.adaptive_fps: bool = config.adaptive_fps
        self.cpu_throttle_threshold: float = config.cpu_throttle_threshold
        self.min_fps: int = config.min_fps
        
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_connected: bool = False
        
        # Timing and state properties
        self.current_target_fps: float = float(self.target_fps)
        self.last_frame_time: float = 0.0
        self.last_reconnect_time: float = 0.0
        self.reconnect_cooldown_sec: float = 2.0
        self.frame_count: int = 0
        self.cpu_check_frame_interval: int = 30  # Check CPU load every 30 frames
        
        # Initialize psutil cpu tracking
        psutil.cpu_percent(interval=None)

    def open(self) -> bool:
        """Attempts to open the camera device and set configuration properties.
        
        Returns:
            True if successfully opened, False otherwise.
        """
        if self.cap is not None:
            self.release()
            
        logger.info(f"Opening camera {self.device_index} at resolution {self.resolution}")
        self.cap = cv2.VideoCapture(self.device_index)
        
        if not self.cap.isOpened():
            logger.error(f"Could not open camera device at index {self.device_index}.")
            self.is_connected = False
            self.cap = None
            return False
            
        # Set resolution
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
        
        # Verify resolution set (some cameras default to other resolutions)
        actual_w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        logger.info(f"Camera opened. Actual resolution set: {actual_w}x{actual_h}")
        
        self.is_connected = True
        self.last_frame_time = time.time()
        return True

    def _adapt_frame_rate(self) -> None:
        """Checks current system CPU load and adjusts the target FPS accordingly."""
        if not self.adaptive_fps:
            self.current_target_fps = float(self.target_fps)
            return

        self.frame_count += 1
        if self.frame_count % self.cpu_check_frame_interval == 0:
            cpu_load = psutil.cpu_percent(interval=None)
            if cpu_load > self.cpu_throttle_threshold:
                if self.current_target_fps != self.min_fps:
                    logger.warning(
                        f"System CPU load high ({cpu_load}%). Throttling target FPS down to {self.min_fps}"
                    )
                    self.current_target_fps = float(self.min_fps)
            else:
                if self.current_target_fps != self.target_fps:
                    logger.info(
                        f"System CPU load normalized ({cpu_load}%). Restoring target FPS to {self.target_fps}"
                    )
                    self.current_target_fps = float(self.target_fps)

    def _attempt_reconnect(self) -> bool:
        """Tries to reconnect to the camera after a disconnection."""
        now = time.time()
        if now - self.last_reconnect_time < self.reconnect_cooldown_sec:
            return False
            
        self.last_reconnect_time = now
        logger.info("Attempting to reconnect to camera...")
        return self.open()

    def read(self) -> Tuple[bool, Optional[np.ndarray]]:
        """Reads a frame from the camera, enforcing target frame timing and handling disconnections.
        
        Returns:
            A tuple of (success, frame). If disconnected, returns (False, None).
        """
        # 1. Handle disconnection and reconnection attempts
        if not self.is_connected or self.cap is None:
            self._attempt_reconnect()
            # Enforce some delay so we don't spin during disconnection
            time.sleep(0.1)
            return False, None
            
        # 2. Adapt target FPS based on CPU load
        self._adapt_frame_rate()
        
        # 3. Enforce target frame rate timing delay
        now = time.time()
        elapsed = now - self.last_frame_time
        target_delay = 1.0 / self.current_target_fps
        sleep_time = target_delay - elapsed
        if sleep_time > 0:
            time.sleep(sleep_time)
            
        self.last_frame_time = time.time()

        # 4. Read the frame
        ret, frame = self.cap.read()
        if not ret or frame is None:
            logger.error("Camera read failed. Entering disconnection state.")
            self.is_connected = False
            self.release()
            return False, None
            
        return True, frame

    def release(self) -> None:
        """Safely releases the camera and resets state."""
        if self.cap is not None:
            logger.info("Releasing camera capture resources.")
            self.cap.release()
            self.cap = None
        self.is_connected = False
