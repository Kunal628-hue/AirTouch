import pytest
from unittest.mock import MagicMock, patch
from airtouch.app.engine import AirTouchEngine
from airtouch.gestures.recognizer import GestureType

@pytest.fixture
def temp_profiles(tmp_path):
    """Fixture to set up temporary test profile configurations."""
    profiles_dir = tmp_path / "profiles"
    profiles_dir.mkdir()
    
    # Write default profile
    default_yaml = profiles_dir / "default.yaml"
    with open(default_yaml, "w") as f:
        f.write("""
profile_name: "default"
bindings:
  POINT: "move_cursor"
  PINCH: "click"
""")
        
    # Write presentation profile
    presentation_yaml = profiles_dir / "presentation.yaml"
    with open(presentation_yaml, "w") as f:
        f.write("""
profile_name: "presentation"
bindings:
  SWIPE_LEFT: "key:right"
  SWIPE_RIGHT: "key:left"
""")
        
    # Write app mappings file
    mappings_yaml = profiles_dir / "app_mappings.yaml"
    with open(mappings_yaml, "w") as f:
        f.write("""
app_mappings:
  "Keynote": "presentation"
  "Microsoft PowerPoint": "presentation"
""")
        
    return profiles_dir

def test_dynamic_profile_switching(temp_profiles) -> None:
    """Verifies that engine updates controller bindings based on foreground app context."""
    engine = AirTouchEngine()
    
    # Override paths to point to tmp directory
    engine.profiles_dir = str(temp_profiles)
    engine.app_mappings_path = str(temp_profiles / "app_mappings.yaml")
    
    # Reload mappings and profile
    engine._load_app_mappings()
    engine._load_profile("default")
    
    # Default bindings check
    assert engine.active_profile_name == "default"
    assert engine.controller.bindings[GestureType.POINT] == "move_cursor"
    assert engine.controller.bindings[GestureType.PINCH] == "click"
    
    # Mock context to return 'Keynote'
    with patch("airtouch.config.context.get_foreground_app", return_value="Keynote"):
        engine._check_foreground_app()
        
    assert engine.active_profile_name == "presentation"
    # Should keep other default mappings but override/add swipes
    assert engine.controller.bindings[GestureType.SWIPE_LEFT] == "key:right"
    assert engine.controller.bindings[GestureType.SWIPE_RIGHT] == "key:left"
    
    # Mock context to return an unmapped app (should revert to default)
    with patch("airtouch.config.context.get_foreground_app", return_value="Safari"):
        engine._check_foreground_app()
        
    assert engine.active_profile_name == "default"
    assert engine.controller.bindings[GestureType.SWIPE_LEFT] == "log:swipe_left"
