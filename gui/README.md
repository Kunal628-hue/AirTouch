# GUI & App Shell Scaffolding

This directory contains the user interface components (e.g., custom Electron settings window, system tray menu controls, and calibration overlays) for **AirTouch**.

## Architecture & IPC Connection

The UI connects to the background running `core/` Python service using:
- **FastAPI HTTP Endpoints**: For reading and editing system configs, retrieving statistics, or requesting reports from the Session Privacy Ledger.
- **WebSockets (`/stream`)**: For receiving real-time coordinates, active status indicators (e.g. paused/tracking, camera active, frame-rate throttle levels), and gesture detection events.

## Features
- **Session Privacy Ledger Screen**: Visual display demonstrating camera activity history, showing cryptographic hashes proving zero network telemetry leakage.
- **Gesture Customization Matrix**: Allows linking gestures (Open Palm, Fist, thumbs up/down) to keyboard macros or local shell commands.
- **Onboarding & Calibration Screen**: Maps hand movements to monitor layout coordinates.
