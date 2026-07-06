import os
import pytest
from airtouch.gestures.macros import dtw_distance, MacroManager

def test_dtw_distance_math() -> None:
    """Verifies that DTW distance computes correct similarity metrics."""
    # Identical sequences should yield 0.0 distance
    s1 = [(0.1, 0.2, 0.3), (0.4, 0.5, 0.6), (0.7, 0.8, 0.9)]
    s2 = [(0.1, 0.2, 0.3), (0.4, 0.5, 0.6), (0.7, 0.8, 0.9)]
    assert dtw_distance(s1, s2) == pytest.approx(0.0)
    
    # Slightly varied sequence
    s3 = [(0.1, 0.2, 0.3), (0.42, 0.48, 0.61), (0.69, 0.81, 0.88)]
    dist = dtw_distance(s1, s3)
    assert dist > 0.0
    assert dist < 0.05
    
    # Extremely different sequence
    s4 = [(2.0, 3.0, 4.0), (5.0, 6.0, 7.0), (8.0, 9.0, 10.0)]
    assert dtw_distance(s1, s4) > 1.0

def test_macro_recording_and_matching(tmp_path) -> None:
    """Verifies macro manager template recording, file saving, and DTW matching."""
    macro_file = tmp_path / "macros.yaml"
    manager = MacroManager(str(macro_file), max_len=5)
    
    # Assert initial macros are empty
    assert len(manager.macros) == 0
    
    # Record a swipe-up-like macro
    manager.start_recording("SwipeUp", "key", "space")
    assert manager.recording_name == "SwipeUp"
    
    # Append 5 points (since max_len=5)
    assert manager.update_recording(0.0, 0.0, 0.0) is None
    assert manager.update_recording(0.0, 0.1, 0.0) is None
    assert manager.update_recording(0.0, 0.2, 0.0) is None
    assert manager.update_recording(0.0, 0.3, 0.0) is None
    
    # 5th update should save the macro and end recording
    save_msg = manager.update_recording(0.0, 0.4, 0.0)
    assert save_msg is not None
    assert manager.recording_name is None
    assert len(manager.macros) == 1
    assert os.path.exists(macro_file)
    
    # Test matching: Feed a matching buffer
    rolling_buffer = [(0.0, 0.0, 0.0), (0.0, 0.1, 0.0), (0.0, 0.2, 0.0), (0.0, 0.3, 0.0), (0.0, 0.4, 0.0)]
    match = manager.match_trajectory(rolling_buffer, threshold=0.08)
    assert match is not None
    assert match[0] == "SwipeUp"
    assert match[1] == "key"
    assert match[2] == "space"
    
    # Test mismatch: Feed a non-matching buffer
    bad_buffer = [(1.0, 1.0, 1.0), (1.0, 1.1, 1.0), (1.0, 1.2, 1.0), (1.0, 1.3, 1.0), (1.0, 1.4, 1.0)]
    assert manager.match_trajectory(bad_buffer, threshold=0.08) is None
