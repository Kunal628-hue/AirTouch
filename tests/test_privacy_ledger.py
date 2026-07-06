import os
import json
import pytest
from airtouch.app.privacy_ledger import PrivacyLedger

def test_ledger_append_and_integrity(tmp_path) -> None:
    """Verifies that appending session start and end entries creates a valid hash chain."""
    log_file = tmp_path / "privacy_ledger.jsonl"
    ledger = PrivacyLedger(str(log_file))
    
    # Assert initial file does not exist or empty log passes integrity
    assert ledger.verify_chain_integrity() is True
    
    # Log session start
    session1 = "session-abc-123"
    ledger.log_session_start(session1)
    
    # Log session end
    ledger.log_session_end(session1, duration=15.4)
    
    # Validate integrity
    assert ledger.verify_chain_integrity() is True
    
    # Assert file content format
    entries = ledger.get_ledger_entries()
    assert len(entries) == 2
    
    assert entries[0]["event_type"] == "start"
    assert entries[0]["session_id"] == session1
    assert entries[0]["prev_hash"] == "0"
    
    assert entries[1]["event_type"] == "end"
    assert entries[1]["session_id"] == session1
    assert entries[1]["duration"] == 15.4
    assert entries[1]["prev_hash"] == entries[0]["hash"]
    
    # Explicitly check that no coordinate or pixel data is stored
    for entry in entries:
        assert "frame" not in entry
        assert "pixel" not in entry
        assert "landmarks" not in entry
        assert "coords" not in entry

def test_ledger_tampering_detection(tmp_path) -> None:
    """Verifies that modifying an entry or intermediate hash fails integrity checks."""
    log_file = tmp_path / "privacy_ledger.jsonl"
    ledger = PrivacyLedger(str(log_file))
    
    # Append three log entries
    ledger.log_session_start("session-1")
    ledger.log_session_end("session-1", 5.0)
    ledger.log_session_start("session-2")
    
    assert ledger.verify_chain_integrity() is True
    
    # Read all lines
    with open(log_file, "r") as f:
        lines = f.readlines()
        
    # Tamper with the second line (change duration)
    data = json.loads(lines[1])
    data["duration"] = 12.0  # Modify duration
    lines[1] = json.dumps(data) + "\n"
    
    # Write back tampered content
    with open(log_file, "w") as f:
        f.writelines(lines)
        
    # Verify that integrity check fails
    assert ledger.verify_chain_integrity() is False
