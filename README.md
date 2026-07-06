# ✋ AirTouch — Gesture Control via Webcam

AirTouch turns any standard webcam into a full input device using on-device AI hand tracking. No internet required. No special hardware needed. Just a webcam.

> **macOS 12+ supported. Windows 10+ support in progress.**

---

## 🚀 Quick Start — Download & Run (No Python Needed)

1. Go to the [**Releases**](https://github.com/Kunal628-hue/AirTouch/releases) page
2. Download `AirTouch.app.zip` (macOS)
3. Unzip and move `AirTouch.app` to your **Applications** folder
4. Double-click to launch
5. Grant **Camera** and **Accessibility** permissions when prompted
6. AirTouch appears in your **menu bar** — you're ready to go!

> ⚠️ **First launch on macOS**: If you see *"AirTouch cannot be opened because it is from an unidentified developer"*, right-click the app → **Open** → **Open** again.

---

## 🖐️ Gesture Reference

| Gesture | How to do it | Action |
|---|---|---|
| **Point** | Extend only your index finger | Move cursor |
| **Dwell Click** | Hold index finger still for 0.8s | Left click |
| **Pinch** | Touch thumb tip to index tip | Left click |
| **3-Finger Right Click** | Extend index + middle + ring fingers | Right click |
| **Fist / Drag** | Close all fingers into a fist | Pick up & drag item |
| **Two-Finger Scroll** | Extend index + middle fingers, move hand up/down | Scroll |
| **Swipe Right** | Swipe hand horizontally to the right | Open selected item |
| **Pinky** | Extend only your pinky finger | Quit active app (Cmd+Q) |

---

## 🔧 Build from Source (Developers)

### Prerequisites
- Python 3.11+
- A working webcam

### Setup
```bash
# 1. Clone the repo
git clone https://github.com/Kunal628-hue/AirTouch.git
cd AirTouch

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
python -m airtouch.app.tray
```

### Build a standalone .app
```bash
pip install pyinstaller
pyinstaller --clean AirTouch.spec
# Output: dist/AirTouch.app
```

### Run tests
```bash
python -m pytest tests/
```

---

## ⚙️ Configuration

All settings live in the `config/` directory:

| File | Purpose |
|---|---|
| `config/gestures.yaml` | Tune sensitivity, swipe thresholds, smoothing, debounce |
| `config/profiles/default.yaml` | Gesture → action bindings |
| `config/calibration.yaml` | Auto-generated on first run (your hand range) |

---

## 🔌 WebSocket Event Stream (For Developers)

AirTouch broadcasts all gesture events in real-time on `ws://127.0.0.1:8765`:

```json
{
  "event": "gesture",
  "type": "POINT",
  "timestamp": 1783335785.123,
  "cursor_pos": [960, 540]
}
```

Use this to build custom automations, browser extensions, or integrations.

---

## 🛡️ Privacy

- All inference runs **100% on-device** — no video, frames, or data ever leave your machine
- Camera access is used only while AirTouch is running
