import asyncio
import json
import pytest
import websockets
from airtouch.app.websocket_server import GestureWebSocketServer

@pytest.mark.asyncio
async def test_websocket_broadcast() -> None:
    """Verifies that the WebSocket server starts, binds to localhost, and broadcasts events."""
    # Start server on a specific test port
    server = GestureWebSocketServer(host="127.0.0.1", port=8766)
    server.start()
    
    # Wait for server to spin up
    await asyncio.sleep(0.5)
    
    # Connect client
    uri = "ws://127.0.0.1:8766"
    try:
        async with websockets.connect(uri) as websocket:
            # Trigger a broadcast from the server
            server.broadcast_gesture("POINT", 1783335785.0, (960, 540))
            
            # Wait for client to receive message
            response_json = await asyncio.wait_for(websocket.recv(), timeout=2.0)
            data = json.loads(response_json)
            
            assert data["event"] == "gesture"
            assert data["type"] == "POINT"
            assert data["timestamp"] == pytest.approx(1783335785.0)
            assert data["cursor_pos"] == [960, 540]
    finally:
        server.stop()
