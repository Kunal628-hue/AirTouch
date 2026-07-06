import pytest
import math
from airtouch.tracking.hand_tracker import Landmark3D
from airtouch.gestures.geometry import (
    euclidean_distance_3d, 
    angle_between_3d, 
    calculate_hand_size, 
    normalized_distance, 
    is_finger_extended
)

def test_euclidean_distance_3d() -> None:
    """Verifies that 3D distance calculations yield mathematically correct values."""
    pt1 = Landmark3D(x=0.0, y=0.0, z=0.0)
    pt2 = Landmark3D(x=3.0, y=4.0, z=0.0)
    assert euclidean_distance_3d(pt1, pt2) == pytest.approx(5.0)
    
    pt3 = Landmark3D(x=1.0, y=2.0, z=3.0)
    pt4 = Landmark3D(x=4.0, y=6.0, z=15.0)
    # distance = sqrt(3^2 + 4^2 + 12^2) = sqrt(9 + 16 + 144) = sqrt(169) = 13.0
    assert euclidean_distance_3d(pt3, pt4) == pytest.approx(13.0)

def test_angle_between_3d() -> None:
    """Verifies that the angle between three landmarks in 3D is calculated accurately."""
    pt_base = Landmark3D(x=0.0, y=0.0, z=0.0)
    pt1 = Landmark3D(x=1.0, y=0.0, z=0.0)
    pt2 = Landmark3D(x=0.0, y=1.0, z=0.0)
    
    # 90 degrees angle
    assert angle_between_3d(pt_base, pt1, pt2) == pytest.approx(90.0)
    
    # 180 degrees angle (opposite directions)
    pt3 = Landmark3D(x=-1.0, y=0.0, z=0.0)
    assert angle_between_3d(pt_base, pt1, pt3) == pytest.approx(180.0)
    
    # 45 degrees angle
    pt4 = Landmark3D(x=1.0, y=1.0, z=0.0)
    assert angle_between_3d(pt_base, pt1, pt4) == pytest.approx(45.0)

def test_calculate_hand_size() -> None:
    """Verifies that hand size is computed correctly using Wrist (0) and Middle MCP (9) points."""
    # Build list of 21 dummy landmarks
    landmarks = [Landmark3D(x=0.0, y=0.0, z=0.0) for _ in range(21)]
    # Set Wrist (0) and Middle MCP (9)
    landmarks[0] = Landmark3D(x=0.0, y=0.0, z=0.0)
    landmarks[9] = Landmark3D(x=0.0, y=0.5, z=0.0)
    
    assert calculate_hand_size(landmarks) == pytest.approx(0.5)

def test_normalized_distance() -> None:
    """Verifies that distance is correctly scaled based on hand reference size."""
    pt1 = Landmark3D(x=0.0, y=0.0, z=0.0)
    pt2 = Landmark3D(x=0.1, y=0.0, z=0.0)
    
    # Normal distance = 0.1. Normalized by hand size of 0.5 = 0.2.
    assert normalized_distance(pt1, pt2, 0.5) == pytest.approx(0.2)

def test_is_finger_extended() -> None:
    """Verifies that finger extension checks successfully distinguish curled and extended poses."""
    # Build list of 21 dummy landmarks
    landmarks = [Landmark3D(x=0.0, y=0.0, z=0.0) for _ in range(21)]
    hand_size = 0.2
    
    # Index knuckle (5) and index tip (8)
    landmarks[5] = Landmark3D(x=0.1, y=0.3, z=0.0)
    
    # Extended finger: tip far from base
    landmarks[8] = Landmark3D(x=0.1, y=0.7, z=0.0)
    assert is_finger_extended(landmarks, 5, 8, hand_size, extension_threshold=1.5) is True
    
    # Curled finger: tip close to base
    landmarks[8] = Landmark3D(x=0.1, y=0.4, z=0.0)
    assert is_finger_extended(landmarks, 5, 8, hand_size, extension_threshold=1.5) is False
