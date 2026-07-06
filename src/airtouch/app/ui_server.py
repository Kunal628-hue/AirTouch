import os
import logging
from typing import Dict, Any

logger = logging.getLogger("AirTouchUIServer")

# Premium glassmorphic HTML/CSS settings UI template
HTML_CONTENT = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AirTouch Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap" rel="stylesheet">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Outfit', sans-serif;
            user-select: none;
        }
        body {
            background: linear-gradient(135deg, #0f0c1b, #201335, #0a1128);
            color: #ffffff;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            overflow: hidden;
        }
        .container {
            width: 95%;
            max-width: 650px;
            height: 580px;
            background: rgba(255, 255, 255, 0.05);
            backdrop-filter: blur(15px);
            -webkit-backdrop-filter: blur(15px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 20px;
            padding: 25px;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
            display: flex;
            flex-direction: column;
        }
        header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            padding-bottom: 10px;
            flex-shrink: 0;
        }
        h1 {
            font-weight: 800;
            font-size: 24px;
            letter-spacing: 1px;
            background: linear-gradient(90deg, #00f2fe, #4facfe);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .status-badge {
            padding: 6px 12px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            transition: all 0.3s ease;
        }
        .status-active {
            background: rgba(0, 242, 254, 0.2);
            color: #00f2fe;
            border: 1px solid #00f2fe;
            box-shadow: 0 0 10px rgba(0, 242, 254, 0.2);
        }
        .status-paused {
            background: rgba(255, 75, 75, 0.2);
            color: #ff4b4b;
            border: 1px solid #ff4b4b;
            box-shadow: 0 0 10px rgba(255, 75, 75, 0.2);
        }
        .tabs {
            display: flex;
            gap: 5px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            margin-bottom: 15px;
            flex-shrink: 0;
        }
        .tab {
            padding: 8px 16px;
            cursor: pointer;
            border-radius: 8px 8px 0 0;
            font-size: 13px;
            font-weight: 600;
            color: rgba(255, 255, 255, 0.6);
            transition: all 0.3s;
        }
        .tab.active {
            color: #00f2fe;
            background: rgba(255, 255, 255, 0.05);
            border-bottom: 2px solid #00f2fe;
        }
        .tab-content {
            display: none;
            flex-grow: 1;
            overflow-y: auto;
            padding-right: 5px;
        }
        .tab-content.active {
            display: block;
        }
        .control-group {
            margin-bottom: 12px;
        }
        .control-label {
            display: flex;
            justify-content: space-between;
            margin-bottom: 4px;
            font-size: 13px;
            color: rgba(255, 255, 255, 0.7);
        }
        .control-label span {
            color: #00f2fe;
            font-weight: 600;
        }
        input[type="range"] {
            width: 100%;
            height: 5px;
            border-radius: 3px;
            background: rgba(255, 255, 255, 0.1);
            outline: none;
            -webkit-appearance: none;
        }
        input[type="range"]::-webkit-slider-thumb {
            -webkit-appearance: none;
            width: 14px;
            height: 14px;
            border-radius: 50%;
            background: #00f2fe;
            cursor: pointer;
            box-shadow: 0 0 6px #00f2fe;
        }
        .checkbox-group {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-top: 10px;
            font-size: 13px;
            color: rgba(255, 255, 255, 0.75);
        }
        input[type="checkbox"] {
            width: 15px;
            height: 15px;
            border-radius: 4px;
            accent-color: #00f2fe;
            cursor: pointer;
        }
        .btn-group {
            display: flex;
            gap: 10px;
            margin-top: auto;
            flex-shrink: 0;
            padding-top: 15px;
            border-top: 1px solid rgba(255, 255, 255, 0.1);
        }
        button {
            flex: 1;
            padding: 10px;
            border-radius: 10px;
            border: none;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            outline: none;
            font-size: 13px;
        }
        .btn-primary {
            background: linear-gradient(90deg, #00f2fe, #4facfe);
            color: #0f0c1b;
            box-shadow: 0 4px 12px rgba(0, 242, 254, 0.2);
        }
        .btn-primary:hover {
            opacity: 0.95;
            transform: translateY(-0.5px);
        }
        .btn-secondary {
            background: rgba(255, 255, 255, 0.1);
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.15);
        }
        .btn-secondary:hover {
            background: rgba(255, 255, 255, 0.15);
        }
        .cheat-sheet {
            background: rgba(255, 255, 255, 0.02);
            border-radius: 10px;
            padding: 12px;
            border: 1px solid rgba(255, 255, 255, 0.05);
        }
        .cheat-title {
            font-weight: 600;
            font-size: 13px;
            margin-bottom: 8px;
            color: #00f2fe;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .cheat-item {
            display: flex;
            justify-content: space-between;
            font-size: 12px;
            padding: 5px 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.03);
        }
        .cheat-item:last-child {
            border-bottom: none;
        }
        .cheat-gesture {
            font-weight: 600;
            color: rgba(255, 255, 255, 0.85);
        }
        .cheat-action {
            color: rgba(255, 255, 255, 0.6);
        }
        select, input[type="text"] {
            width: 100%;
            padding: 8px 12px;
            border-radius: 8px;
            background: rgba(0, 0, 0, 0.4);
            color: #ffffff;
            border: 1px solid rgba(255, 255, 255, 0.15);
            outline: none;
            font-size: 13px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            font-size: 12px;
        }
        th, td {
            padding: 8px 10px;
            text-align: left;
            border-bottom: 1px solid rgba(255, 255, 255, 0.05);
        }
        th {
            background: rgba(255, 255, 255, 0.05);
            font-weight: 600;
            color: #00f2fe;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>AirTouch Settings</h1>
            <div id="statusBadge" class="status-badge status-active">Active</div>
        </header>

        <div class="tabs">
            <div class="tab active" data-target="tabSettings">Settings</div>
            <div class="tab" data-target="tabProfiles">Profiles</div>
            <div class="tab" data-target="tabMacros">Macros</div>
            <div class="tab" data-target="tabLedger">Ledger</div>
        </div>

        <!-- 1. Settings Tab -->
        <div class="tab-content active" id="tabSettings">
            <div class="control-group">
                <div class="control-label">
                    <label for="sliderSensitivity">Cursor Sensitivity</label>
                    <span id="valSensitivity">1.0</span>
                </div>
                <input type="range" id="sliderSensitivity" min="0.2" max="3.0" step="0.1" value="1.0">
            </div>

            <div class="control-group">
                <div class="control-label">
                    <label for="sliderSmoothing">Cursor Smoothing</label>
                    <span id="valSmoothing">0.40</span>
                </div>
                <input type="range" id="sliderSmoothing" min="0.0" max="0.9" step="0.05" value="0.4">
            </div>
            
            <div class="checkbox-group">
                <input type="checkbox" id="checkLogin">
                <label for="checkLogin">Launch at System Login</label>
            </div>

            <div class="checkbox-group" style="margin-top: 15px;">
                <input type="checkbox" id="checkDwell">
                <label for="checkDwell">Enable Dwell Click (Accessibility)</label>
            </div>

            <div class="control-group" id="groupDwellTime" style="margin-top: 10px; padding-left: 20px;">
                <div class="control-label">
                    <label for="sliderDwellTime">Dwell Delay</label>
                    <span id="valDwellTime">800 ms</span>
                </div>
                <input type="range" id="sliderDwellTime" min="300" max="2000" step="50" value="800">
            </div>

            <div class="checkbox-group" style="margin-top: 15px;">
                <input type="checkbox" id="checkFatigue">
                <label for="checkFatigue">Enable Fatigue-Aware Scaling</label>
            </div>
        </div>

        <!-- 2. Profiles Tab -->
        <div class="tab-content" id="tabProfiles">
            <div class="control-group">
                <label class="control-label" for="selectProfile">Active Profile</label>
                <select id="selectProfile">
                    <!-- Loaded dynamically -->
                </select>
            </div>
            <div class="cheat-sheet" style="margin-top: 15px;">
                <div class="cheat-title">Profile Key Bindings</div>
                <div id="bindingsList">
                    <!-- Loaded dynamically -->
                </div>
            </div>
        </div>

        <!-- 3. Macros Tab -->
        <div class="tab-content" id="tabMacros">
            <div style="background: rgba(255,255,255,0.02); padding: 12px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.05);">
                <div class="cheat-title" style="margin-bottom: 10px;">Record Custom Gesture Macro</div>
                <div class="control-group">
                    <label class="control-label" for="macroName">Macro Name</label>
                    <input type="text" id="macroName" placeholder="e.g. CircleClockwise">
                </div>
                <div class="control-group">
                    <label class="control-label" for="macroActionType">Action Type</label>
                    <select id="macroActionType">
                        <option value="key">Keyboard Key Shortcut</option>
                        <option value="cmd">Shell Command Execution</option>
                    </select>
                </div>
                <div class="control-group">
                    <label class="control-label" for="macroActionValue">Action Value</label>
                    <input type="text" id="macroActionValue" placeholder="e.g. ctrl+shift+t or open -a Safari">
                </div>
                <button id="btnRecordMacro" class="btn-primary" style="width: 100%;">Start Recording (30 frames)</button>
                <div id="macroStatus" style="font-size: 12px; text-align: center; color: #00f2fe; margin-top: 8px; font-weight: 600;"></div>
            </div>
        </div>

        <!-- 4. Ledger Tab -->
        <div class="tab-content" id="tabLedger">
            <div class="cheat-title" style="margin-bottom: 8px;">Session Privacy Ledger (Local Only)</div>
            <div style="height: 180px; overflow-y: auto; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; margin-bottom: 12px;">
                <table>
                    <thead>
                        <tr>
                            <th>Timestamp</th>
                            <th>Duration</th>
                            <th>Event</th>
                        </tr>
                    </thead>
                    <tbody id="ledgerTableBody">
                        <!-- Loaded dynamically -->
                    </tbody>
                </table>
            </div>
            <button id="btnExportLedger" class="btn-secondary" style="width: 100%;">Export Privacy Ledger (.jsonl)</button>
        </div>

        <div class="btn-group">
            <button id="btnPause" class="btn-secondary">Pause</button>
            <button id="btnCalibrate" class="btn-primary">Run Calibration</button>
        </div>
    </div>

    <script>
        // Check for pywebview API availability
        window.addEventListener('pywebviewready', function() {
            // Load initial configurations from Python
            pywebview.api.get_current_settings().then(function(settings) {
                document.getElementById('sliderSensitivity').value = settings.sensitivity;
                document.getElementById('valSensitivity').innerText = settings.sensitivity.toFixed(1);
                
                document.getElementById('sliderSmoothing').value = settings.smoothing;
                document.getElementById('valSmoothing').innerText = settings.smoothing.toFixed(2);
                
                document.getElementById('checkLogin').checked = settings.launch_at_login;
                document.getElementById('checkDwell').checked = settings.dwell_enabled;
                document.getElementById('sliderDwellTime').value = settings.dwell_duration;
                document.getElementById('valDwellTime').innerText = settings.dwell_duration + " ms";
                document.getElementById('checkFatigue').checked = settings.fatigue_enabled;
                
                updateStatus(settings.is_paused);
                
                // Populate profiles dropdown
                pywebview.api.get_profiles().then(function(profiles) {
                    const dropdown = document.getElementById('selectProfile');
                    dropdown.innerHTML = '';
                    profiles.forEach(profile => {
                        const opt = document.createElement('option');
                        opt.value = profile;
                        opt.innerText = profile.toUpperCase();
                        if (profile === settings.active_profile) {
                            opt.selected = true;
                        }
                        dropdown.appendChild(opt);
                    });
                    
                    fetchProfileBindings(settings.active_profile);
                });
            });
        });

        // Tab Switching Logic
        const tabs = document.querySelectorAll('.tab');
        const contents = document.querySelectorAll('.tab-content');
        tabs.forEach(tab => {
            tab.addEventListener('click', () => {
                tabs.forEach(t => t.classList.remove('active'));
                contents.forEach(c => c.classList.remove('active'));
                tab.classList.add('active');
                document.getElementById(tab.dataset.target).classList.add('active');
                
                if (tab.dataset.target === 'tabLedger') {
                    fetchLedger();
                }
            });
        });

        // General settings slider and checkbox handlers
        const sensitivitySlider = document.getElementById('sliderSensitivity');
        const sensitivityVal = document.getElementById('valSensitivity');
        sensitivitySlider.addEventListener('input', function(e) {
            const val = parseFloat(e.target.value);
            sensitivityVal.innerText = val.toFixed(1);
            if (window.pywebview && pywebview.api) {
                pywebview.api.update_sensitivity(val);
            }
        });

        const smoothingSlider = document.getElementById('sliderSmoothing');
        const smoothingVal = document.getElementById('valSmoothing');
        smoothingSlider.addEventListener('input', function(e) {
            const val = parseFloat(e.target.value);
            smoothingVal.innerText = val.toFixed(2);
            if (window.pywebview && pywebview.api) {
                pywebview.api.update_smoothing(val);
            }
        });

        const checkLogin = document.getElementById('checkLogin');
        checkLogin.addEventListener('change', function(e) {
            const val = e.target.checked;
            if (window.pywebview && pywebview.api) {
                pywebview.api.update_launch_at_login(val);
            }
        });

        // Dwell Click controls
        const checkDwell = document.getElementById('checkDwell');
        const sliderDwellTime = document.getElementById('sliderDwellTime');
        const valDwellTime = document.getElementById('valDwellTime');
        
        function updateDwell() {
            if (window.pywebview && pywebview.api) {
                pywebview.api.update_dwell_settings(checkDwell.checked, parseFloat(sliderDwellTime.value));
            }
        }
        checkDwell.addEventListener('change', updateDwell);
        sliderDwellTime.addEventListener('input', function(e) {
            valDwellTime.innerText = e.target.value + " ms";
            updateDwell();
        });

        // Fatigue Control
        const checkFatigue = document.getElementById('checkFatigue');
        checkFatigue.addEventListener('change', function(e) {
            if (window.pywebview && pywebview.api) {
                pywebview.api.update_fatigue_settings(e.target.checked);
            }
        });

        // Profile switcher
        const selectProfile = document.getElementById('selectProfile');
        selectProfile.addEventListener('change', function(e) {
            const profile = e.target.value;
            if (window.pywebview && pywebview.api) {
                pywebview.api.switch_profile(profile).then(function() {
                    fetchProfileBindings(profile);
                });
            }
        });

        function fetchProfileBindings(profileName) {
            if (window.pywebview && pywebview.api) {
                pywebview.api.get_profile_bindings(profileName).then(function(bindings) {
                    const list = document.getElementById('bindingsList');
                    list.innerHTML = '';
                    for (const gesture in bindings) {
                        const div = document.createElement('div');
                        div.className = 'cheat-item';
                        div.innerHTML = `<div class="cheat-gesture">${gesture}</div><div class="cheat-action">${bindings[gesture]}</div>`;
                        list.appendChild(div);
                    }
                });
            }
        }

        // Custom Macro Recorder Flow
        const btnRecordMacro = document.getElementById('btnRecordMacro');
        const macroName = document.getElementById('macroName');
        const macroActionType = document.getElementById('macroActionType');
        const macroActionValue = document.getElementById('macroActionValue');
        const macroStatus = document.getElementById('macroStatus');
        
        btnRecordMacro.addEventListener('click', function() {
            const name = macroName.value.trim();
            const type = macroActionType.value;
            const value = macroActionValue.value.trim();
            if (!name || !value) {
                alert("Please fill out both Macro Name and Action Value!");
                return;
            }
            if (window.pywebview && pywebview.api) {
                pywebview.api.start_recording_macro(name, type, value).then(function() {
                    macroStatus.innerText = "Recording... Move your hand now!";
                    let pollInterval = setInterval(function() {
                        pywebview.api.get_active_macro_recording_status().then(function(status) {
                            if (!status.is_recording) {
                                clearInterval(pollInterval);
                                macroStatus.innerText = "Custom macro recorded successfully!";
                                macroName.value = '';
                                macroActionValue.value = '';
                            } else {
                                macroStatus.innerText = `Recording... Frame ${status.buffer_len}/${status.max_len}`;
                            }
                        });
                    }, 150);
                });
            }
        });

        // Ledger Logs visually rendered
        const ledgerTableBody = document.getElementById('ledgerTableBody');
        const btnExportLedger = document.getElementById('btnExportLedger');
        
        function fetchLedger() {
            if (window.pywebview && pywebview.api) {
                pywebview.api.get_privacy_ledger().then(function(entries) {
                    ledgerTableBody.innerHTML = '';
                    // Show last 30 log lines
                    entries.reverse().slice(0, 30).forEach(entry => {
                        const row = document.createElement('tr');
                        const ts = new Date(entry.timestamp * 1000).toLocaleString();
                        const duration = entry.duration ? (entry.duration.toFixed(1) + "s") : "-";
                        const event = entry.event === "session_start" ? "Session Start" : "Session Stop";
                        row.innerHTML = `<td>${ts}</td><td>${duration}</td><td>${event}</td>`;
                        ledgerTableBody.appendChild(row);
                    });
                });
            }
        }
        btnExportLedger.addEventListener('click', function() {
            if (window.pywebview && pywebview.api) {
                pywebview.api.export_privacy_ledger().then(function(success) {
                    if (success) {
                        alert("Privacy Ledger exported successfully.");
                    }
                });
            }
        });

        // Pause/Calibrate hooks
        const btnPause = document.getElementById('btnPause');
        btnPause.addEventListener('click', function() {
            if (window.pywebview && pywebview.api) {
                pywebview.api.toggle_pause().then(function(is_paused) {
                    updateStatus(is_paused);
                });
            }
        });

        const btnCalibrate = document.getElementById('btnCalibrate');
        btnCalibrate.addEventListener('click', function() {
            if (window.pywebview && pywebview.api) {
                pywebview.api.trigger_calibration();
            }
        });

        function updateStatus(is_paused) {
            const badge = document.getElementById('statusBadge');
            if (is_paused) {
                badge.innerText = "Paused";
                badge.className = "status-badge status-paused";
                btnPause.innerText = "Resume";
                btnPause.className = "btn-primary";
            } else {
                badge.innerText = "Active";
                badge.className = "status-badge status-active";
                btnPause.innerText = "Pause";
                btnPause.className = "btn-secondary";
            }
        }
        
        window.updateStatusExternally = updateStatus;
    </script>
</body>
</html>
"""

import sys
import threading

class SettingsAPI:
    """JS-to-Python bridge API exposed to pywebview settings window."""
    
    def __init__(self, engine) -> None:
        self.engine = engine
        self.win = None

    def get_current_settings(self) -> Dict[str, Any]:
        """Exposes current engine configs to web client."""
        return {
            "sensitivity": float(self.engine.calibrator.x_max - self.engine.calibrator.x_min),  # proxy mapping range
            "smoothing": float(self.engine.cursor_filter.beta),
            "launch_at_login": self._check_login_status(),
            "is_paused": bool(self.engine.is_paused),
            "dwell_enabled": bool(self.engine.dwell_tracker.enabled),
            "dwell_duration": float(self.engine.dwell_tracker.dwell_time_ms),
            "fatigue_enabled": bool(self.engine.fatigue_tracker.enabled),
            "active_profile": str(self.engine.active_profile_name)
        }

    def update_sensitivity(self, val: float) -> None:
        """Modifies calibration sensitivity limits in real time."""
        logger.info(f"UI Sensitivity update: {val}")
        center_x = (self.engine.calibrator.x_min + self.engine.calibrator.x_max) / 2.0
        center_y = (self.engine.calibrator.y_min + self.engine.calibrator.y_max) / 2.0
        
        new_half_range_x = 0.3 / val
        new_half_range_y = 0.3 / val
        
        self.engine.calibrator.x_min = max(0.0, center_x - new_half_range_x)
        self.engine.calibrator.x_max = min(1.0, center_x + new_half_range_x)
        self.engine.calibrator.y_min = max(0.0, center_y - new_half_range_y)
        self.engine.calibrator.y_max = min(1.0, center_y + new_half_range_y)
        
        # Save change
        self.engine.calibrator.save_calibration()

    def update_smoothing(self, val: float) -> None:
        """Updates One-Euro Filter beta coefficient in real time."""
        logger.info(f"UI Smoothing update: {val}")
        self.engine.cursor_filter.beta = val
        self.engine.config.actions.cursor_smoothing_factor = val
        from airtouch.config.loader import save_config
        save_config(self.engine.config, self.engine.config_path)

    def update_dwell_settings(self, enabled: bool, duration_ms: float) -> None:
        """Updates Dwell accessibility settings in real time."""
        logger.info(f"UI Dwell update: enabled={enabled}, duration={duration_ms}")
        self.engine.dwell_tracker.enabled = enabled
        self.engine.dwell_tracker.dwell_time_ms = duration_ms

    def update_fatigue_settings(self, enabled: bool) -> None:
        """Updates Fatigue tracker activation state in real time."""
        logger.info(f"UI Fatigue update: enabled={enabled}")
        self.engine.fatigue_tracker.enabled = enabled

    def get_profiles(self) -> list:
        """Lists available yaml profile names."""
        profiles_dir = self.engine.profiles_dir
        if os.path.exists(profiles_dir):
            return [f.split('.')[0] for f in os.listdir(profiles_dir) if f.endswith('.yaml')]
        return ["default", "presentation"]

    def switch_profile(self, profile_name: str) -> None:
        """Switches active gesture binding profile."""
        logger.info(f"UI switch profile: {profile_name}")
        self.engine._load_profile(profile_name)

    def get_profile_bindings(self, profile_name: str) -> dict:
        """Fetches binding actions map for a given profile."""
        import yaml
        profile_path = os.path.join(self.engine.profiles_dir, f"{profile_name}.yaml")
        if os.path.exists(profile_path):
            try:
                with open(profile_path, "r") as f:
                    data = yaml.safe_load(f) or {}
                    return data.get("bindings", {})
            except Exception:
                pass
        return self.engine.controller.DEFAULT_BINDINGS

    def start_recording_macro(self, name: str, act_type: str, act_val: str) -> None:
        """Begins recording custom gesture trajectory."""
        self.engine.macro_manager.start_recording(name, act_type, act_val)

    def get_active_macro_recording_status(self) -> dict:
        """Polls current recording status for UI countdown display."""
        is_rec = self.engine.macro_manager.recording_name is not None
        buf_len = len(self.engine.macro_manager.recording_buffer)
        max_len = self.engine.macro_manager.max_len
        return {"is_recording": is_rec, "buffer_len": buf_len, "max_len": max_len}

    def get_privacy_ledger(self) -> list:
        """Reads local append-only SHA-256 hash privacy ledger."""
        log_path = self.engine.privacy_ledger.log_path
        entries = []
        if os.path.exists(log_path):
            try:
                import json
                with open(log_path, "r") as f:
                    for line in f:
                        if line.strip():
                            entries.append(json.loads(line))
            except Exception as e:
                logger.error(f"Failed to read privacy ledger: {e}")
        return entries

    def export_privacy_ledger(self) -> bool:
        """Triggers system save dialog to export local ledger to user path."""
        if self.win:
            import webview
            import shutil
            file_path = self.win.create_file_dialog(
                webview.SAVE_DIALOG, 
                file_types=('JSON Lines (*.jsonl)', 'All files (*.*)'), 
                save_filename='privacy_ledger_export.jsonl'
            )
            if file_path:
                src_path = self.engine.privacy_ledger.log_path
                if os.path.exists(src_path):
                    try:
                        shutil.copyfile(src_path, file_path)
                        logger.info(f"Ledger exported to: {file_path}")
                        return True
                    except Exception as e:
                        logger.error(f"Failed to export ledger: {e}")
        return False

    def toggle_pause(self) -> bool:
        """Toggles tracking pause safeguard status."""
        self.engine.is_paused = not self.engine.is_paused
        logger.info(f"UI Toggle Pause: {self.engine.is_paused}")
        return self.engine.is_paused

    def trigger_calibration(self) -> None:
        """Minimizes settings window and launches guided calibration flow."""
        logger.info("UI triggered Calibration flow.")
        def calibration_runner():
            from airtouch.config.calibration import run_guided_calibration
            run_guided_calibration(self.engine.config_path)
            self.engine.calibrator.load_calibration()
            
        threading.Thread(target=calibration_runner, daemon=True).start()

    def update_launch_at_login(self, enable: bool) -> None:
        """Configures launching at system startup."""
        logger.info(f"UI Launch-at-login update: {enable}")
        startup_file = os.path.expanduser("~/Library/LaunchAgents/com.airtouch.startup.plist")
        if sys.platform == "darwin":
            if enable:
                try:
                    os.makedirs(os.path.dirname(startup_file), exist_ok=True)
                    with open(startup_file, "w") as f:
                        f.write("<plist>Launch At Login Stub</plist>")
                except Exception as e:
                    logger.error(f"Failed to write startup plist: {e}")
            else:
                if os.path.exists(startup_file):
                    try:
                        os.remove(startup_file)
                    except Exception as e:
                        logger.error(f"Failed to remove startup plist: {e}")
        elif sys.platform == "win32":
            pass

    def _check_login_status(self) -> bool:
        """Inspects if launch at startup is active."""
        if sys.platform == "darwin":
            return os.path.exists(os.path.expanduser("~/Library/LaunchAgents/com.airtouch.startup.plist"))
        return False
