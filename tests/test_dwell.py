import pytest
import time
from unittest.mock import patch
from airtouch.gestures.dwell import DwellTracker

def test_dwell_click_trigger() -> None:
    """Verifies that holding coordinates within a small radius triggers a single click."""
    dwell = DwellTracker(dwell_time_ms=800.0, radius_px=15.0)
    dwell.enabled = True
    
    # 1. Initially disabled should never trigger
    dwell.enabled = False
    assert dwell.update(100, 100) is False
    dwell.enabled = True
    
    # 2. First coordinate anchors base position
    t0 = time.time()
    with patch("time.time", return_value=t0):
        assert dwell.update(100, 100) is False
        
    # 3. Small movements inside radius before duration is up (no click)
    with patch("time.time", return_value=t0 + 0.4):
        assert dwell.update(102, 101) is False
        
    # 4. Exceeding dwell duration inside radius (triggers click)
    with patch("time.time", return_value=t0 + 0.9):
        assert dwell.update(99, 99) is True
        
    # 5. Subsequent updates inside same dwell session (should not click again)
    with patch("time.time", return_value=t0 + 1.2):
        assert dwell.update(100, 100) is False

def test_dwell_reset_on_motion() -> None:
    """Verifies that moving the cursor outside the radius resets the dwell timer."""
    dwell = DwellTracker(dwell_time_ms=800.0, radius_px=15.0)
    dwell.enabled = True
    
    t0 = time.time()
    with patch("time.time", return_value=t0):
        assert dwell.update(100, 100) is False
        
    # Move outside radius at 0.5s (triggers reset)
    with patch("time.time", return_value=t0 + 0.5):
        assert dwell.update(200, 200) is False
        
    # Exceeding duration relative to t0, but NOT relative to the reset time (no click)
    with patch("time.time", return_value=t0 + 1.0):
        assert dwell.update(201, 199) is False
        
    # Exceeding duration relative to the new base position (triggers click)
    with patch("time.time", return_value=t0 + 1.4):
        assert dwell.update(200, 200) is True
