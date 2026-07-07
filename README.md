# ✋ AirTouch — Gesture Control via Webcam

AirTouch turns any standard webcam into a full input device using on-device AI hand tracking. No internet required. No special hardware needed. Just a webcam.

> **macOS 12+ supported. Windows 10+ support in progress.**

---

## 🚀 Run Locally (Recommended)

### Prerequisites
- **Python 3.11+** — [Download here](https://www.python.org/downloads/)
- A working **webcam**
- **macOS 12+** (or Windows 10+)

### Step-by-Step Setup

```bash
# 1. Clone the repository
git clone https://github.com/Kunal628-hue/AirTouch.git
cd AirTouch

# 2. Create a virtual environment
python3.11 -m venv .venv

# 3. Activate the virtual environment
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate           # Windows

# 4. Install all dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 5. Install the package in editable mode
pip install -e .

# 6. Launch AirTouch
python -m airtouch.app.tray
```

> 💡 **macOS Camera Permission**: On first launch, macOS will ask for camera access — click **Allow**. If the prompt doesn't appear, go to **System Settings → Privacy & Security → Camera** and enable it for Terminal.

> 💡 **macOS Accessibility Permission**: AirTouch needs Accessibility access to move the cursor and click. Go to **System Settings → Privacy & Security → Accessibility** and toggle on your Terminal app.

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

## 🔧 Development

### Run Tests
```bash
python -m pytest tests/
```

### Build a Standalone `.app` (macOS)
```bash
pip install pyinstaller
pyinstaller --clean AirTouch.spec
# Output: dist/AirTouch.app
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

## 🔌 WebSocket Event Stream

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
