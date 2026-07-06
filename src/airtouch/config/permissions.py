import sys
import ctypes
import cv2
import logging
from typing import Tuple

logger = logging.getLogger("AirTouchPermissions")

def is_accessibility_granted() -> bool:
    """Checks if macOS Accessibility (Process Trust) permission is granted.
    
    Uses ctypes to dynamically access Apple ApplicationServices natively
    without requiring external pyobjc bindings, returning True on Windows/Linux.
    
    Returns:
        True if process is trusted (or non-macOS), False otherwise.
    """
    if sys.platform != "darwin":
        return True
        
    try:
        # Load ApplicationServices framework dynamically
        app_services = ctypes.CDLL(
            "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices"
        )
        # AXIsProcessTrusted returns a boolean (1 or 0)
        return bool(app_services.AXIsProcessTrusted())
    except Exception as e:
        logger.error(f"Error checking accessibility trust state: {e}")
        return False

import threading
import os

def check_camera_permission(device_index: int = 0) -> bool:
    """Checks if Camera permission is granted by attempting to open and read a frame.
    
    Args:
        device_index: The camera index to check.
        
    Returns:
        True if camera is accessible, False if blocked or not found.
    """
    is_main = threading.current_thread() == threading.main_thread()
    old_skip = os.environ.get("OPENCV_AVFOUNDATION_SKIP_AUTH")
    
    if not is_main:
        os.environ["OPENCV_AVFOUNDATION_SKIP_AUTH"] = "1"
        
    try:
        cap = cv2.VideoCapture(device_index)
        if not cap.isOpened():
            cap.release()
            return False
            
        ret, frame = cap.read()
        cap.release()
        return ret
    finally:
        if not is_main:
            if old_skip is not None:
                os.environ["OPENCV_AVFOUNDATION_SKIP_AUTH"] = old_skip
            else:
                os.environ.pop("OPENCV_AVFOUNDATION_SKIP_AUTH", None)

def run_permissions_checks(device_index: int = 0) -> Tuple[bool, bool]:
    """Runs both camera and accessibility checks.
    
    Args:
        device_index: The camera index to check.
        
    Returns:
        A tuple of (accessibility_granted, camera_accessible).
    """
    acc = is_accessibility_granted()
    cam = check_camera_permission(device_index)
    return acc, cam
