import time
import cv2
import numpy as np
import logging
import argparse
import sys

from airtouch.config.loader import load_config
from airtouch.capture.camera import Camera
from airtouch.tracking.hand_tracker import HandTracker, HandLandmarks
from airtouch.gestures.recognizer import GestureRecognizer, GestureType, GestureEvent
from airtouch.gestures.state import GestureStateMachine
from airtouch.gestures.smoothing import OneEuroFilter
from airtouch.config.calibration import Calibrator

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("AirTouchDebugView")

# Joint connection structure for skeleton drawing
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),      # Thumb
    (0, 5), (5, 6), (6, 7), (7, 8),      # Index
    (0, 9), (9, 10), (10, 11), (11, 12),  # Middle
    (0, 13), (13, 14), (14, 15), (15, 16),# Ring
    (0, 17), (17, 18), (18, 19), (19, 20),# Pinky
    (5, 9), (9, 13), (13, 17)            # Knuckle links
]

def draw_landmarks(frame: np.ndarray, hands: list[HandLandmarks]) -> None:
    """Draws skeleton joints and lines on top of the image frame."""
    h, w, _ = frame.shape
    
    for hand in hands:
        # Draw connections
        for start_idx, end_idx in HAND_CONNECTIONS:
            pt1_lm = hand.landmarks[start_idx]
            pt2_lm = hand.landmarks[end_idx]
            
            pt1 = (int(pt1_lm.x * w), int(pt1_lm.y * h))
            pt2 = (int(pt2_lm.x * w), int(pt2_lm.y * h))
            
            # Draw line (Cyan for right hand, Magenta for left hand)
            color = (255, 255, 0) if hand.handedness == "Right" else (255, 0, 255)
            cv2.line(frame, pt1, pt2, color, 2)
            
        # Draw joints
        for i, lm in enumerate(hand.landmarks):
            pt = (int(lm.x * w), int(lm.y * h))
            # Draw circles (Red for joints, Yellow for fingertips)
            color = (0, 255, 255) if i in [4, 8, 12, 16, 20] else (0, 0, 255)
            cv2.circle(frame, pt, 5, color, -1)

def run_debug_view(config_path: str) -> None:
    """Orchestrates the debug pipeline visualization loop."""
    logger.info(f"Loading configuration from {config_path}")
    try:
        config = load_config(config_path)
    except Exception as e:
        logger.error(f"Error loading configuration: {e}")
        sys.exit(1)

    camera = Camera(config.capture)
    tracker = HandTracker(config.tracking)
    recognizer = GestureRecognizer()
    
    # State stability filter
    state_machine = GestureStateMachine(stability_frames=3, click_debounce_ms=300)
    
    # Smoothing filter
    cursor_filter = OneEuroFilter(min_cutoff=1.0, beta=0.01, d_cutoff=1.0)
    
    # Calibrator mapper
    calibrator = Calibrator()

    if not camera.open():
        logger.error("Initial camera open failed. Reconnection loop active.")

    prev_time = time.time()
    fps = 0.0
    is_paused = False
    
    cv2.namedWindow("AirTouch Pipeline Debug View", cv2.WINDOW_NORMAL)

    try:
        while True:
            success, frame = camera.read()
            
            # Calculate actual frame delta and FPS
            current_time = time.time()
            delta = current_time - prev_time
            prev_time = current_time
            if delta > 0:
                fps = 0.9 * fps + 0.1 * (1.0 / delta)

            if not success or frame is None:
                # If disconnected, construct placeholder frame
                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(
                    frame, 
                    "CAMERA DISCONNECTED - RECONNECTING...", 
                    (50, 240), 
                    cv2.FONT_HERSHEY_SIMPLEX, 
                    0.6, 
                    (0, 0, 255), 
                    2
                )
            else:
                # Flip frame horizontally to act like mirror
                frame = cv2.flip(frame, 1)
                
                # Perform hand tracking inference
                hands = tracker.process_frame(frame)
                
                active_gesture = GestureType.NONE
                screen_pixel_coords = None
                
                if hands:
                    # Draw skeleton overlays
                    draw_landmarks(frame, hands)
                    
                    # Recognise raw candidate gesture
                    raw_event = recognizer.recognize(hands[0], current_time)
                    
                    # Update state machine to get stable gesture
                    active_gesture = state_machine.update(raw_event)
                    
                    # Handle pause toggle safeguard
                    if active_gesture == GestureType.PALM_OPEN_HOLD:
                        is_paused = not is_paused
                        cursor_filter.reset()
                        time.sleep(0.5)
                        continue
                        
                    # Filter and map coordinates
                    if raw_event.cursor_pos is not None:
                        rx, ry = raw_event.cursor_pos
                        smoothed_x, smoothed_y = cursor_filter.filter(current_time, (rx, ry))
                        screen_pixel_coords = calibrator.map_coordinates(smoothed_x, smoothed_y)
                else:
                    # Feed NONE candidate to keep state stable
                    dummy_event = GestureEvent(GestureType.NONE, 0.0, "Right")
                    active_gesture = state_machine.update(dummy_event)
                
                # Render visual overlays
                cv2.putText(
                    frame, 
                    f"Actual FPS: {fps:.1f} | Target: {camera.current_target_fps:.1f}", 
                    (10, 30), 
                    cv2.FONT_HERSHEY_SIMPLEX, 
                    0.6, 
                    (0, 255, 0), 
                    2
                )
                
                # Overlay current stable gesture state
                color = (0, 0, 255) if is_paused else (255, 255, 0)
                gesture_text = f"ACTIVE GESTURE: {active_gesture.name}"
                if is_paused:
                    gesture_text += " [PAUSED]"
                    
                cv2.putText(
                    frame, 
                    gesture_text, 
                    (10, 60), 
                    cv2.FONT_HERSHEY_SIMPLEX, 
                    0.6, 
                    color, 
                    2
                )
                
                if screen_pixel_coords is not None and not is_paused:
                    cv2.putText(
                        frame, 
                        f"Mapped Screen Coordinates: {screen_pixel_coords}", 
                        (10, 90), 
                        cv2.FONT_HERSHEY_SIMPLEX, 
                        0.5, 
                        (255, 255, 255), 
                        1
                    )
                    
                if is_paused:
                    # Draw a large overlay watermark indicating paused state
                    overlay = frame.copy()
                    cv2.rectangle(overlay, (0, 0), (frame.shape[1], frame.shape[0]), (0, 0, 0), -1)
                    # Blend original frame with transparent overlay to darken slightly
                    cv2.addWeighted(overlay, 0.25, frame, 0.75, 0, frame)
                    
                    cv2.putText(
                        frame, 
                        "PAUSED Safeguard Active", 
                        (180, 240), 
                        cv2.FONT_HERSHEY_SIMPLEX, 
                        0.8, 
                        (0, 0, 255), 
                        3
                    )
            
            # Render window
            cv2.imshow("AirTouch Pipeline Debug View", frame)
            
            # Exit conditions
            key = cv2.waitKey(1) & 0xFF
            if key in [ord('q'), 27]:  # 'q' or ESC
                break
                
    except KeyboardInterrupt:
        logger.info("Debug view loop interrupted.")
    finally:
        camera.release()
        tracker.close()
        cv2.destroyAllWindows()
        logger.info("Debug view session ended.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AirTouch Pipeline Debug Window")
    parser.add_argument(
        "--config", 
        type=str, 
        default="config/default.yaml", 
        help="Path to default configuration file"
    )
    args = parser.parse_args()
    run_debug_view(args.config)
