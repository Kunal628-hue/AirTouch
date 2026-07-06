from abc import ABC, abstractmethod

class ActionBackend(ABC):
    """Abstract interface class defining OS input automation methods."""
    
    @abstractmethod
    def move_cursor(self, x: int, y: int) -> None:
        """Moves cursor to screen pixel coordinate (x, y)."""
        pass
        
    @abstractmethod
    def click(self, button: str = "left") -> None:
        """Triggers a mouse button click."""
        pass
        
    @abstractmethod
    def drag_start(self, x: int, y: int) -> None:
        """Starts a mouse drag operation to screen pixel coordinate (x, y)."""
        pass
        
    @abstractmethod
    def drag_end(self) -> None:
        """Ends the current mouse drag operation."""
        pass
        
    @abstractmethod
    def scroll(self, dy: int) -> None:
        """Simulates vertical scrolling by amount dy."""
        pass

    @abstractmethod
    def press_key(self, key: str) -> None:
        """Simulates a key press (e.g. 'left', 'right', 'space')."""
        pass

    @abstractmethod
    def execute_command(self, cmd: str) -> None:
        """Executes a system shell command."""
        pass
