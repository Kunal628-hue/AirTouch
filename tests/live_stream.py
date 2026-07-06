import asyncio
import json
import websockets

async def listen():
    uri = "ws://127.0.0.1:8765"
    print(f"Connecting to Local Event Stream at {uri}...")
    try:
        async with websockets.connect(uri) as websocket:
            print("Connected successfully! Move your hand in front of the camera to see live events:")
            async for message in websocket:
                data = json.loads(message)
                print(f"[{data.get('type')}] Cursor: {data.get('cursor_pos')} | Time: {data.get('timestamp')}")
    except ConnectionRefusedError:
        print("Error: Could not connect to WebSocket server. Is the AirTouch tray app running?")
    except Exception as e:
        print(f"Disconnected: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(listen())
    except KeyboardInterrupt:
        print("\nExiting event stream listener.")
