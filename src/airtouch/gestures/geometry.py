import math
from typing import List
from airtouch.tracking.hand_tracker import Landmark3D

def euclidean_distance_3d(pt1: Landmark3D, pt2: Landmark3D) -> float:
    """Calculates the 3D Euclidean distance between two points.
    
    Args:
        pt1: The first Landmark3D coordinate.
        pt2: The second Landmark3D coordinate.
        
    Returns:
        The float Euclidean distance.
    """
    return math.sqrt(
        (pt1.x - pt2.x) ** 2 + 
        (pt1.y - pt2.y) ** 2 + 
        (pt1.z - pt2.z) ** 2
    )

def angle_between_3d(pt_base: Landmark3D, pt1: Landmark3D, pt2: Landmark3D) -> float:
    """Calculates the angle in degrees between vectors pt_base -> pt1 and pt_base -> pt2.
    
    Args:
        pt_base: The vertex point sharing the two vectors.
        pt1: End point of the first vector.
        pt2: End point of the second vector.
        
    Returns:
        The angle in degrees (0.0 to 180.0).
    """
    # Vector 1 (pt_base -> pt1)
    v1_x = pt1.x - pt_base.x
    v1_y = pt1.y - pt_base.y
    v1_z = pt1.z - pt_base.z
    
    # Vector 2 (pt_base -> pt2)
    v2_x = pt2.x - pt_base.x
    v2_y = pt2.y - pt_base.y
    v2_z = pt2.z - pt_base.z
    
    # Dot product
    dot_product = v1_x * v2_x + v1_y * v2_y + v1_z * v2_z
    
    # Magnitudes
    mag1 = math.sqrt(v1_x**2 + v1_y**2 + v1_z**2)
    mag2 = math.sqrt(v2_x**2 + v2_y**2 + v2_z**2)
    
    if mag1 == 0 or mag2 == 0:
        return 0.0
        
    # Cosine of angle
    cos_theta = dot_product / (mag1 * mag2)
    # Clamp to avoid floating point range errors
    cos_theta = max(-1.0, min(1.0, cos_theta))
    
    return math.degrees(math.acos(cos_theta))

def calculate_hand_size(landmarks: List[Landmark3D]) -> float:
    """Computes a scale-invariant reference hand size.
    
    We use the distance between Wrist (0) and Middle MCP (9) as the base reference.
    
    Args:
        landmarks: List of 21 Landmark3D joints.
        
    Returns:
        Hand reference size as a float.
    """
    if len(landmarks) < 21:
        return 1.0
    return euclidean_distance_3d(landmarks[0], landmarks[9])

def normalized_distance(pt1: Landmark3D, pt2: Landmark3D, hand_size: float) -> float:
    """Computes a scale-invariant distance between two points normalized by hand size.
    
    Args:
        pt1: The first Landmark3D coordinate.
        pt2: The second Landmark3D coordinate.
        hand_size: The reference size of the hand.
        
    Returns:
        The normalized distance.
    """
    if hand_size <= 0:
        hand_size = 1.0
    return euclidean_distance_3d(pt1, pt2) / hand_size

def is_finger_extended(
    landmarks: List[Landmark3D], 
    finger_base_idx: int, 
    finger_tip_idx: int, 
    hand_size: float,
    extension_threshold: float = 1.5
) -> bool:
    """Heuristic checking if a finger is extended based on normalized distance from base to tip.
    
    Args:
        landmarks: List of 21 Landmark3D joints.
        finger_base_idx: Index of finger's MCP (base) joint.
        finger_tip_idx: Index of finger's Tip joint.
        hand_size: Scale reference hand size.
        extension_threshold: Factor comparing base-to-tip distance.
        
    Returns:
        True if the finger is extended, False if curled.
    """
    if len(landmarks) < 21:
        return False
        
    base = landmarks[finger_base_idx]
    tip = landmarks[finger_tip_idx]
    
    # Distance from MCP to Tip
    dist = normalized_distance(base, tip, hand_size)
    return dist >= extension_threshold
