import os
import time
import json
import hashlib
import threading
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger("AirTouchPrivacyLedger")

class PrivacyLedger:
    """Manages an append-only, hash-chained session privacy log.
    
    Logs tracking session events (start, end, duration) with SHA-256 hash chains
    to detect tampering. Ensures 100% offline, privacy-compliant auditing, 
    guaranteeing no camera frame or coordinate data is captured.
    """
    
    def __init__(self, log_path: str = "config/privacy_ledger.jsonl") -> None:
        self.log_path = log_path
        self.lock = threading.Lock()
        
        # Ensure config folder exists
        os.makedirs(os.path.dirname(os.path.abspath(self.log_path)), exist_ok=True)

    def _get_last_hash(self) -> str:
        """Reads the final line of the log to extract its hash."""
        if not os.path.exists(self.log_path) or os.path.getsize(self.log_path) == 0:
            return "0"
            
        try:
            with open(self.log_path, "r") as f:
                lines = f.readlines()
                if not lines:
                    return "0"
                last_line = lines[-1].strip()
                if not last_line:
                    return "0"
                data = json.loads(last_line)
                return data.get("hash", "0")
        except Exception as e:
            logger.error(f"Error reading last hash from ledger: {e}")
            return "0"

    def _compute_hash(self, entry_data: Dict[str, Any], prev_hash: str) -> str:
        """Computes SHA-256 hash of entry metadata combined with prev_hash."""
        # Sort keys to ensure deterministic representation
        canonical_str = json.dumps(entry_data, sort_keys=True)
        h = hashlib.sha256()
        h.update(canonical_str.encode('utf-8'))
        h.update(prev_hash.encode('utf-8'))
        return h.hexdigest()

    def log_session_start(self, session_id: str) -> None:
        """Appends a session started entry to the ledger."""
        self._append_entry(
            event_type="start",
            session_id=session_id,
            duration=0.0
        )

    def log_session_end(self, session_id: str, duration: float) -> None:
        """Appends a session ended entry with its elapsed duration."""
        self._append_entry(
            event_type="end",
            session_id=session_id,
            duration=duration
        )

    def _append_entry(self, event_type: str, session_id: str, duration: float) -> None:
        """Thread-safe append of a new transaction entry into the hash chain."""
        with self.lock:
            prev_hash = self._get_last_hash()
            
            entry_metadata = {
                "timestamp": float(time.time()),
                "event_type": str(event_type),
                "session_id": str(session_id),
                "duration": float(duration),
                "prev_hash": prev_hash
            }
            
            # Compute current hash
            entry_hash = self._compute_hash(entry_metadata, prev_hash)
            entry_metadata["hash"] = entry_hash
            
            try:
                with open(self.log_path, "a") as f:
                    f.write(json.dumps(entry_metadata) + "\n")
                logger.info(f"Appended privacy ledger entry: {event_type} (session: {session_id})")
            except Exception as e:
                logger.error(f"Failed to write privacy ledger entry: {e}")

    def verify_chain_integrity(self) -> bool:
        """Validates all hash links across the entire ledger file.
        
        Returns:
            True if all hashes match, False if any tampering/corruption is found.
        """
        if not os.path.exists(self.log_path) or os.path.getsize(self.log_path) == 0:
            return True
            
        with self.lock:
            try:
                expected_prev_hash = "0"
                with open(self.log_path, "r") as f:
                    for line_num, line in enumerate(f, 1):
                        line = line.strip()
                        if not line:
                            continue
                        data = json.loads(line)
                        
                        # Verify the link to the previous entry
                        recorded_prev_hash = data.get("prev_hash")
                        if recorded_prev_hash != expected_prev_hash:
                            logger.error(f"Ledger integrity failure at line {line_num}: prev_hash mismatch!")
                            return False
                            
                        # Recompute hash
                        recorded_hash = data.get("hash")
                        meta_copy = {k: v for k, v in data.items() if k != "hash"}
                        calculated_hash = self._compute_hash(meta_copy, expected_prev_hash)
                        
                        if calculated_hash != recorded_hash:
                            logger.error(f"Ledger integrity failure at line {line_num}: hash validation mismatch!")
                            return False
                            
                        expected_prev_hash = recorded_hash
                return True
            except Exception as e:
                logger.error(f"Exception verifying ledger integrity: {e}")
                return False

    def get_ledger_entries(self) -> List[Dict[str, Any]]:
        """Reads and returns all parsed entries from the log."""
        if not os.path.exists(self.log_path):
            return []
            
        with self.lock:
            entries = []
            try:
                with open(self.log_path, "r") as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            entries.append(json.loads(line))
            except Exception as e:
                logger.error(f"Error reading ledger entries: {e}")
            return entries
