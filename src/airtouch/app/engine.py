import time
import logging
import threading
import uuid
import collections
import cv2
from typing import Optional, Tuple

from airtouch.config.loader import load_config, AirTouchConfig
from airtouch.config.calibration import Calibrator
from airtouch.capture.camera import Camera
from airtouch.tracking.hand_tracker import HandTracker
from airtouch.gestures.recognizer import GestureRecognizer, GestureType, GestureEvent
from airtouch.gestures.state import GestureStateMachine
from airtouch.gestures.smoothing import OneEuroFilter
from airtouch.actions.pyautogui_backend import PyAutoGUIBackend
from airtouch.actions.controller import ActionController
from airtouch.app.privacy_ledger import PrivacyLedger
from airtouch.app.websocket_server import GestureWebSocketServer

from airtouch.gestures.dwell import DwellTracker
from airtouch.gestures.fatigue import FatigueTracker
from airtouch.gestures.macros import MacroManager

logger = logging.getLogger("AirTouchEngine")

class AirTouchEngine:
    """Core running pipeline connecting cv capture, trackers, classifiers, and output controllers."""
    
    def __init__(self, config_path: str = "config/default.yaml") -> None:
        self.config_path: str = config_path
        self.config: AirTouchConfig = load_config(config_path)
        
        # Privacy ledger instance
        self.privacy_ledger: PrivacyLedger = PrivacyLedger()
        
        # Dwell click tracker
        self.dwell_tracker: DwellTracker = DwellTracker()
        
        # Fatigue tracker
        self.fatigue_tracker: FatigueTracker = FatigueTracker()
        
        # Macro recorder manager and trajectory buffer
        self.macro_manager: MacroManager = MacroManager()
        self.macro_rolling_buffer = collections.deque(maxlen=40)
        
        # Local Event Stream WebSocket server
        self.ws_server: GestureWebSocketServer = GestureWebSocketServer()
        
        # Pipeline modules
        self.camera: Camera = Camera(self.config.capture)
        self.tracker: HandTracker = HandTracker(self.config.tracking)
        self.recognizer: GestureRecognizer = GestureRecognizer()
        
        # Stability and filter modules
        gest_state_cfg = self.recognizer.config_data.get("state_machine", {})
        stability_frames = int(gest_state_cfg.get("stability_frames", 4))
        click_debounce_ms = int(gest_state_cfg.get("click_debounce_ms", 300))
        
        self.state_machine: GestureStateMachine = GestureStateMachine(
            stability_frames=stability_frames,
            click_debounce_ms=click_debounce_ms
        )
        
        smoothing_cfg = self.recognizer.config_data.get("smoothing", {}).get("one_euro", {})
        min_cutoff = float(smoothing_cfg.get("min_cutoff", 1.0))
        beta = float(smoothing_cfg.get("beta", 0.01))
        d_cutoff = float(smoothing_cfg.get("d_cutoff", 1.0))
        
        self.cursor_filter: OneEuroFilter = OneEuroFilter(
            min_cutoff=min_cutoff,
            beta=beta,
            d_cutoff=d_cutoff
        )
        
        # Calibration bounds mapper
        self.calibrator: Calibrator = Calibrator()
        
        # Output action controller
        self.backend: PyAutoGUIBackend = PyAutoGUIBackend()
        self.controller: ActionController = ActionController(self.backend)
        
        # Runtime states
        self.is_running: bool = False
        self._is_paused: bool = False
        self.thread: Optional[threading.Thread] = None
        
        # Active session ledger trackers
        self.active_session_id: Optional[str] = None
        self.active_interval_start: Optional[float] = None
        
        # Profile context configuration
        self.app_mappings_path: str = "config/profiles/app_mappings.yaml"
        self.profiles_dir: str = "config/profiles"
        self.active_profile_name: str = "default"
        self.app_mappings: dict = {}
        
        # Load app mappings and initial default profile
        self._load_app_mappings()
        self._load_profile("default")
        
        # Dynamic telemetry
        self.current_gesture: GestureType = GestureType.NONE
        self.actual_fps: float = 0.0

    @property
    def is_paused(self) -> bool:
        """Gets active pause state."""
        return self._is_paused

    @is_paused.setter
    def is_paused(self, val: bool) -> None:
        """Sets pause state and logs active intervals to the ledger."""
        if self._is_paused != val:
            self._is_paused = val
            if val:
                self.dwell_tracker.reset()
                self.fatigue_tracker.reset()
                self.macro_rolling_buffer.clear()
            if self.is_running:
                if val:
                    self._stop_active_interval()
                else:
                    self._start_active_interval()

    def _start_active_interval(self) -> None:
        """Starts a tracking-active interval session and logs start."""
        if self.active_interval_start is None:
            self.active_session_id = str(uuid.uuid4())
            self.active_interval_start = time.time()
            self.privacy_ledger.log_session_start(self.active_session_id)

    def _stop_active_interval(self) -> None:
        """Ends the current tracking-active interval and records duration."""
        if self.active_interval_start is not None:
            duration = time.time() - self.active_interval_start
            self.privacy_ledger.log_session_end(self.active_session_id, duration)
            self.active_interval_start = None
            self.active_session_id = None
    def _load_app_mappings(self) -> None:
        """Loads mappings between foreground process names and gesture profiles."""
        import os
        if os.path.exists(self.app_mappings_path):
            try:
                import yaml
                with open(self.app_mappings_path, "r") as f:
                    data = yaml.safe_load(f) or {}
                    self.app_mappings = data.get("app_mappings", {})
            except Exception as e:
                logger.error(f"Failed to load app mappings: {e}")
        else:
            self.app_mappings = {}

    def _load_profile(self, profile_name: str) -> None:
        """Loads gesture profile bindings and applies them to controller."""
        import os
        profile_path = os.path.join(self.profiles_dir, f"{profile_name}.yaml")
        if os.path.exists(profile_path):
            try:
                import yaml
                with open(profile_path, "r") as f:
                    data = yaml.safe_load(f) or {}
                    bindings = data.get("bindings", {})
                    self.controller.update_bindings(bindings)
                    self.active_profile_name = profile_name
            except Exception as e:
                logger.error(f"Failed to load profile '{profile_name}': {e}")
        else:
            self.controller.bindings = self.controller.DEFAULT_BINDINGS.copy()
            self.active_profile_name = "default"

    def _check_foreground_app(self) -> None:
        """Queries active app and switches profile if registered in mappings."""
        from airtouch.config.context import get_foreground_app
        current_app = get_foreground_app()
        if not current_app:
            return
            
        # Match process name
        target_profile = self.app_mappings.get(current_app)
        if target_profile:
            if self.active_profile_name != target_profile:
                logger.info(f"Context Change: Switching to profile '{target_profile}' for app '{current_app}'")
                self._load_profile(target_profile)
        else:
            if self.active_profile_name != "default":
                logger.info(f"Context Change: App '{current_app}' not mapped, reverting to 'default' profile.")
                self._load_profile("default")
    def start(self) -> None:
        """Starts the engine pipeline running loop in a background thread."""
        if self.is_running:
            return
            
        self.is_running = True
        
        # Log session start if not paused initially
        if not self._is_paused:
            self._start_active_interval()
            
        # Start local event stream websocket server
        self.ws_server.start()
            
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        logger.info("AirTouchEngine background thread started.")

    def stop(self) -> None:
        """Stops the engine and releases camera resources."""
        self.is_running = False
        self._stop_active_interval()
        self.ws_server.stop()
        if self.thread is not None:
            self.thread.join(timeout=2.0)
            self.thread = None
        self.camera.release()
        self.tracker.close()
        logger.info("AirTouchEngine stopped.")

    def reload_config(self) -> None:
        """Reloads configuration values dynamically at runtime."""
        logger.info("Reloading configuration parameters...")
        self.config = load_config(self.config_path)
        # Update settings on running components
        self.camera.target_fps = self.config.capture.target_fps
        self.camera.resolution = self.config.capture.resolution
        self.camera.cpu_throttle_threshold = self.config.capture.cpu_throttle_threshold
        self.camera.min_fps = self.config.capture.min_fps
        
        self.tracker.max_hands = self.config.tracking.max_hands
        self.tracker.min_detection_confidence = self.config.tracking.min_detection_confidence
        self.tracker.min_tracking_confidence = self.config.tracking.min_tracking_confidence
        
        self.recognizer._load_config()
        self.calibrator.load_calibration()

    def _run_loop(self) -> None:
        """Internal execution loop processing camera frames."""
        if not self.camera.open():
            logger.error("Failed to open camera. Reconnection will be handled automatically.")
            
        prev_time = time.time()
        last_app_check_time = 0.0
        
        while self.is_running:
            success, frame = self.camera.read()
            
            now = time.time()
            # Check context-aware profile updates
            if now - last_app_check_time > 2.0:
                last_app_check_time = now
                self._check_foreground_app()
                
            dt = now - prev_time
            prev_time = now
            if dt > 0:
                self.actual_fps = 0.9 * self.actual_fps + 0.1 * (1.0 / dt)

            if not success or frame is None:
                continue
                
            # Flip frame horizontally to act like a natural mirror
            frame = cv2.flip(frame, 1)
                
            # Perform hand landmarks detection
            hands_list = self.tracker.process_frame(frame)
            
            if not hands_list:
                self.dwell_tracker.reset()
                self.fatigue_tracker.reset()
                self.macro_rolling_buffer.clear()
                # If no hands are tracked, feed GestureType.NONE to state machine
                dummy_event = GestureEvent(GestureType.NONE, 0.0, "Right")
                stable_gesture = self.state_machine.update(dummy_event)
                self.current_gesture = stable_gesture
                
                # Execute NONE event to clear drag states if active
                if not self.is_paused:
                    self.controller.handle_gesture(stable_gesture, None)
                continue
                
            # Focus on the first detected hand for cursor movement
            hand = hands_list[0]
            
            # 1. Gesture recognition
            raw_event = self.recognizer.recognize(hand, now)
            
            # 2. State transition machine
            stable_gesture = self.state_machine.update(raw_event)
            self.current_gesture = stable_gesture
            
            # 3. Handle PALM_OPEN_HOLD pause toggle safeguard
            if stable_gesture == GestureType.PALM_OPEN_HOLD:
                self.is_paused = not self.is_paused
                logger.info(f"Pause safeguard state toggled: is_paused={self.is_paused}")
                # Reset filters to prevent jumps when resuming
                self.cursor_filter.reset()
                time.sleep(0.5)  # Short pause to prevent instant double trigger
                continue
                
            # 4. If paused, skip executing system level cursor actions
            if self.is_paused:
                continue
                
            # 5. Extract cursor coordinates and apply One-Euro smoothing filter
            screen_pixel_coords: Optional[Tuple[int, int]] = None
            raw_y = None
            
            if raw_event.cursor_pos is not None:
                rx, ry = raw_event.cursor_pos
                raw_y = ry
                
                # Calculate index tip coordinates relative to wrist for position-invariance
                index_tip = hand.landmarks[8]
                wrist = hand.landmarks[0]
                rel_x = index_tip.x - wrist.x
                rel_y = index_tip.y - wrist.y
                rel_z = index_tip.z - wrist.z
                
                # Check macro recorder/matcher
                if self.macro_manager.recording_name is not None:
                    # Append coordinates to active template recording
                    self.macro_manager.update_recording(rel_x, rel_y, rel_z)
                else:
                    self.macro_rolling_buffer.append((rel_x, rel_y, rel_z))
                    # Perform DTW trajectory matching
                    match_res = self.macro_manager.match_trajectory(list(self.macro_rolling_buffer))
                    if match_res is not None:
                        mac_name, act_type, act_val = match_res
                        if not self.is_paused:
                            if act_type == "key":
                                self.backend.press_key(act_val)
                            elif act_type == "cmd":
                                self.backend.execute_command(act_val)
                        self.macro_rolling_buffer.clear()
                
                # Check fatigue scaling variance
                fatigue_ratio = self.fatigue_tracker.update(rx, ry)
                if fatigue_ratio is not None:
                    # Increase smoothing strength: lower min_cutoff
                    default_cutoff = float(self.recognizer.thresholds.get("smoothing", {}).get("one_euro", {}).get("min_cutoff", 1.0))
                    self.cursor_filter.min_cutoff = default_cutoff / min(3.0, fatigue_ratio)
                    
                    # Reduce gesture-amplitude required: increase pinch distance, lower point extension
                    default_pinch = float(self.recognizer.thresholds.get("pinch_click", 0.05))
                    self.recognizer.pinch_click = default_pinch * min(1.5, fatigue_ratio)
                    
                    default_point = float(self.recognizer.thresholds.get("point_extension", 0.8))
                    self.recognizer.point_extension = default_point / min(1.3, fatigue_ratio)
                else:
                    # Restore default parameters
                    self.cursor_filter.min_cutoff = float(self.recognizer.thresholds.get("smoothing", {}).get("one_euro", {}).get("min_cutoff", 1.0))
                    self.recognizer.pinch_click = float(self.recognizer.thresholds.get("pinch_click", 0.05))
                    self.recognizer.point_extension = float(self.recognizer.thresholds.get("point_extension", 0.8))
                
                # Apply low-pass smoothing
                smoothed_x, smoothed_y = self.cursor_filter.filter(now, (rx, ry))
                # Map to display monitor bounds
                screen_pixel_coords = self.calibrator.map_coordinates(smoothed_x, smoothed_y)
                
                # Check dwell click trigger (runs concurrently with standard pinch click)
                if not self.is_paused and screen_pixel_coords is not None:
                    cx, cy = screen_pixel_coords
                    if self.dwell_tracker.update(cx, cy):
                        logger.info("Dwell Click Triggered.")
                        self.backend.click("left")
            else:
                self.dwell_tracker.reset()
                self.fatigue_tracker.reset()
                
            # 6. Execute mapped OS action
            self.controller.handle_gesture(
                stable_gesture, 
                screen_pixel_coords, 
                raw_y=raw_y,
                scroll_speed_scale=self.config.gestures.scroll_speed_scale
            )
            
            # 7. Broadcast gesture to local WebSocket subscribers
            self.ws_server.broadcast_gesture(stable_gesture.name, now, screen_pixel_coords)
            
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    engine = AirTouchEngine()
    engine.start()
    try:
        while True:
            time.sleep(1.0)
            print(f"FPS: {engine.actual_fps:.1f} | Active Gesture: {engine.current_gesture}")
    except KeyboardInterrupt:
        engine.stop()
