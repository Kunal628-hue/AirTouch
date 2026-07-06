import sys
import subprocess
import logging

logger = logging.getLogger("AirTouchContext")

def get_foreground_app() -> str:
    """Detects the name of the active foreground application.
    
    Returns:
        The executable or application name (e.g. 'Keynote', 'explorer.exe').
    """
    if sys.platform == "darwin":
        # Query macOS system events natively via AppleScript
        cmd = "osascript -e 'tell application \"System Events\" to get name of first application process whose frontmost is true'"
        try:
            output = subprocess.check_output(
                cmd, 
                shell=True, 
                stderr=subprocess.DEVNULL,
                timeout=1.0
            )
            return output.decode().strip()
        except Exception as e:
            logger.debug(f"Failed to query active macOS application name: {e}")
            return "Finder"
            
    elif sys.platform == "win32":
        # Query Windows foreground window process using ctypes and psutil
        try:
            import ctypes
            import psutil
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            pid = ctypes.c_ulong()
            ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value:
                return psutil.Process(pid.value).name()
        except Exception as e:
            logger.debug(f"Failed to query active Windows application name: {e}")
            return "explorer.exe"
            
    return "unknown"
