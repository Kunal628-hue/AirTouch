import asyncio
import json
import threading
import logging
from typing import Set, Optional, Tuple
import websockets

logger = logging.getLogger("AirTouchWebSocketServer")

class GestureWebSocketServer:
    """Lightweight, local-only WebSocket server to broadcast real-time gesture events.
    
    Binds strictly to 127.0.0.1 to prevent external network exposure.
    """
    
    def __init__(self, host: str = "127.0.0.1", port: int = 8765) -> None:
        self.host = host
        self.port = port
        self.clients: Set[websockets.WebSocketServerProtocol] = set()
        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self.server: Optional[websockets.WebSocketServer] = None
        self.thread: Optional[threading.Thread] = None

    def start(self) -> None:
        """Launches the WebSocket server in a background thread."""
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()

    def _run_loop(self) -> None:
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        async def connection_handler(websocket: websockets.WebSocketServerProtocol) -> None:
            self.clients.add(websocket)
            logger.info(f"Local client connected to WebSocket: {websocket.remote_address}")
            try:
                async for _ in websocket:
                    # Ignore incoming messages, we only broadcast events
                    pass
            except websockets.ConnectionClosed:
                pass
            finally:
                self.clients.remove(websocket)
                logger.info(f"Local client disconnected from WebSocket: {websocket.remote_address}")

        async def start_server() -> None:
            # Bind strictly to self.host (127.0.0.1)
            self.server = await websockets.serve(connection_handler, self.host, self.port)
            logger.info(f"Local Event Stream running on ws://{self.host}:{self.port}")

        self.loop.run_until_complete(start_server())
        self.loop.run_forever()

    def stop(self) -> None:
        """Closes all connections and terminates the background server loop."""
        if self.loop and self.server:
            # Call close and stop thread-safely
            self.loop.call_soon_threadsafe(self.server.close)
            self.loop.call_soon_threadsafe(self.loop.stop)
            if self.thread:
                self.thread.join(timeout=2.0)
            logger.info("WebSocket server stopped.")

    def broadcast_gesture(self, gesture_name: str, timestamp: float, coords: Optional[Tuple[int, int]]) -> None:
        """Broadcasts recognized GestureEvent to all local client subscribers."""
        if not self.loop or not self.clients:
            return
            
        payload = {
            "event": "gesture",
            "type": str(gesture_name),
            "timestamp": float(timestamp),
            "cursor_pos": coords
        }
        
        # Thread-safe dispatch to the asyncio event loop
        asyncio.run_coroutine_threadsafe(
            self._broadcast(json.dumps(payload)), 
            self.loop
        )

    async def _broadcast(self, msg: str) -> None:
        if self.clients:
            # Broadcast to all active clients concurrently, ignoring any exceptions
            await asyncio.gather(
                *[client.send(msg) for client in self.clients], 
                return_exceptions=True
            )
