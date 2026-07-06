import cv2
import logging
from typing import Tuple, Optional

logger = logging.getLogger("AirTouchCamera")

class CameraCapture:
    def __init__(self, device_index: int = 0, resolution: Tuple[int, int] = (640, 480)):
        self.device_index = device_index
        self.resolution = resolution
        self.cap: Optional[cv2.VideoCapture] = None
        self.fps_limit = 30
        self.is_shutter_closed = False

    def open(self) -> bool:
        """Opens the camera device using OpenCV."""
        logger.info(f"Opening camera index {self.device_index} with resolution {self.resolution}")
        self.cap = cv2.VideoCapture(self.device_index)
        if not self.cap.isOpened():
            logger.error("Failed to open camera.")
            return False
        
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
        return True

    def read_frame(self):
        """Reads a single frame. Checks for physical shutter closure (e.g. completely black frame)."""
        if self.cap is None:
            return False, None

        ret, frame = self.cap.read()
        if not ret:
            logger.warning("Failed to grab frame.")
            return False, None

        # Check for physical shutter (black frame check)
        # Average pixel intensity below threshold triggers shutter mode
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        mean_intensity = gray.mean()
        if mean_intensity < 2.0:  # arbitrary threshold for pitch-black frames
            if not self.is_shutter_closed:
                logger.info("Physical camera shutter closure detected.")
                self.is_shutter_closed = True
        else:
            if self.is_shutter_closed:
                logger.info("Camera shutter opened/active feed restored.")
                self.is_shutter_closed = False

        return ret, frame

    def release(self):
        """Closes the camera device."""
        if self.cap is not None:
            logger.info("Releasing camera capture resources.")
            self.cap.release()
            self.cap = None
