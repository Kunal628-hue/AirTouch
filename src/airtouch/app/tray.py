import time
import threading
import sys
import os
import logging
from typing import Optional
import pystray
from pystray import MenuItem as item
from PIL import Image, ImageDraw
import webview

from airtouch.app.engine import AirTouchEngine
from airtouch.app.ui_server import HTML_CONTENT, SettingsAPI

class AirTouchTrayApp:
    """Manages the system tray menu-bar item, icon states, and WebView dashboard lifecycle."""
    
    def __init__(self, engine: AirTouchEngine) -> None:
        self.engine: AirTouchEngine = engine
        
        # State indicators
        self.green_icon: Image = self._create_circle_icon((0, 242, 254))  # Active (Cyan)
        self.grey_icon: Image = self._create_circle_icon((128, 128, 128)) # Paused (Grey)
        
        self.icon: Optional[pystray.Icon] = None
        self.webview_window: Optional[webview.Window] = None
        self.js_api: SettingsAPI = SettingsAPI(self.engine)
        self.is_tray_running: bool = False

    def _create_circle_icon(self, color_rgb: tuple) -> Image:
        """Generates a 64x64 solid circle icon in memory using PIL."""
        image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        # Draw soft glowing center circle
        draw.ellipse([8, 8, 56, 56], fill=color_rgb)
        return image

    def start(self) -> None:
        """Launches the tray application and starts the main engine."""
        self.engine.start()
        self.is_tray_running = True
        
        # Create and start pystray icon loop
        menu = (
            item("Show Settings", self.show_settings, default=True),
            item("Pause / Resume", self.toggle_pause),
            item("Exit", self.exit_app)
        )
        self.icon = pystray.Icon(
            "AirTouch", 
            icon=self.green_icon, 
            title="AirTouch Gesture Controller", 
            menu=menu
        )
        
        # Start state checker thread to update tray icon dynamically
        threading.Thread(target=self._icon_state_sync_loop, daemon=True).start()
        
        # Run tray loop (blocking call)
        logging.getLogger("pystray").setLevel(logging.ERROR)  # Suppress debug logs
        self.icon.run()

    def show_settings(self) -> None:
        """Opens or focuses the PyWebView dashboard window."""
        if self.webview_window is not None:
            # Focus window
            self.webview_window.show()
            return
            
        def webview_thread():
            self.js_api = SettingsAPI(self.engine)
            self.webview_window = webview.create_window(
                "AirTouch settings", 
                html=HTML_CONTENT, 
                js_api=self.js_api,
                width=640,
                height=520,
                resizable=False
            )
            self.js_api.win = self.webview_window
            
            # Show window and run loop
            webview.start(debug=False)
            # Reset window pointer once closed
            self.webview_window = None

        threading.Thread(target=webview_thread, daemon=True).start()

    def toggle_pause(self) -> None:
        """Toggles the tracking pause state."""
        self.engine.is_paused = not self.engine.is_paused
        self._sync_ui_state()

    def _sync_ui_state(self) -> None:
        """Updates the web page status if settings window is active."""
        if self.webview_window is not None:
            try:
                # Trigger Javascript function to update UI badge
                js_call = f"window.updateStatusExternally({str(self.engine.is_paused).lower()});"
                self.webview_window.evaluate_js(js_call)
            except Exception:
                pass

    def _icon_state_sync_loop(self) -> None:
        """Syncs the tray icon image with the engine's pause state (runs in background)."""
        last_state = self.engine.is_paused
        
        while self.is_tray_running:
            time.sleep(0.3)
            if self.icon is not None:
                current_state = self.engine.is_paused
                # If paused state changed (e.g. toggled by palm hold gesture)
                if current_state != last_state:
                    icon_img = self.grey_icon if current_state else self.green_icon
                    self.icon.icon = icon_img
                    self._sync_ui_state()
                    last_state = current_state

    def exit_app(self) -> None:
        """Stops the engine loop and terminates tray application."""
        self.is_tray_running = False
        self.engine.stop()
        if self.webview_window is not None:
            try:
                self.webview_window.destroy()
            except Exception:
                pass
        if self.icon is not None:
            self.icon.stop()
        os._exit(0)  # Hard exit to prevent lingering threads blocking re-launch

if __name__ == "__main__":
    from airtouch.app.onboarding import check_and_run_onboarding
    if check_and_run_onboarding():
        engine = AirTouchEngine()
        app = AirTouchTrayApp(engine)
        app.start()
    else:
        print("Permissions checklist or onboarding not completed. Exiting.")
        os._exit(0)  # Force-terminate so no zombie process blocks re-launch
