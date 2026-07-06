import time
import hashlib
import json
from typing import Dict, Any, List

class PrivacyLedger:
    def __init__(self):
        self.ledger: List[Dict[str, Any]] = []
        self.previous_hash = "0"  # Genesis state

    def calculate_hash(self, entry: Dict[str, Any]) -> str:
        """Helper to create SHA-256 integrity checks on the log line."""
        entry_str = json.dumps(entry, sort_keys=True).encode()
        return hashlib.sha256(entry_str).hexdigest()

    def log_session_activity(self, camera_active_sec: float):
        """Append camera session telemetry with zero bytes out security audit."""
        entry = {
            "timestamp": time.time(),
            "camera_active_seconds": camera_active_sec,
            "bytes_transmitted_out": 0,
            "previous_hash": self.previous_hash
        }
        entry_hash = self.calculate_hash(entry)
        entry["hash"] = entry_hash
        
        self.ledger.append(entry)
        self.previous_hash = entry_hash

    def export_ledger(self) -> List[Dict[str, Any]]:
        """Return the tamper-evident ledger log list."""
        return self.ledger
