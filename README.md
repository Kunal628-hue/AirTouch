# AirTouch: In-Air Gesture Control System

AirTouch is a cross-platform (macOS & Windows) desktop application that turns a standard webcam into a full input device (cursor movement, left/right clicks, dragging, scrolling, and custom gesture actions). It uses on-device computer-vision model (MediaPipe) to process video offline and with sub-50ms latency.

## Project Structure

The project is structured as follows:

- **`core/`**: The core Python engine handling OpenCV camera capture, neural network landmark inference, rule-based gesture translation, input simulation (clicks, drags, keyboard shortcuts), and a local server for IPC/extensions.
  - `core/main.py`: Entry point coordinating the pipeline loop.
  - `core/capture/`: OpenCV frames capture and environment detection.
  - `core/inference/`: MediaPipe Hand Landmark tracking wrapper.
  - `core/gestures/`: Logic parsing landmarks into click/swipe/scroll actions.
  - `core/action/`: Simulated mouse & keyboard events utilizing OS APIs.
  - `core/api/`: REST APIs & WebSockets streaming for UI dashboard/integrations.
  - `core/utils/`: Session Privacy Ledger, range-of-motion calibration, dynamic settings.
- **`gui/`**: Scaffolding for the configuration UI and system tray app shell.

## Setup & Running

### Prerequisites
- Python 3.9+
- A working webcam

### Installation
1. Create a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Execution
Run the core engine:
```bash
python -m core.main
```

## Local Event Stream (Plugin Seam)

AirTouch broadcasts all recognized gesture events in real-time to a local WebSocket server. Third-party plugins and developers can build custom automations by subscribing to this stream.

### Server Connection
- **Protocol**: `ws://`
- **Host**: `127.0.0.1` (Strictly bounded; external connections are rejected for security)
- **Port**: `8765`

### Event Schema
Broadcasted messages are JSON payloads in the following format:

```json
{
  "event": "gesture",
  "type": "POINT",
  "timestamp": 1783335785.123,
  "cursor_pos": [960, 540]
}
```

#### Fields
- `event`: (string) Type of WebSocket event (always `"gesture"`).
- `type`: (string) The recognized gesture state (`"POINT"`, `"PINCH"`, `"RIGHT_CLICK"`, `"TWO_FINGER_SCROLL"`, `"FIST"`, `"NONE"`, or custom macro names).
- `timestamp`: (float) Epoch seconds when the frame was processed.
- `cursor_pos`: (array of 2 ints, or `null`) Calculated [X, Y] coordinates on the display monitor.

