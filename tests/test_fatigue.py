import pytest
from airtouch.gestures.fatigue import FatigueTracker

def test_fatigue_tracker_baseline_and_scaling() -> None:
    """Verifies baseline establishment and fatigue ratio calculation under high jitter."""
    tracker = FatigueTracker(window_size=10, baseline_size=20, threshold_ratio=1.5)
    tracker.enabled = True
    
    # 1. Feed constant stable coordinates (low variance) to build baseline
    for _ in range(10):
        # Fill window
        tracker.update(0.5, 0.5)
        
    for _ in range(25):
        # Accumulate baseline variances
        tracker.update(0.501, 0.499)
        
    assert tracker.baseline_variance is not None
    assert tracker.baseline_variance > 0
    
    # 2. Feed high-variance jitter coordinates (simulating fatigue)
    # This should yield variance significantly higher than 1.5 * baseline_variance
    ratios = []
    for i in range(15):
        # Alternate wide coordinates to inject high variance
        val = 0.5 + 0.1 * (-1 if i % 2 == 0 else 1)
        ratio = tracker.update(val, val)
        if ratio is not None:
            ratios.append(ratio)
            
    assert len(ratios) > 0
    assert ratios[0] > 1.5

def test_fatigue_disabled() -> None:
    """Verifies that fatigue tracking returns None when disabled."""
    tracker = FatigueTracker(window_size=10, baseline_size=20, threshold_ratio=1.5)
    tracker.enabled = False
    
    # Even with high variance, should return None
    for i in range(50):
        val = 0.5 + 0.1 * (-1 if i % 2 == 0 else 1)
        assert tracker.update(val, val) is None
