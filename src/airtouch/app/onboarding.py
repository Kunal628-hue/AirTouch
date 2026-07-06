import sys
import os
import time
import webview
import logging

from airtouch.config.permissions import run_permissions_checks
from airtouch.config.calibration import run_guided_calibration

logger = logging.getLogger("AirTouchOnboarding")

ONBOARDING_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AirTouch Onboarding</title>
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
            background: linear-gradient(135deg, #0a1128, #100f24);
            color: #ffffff;
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            overflow: hidden;
        }
        .container {
            width: 90%;
            max-width: 500px;
            background: rgba(255, 255, 255, 0.05);
            backdrop-filter: blur(15px);
            border: 1px solid rgba(255, 255, 255, 0.15);
            border-radius: 20px;
            padding: 35px;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.5);
            text-align: center;
        }
        h1 {
            font-weight: 800;
            font-size: 26px;
            margin-bottom: 10px;
            background: linear-gradient(90deg, #00f2fe, #4facfe);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        p {
            font-size: 14px;
            color: rgba(255, 255, 255, 0.7);
            margin-bottom: 25px;
            line-height: 1.5;
        }
        .step {
            display: flex;
            align-items: center;
            background: rgba(255, 255, 255, 0.03);
            border-radius: 12px;
            padding: 15px;
            margin-bottom: 15px;
            border: 1px solid rgba(255, 255, 255, 0.05);
            text-align: left;
        }
        .step-icon {
            font-size: 24px;
            margin-right: 15px;
        }
        .step-info {
            flex: 1;
        }
        .step-title {
            font-weight: 600;
            font-size: 14px;
            margin-bottom: 4px;
        }
        .step-desc {
            font-size: 11px;
            color: rgba(255, 255, 255, 0.55);
        }
        .step-status {
            padding: 4px 10px;
            border-radius: 8px;
            font-size: 10px;
            font-weight: 600;
            text-transform: uppercase;
        }
        .status-ok {
            background: rgba(0, 242, 254, 0.15);
            color: #00f2fe;
            border: 1px solid #00f2fe;
        }
        .status-missing {
            background: rgba(255, 75, 75, 0.15);
            color: #ff4b4b;
            border: 1px solid #ff4b4b;
        }
        button {
            width: 100%;
            padding: 14px;
            border-radius: 12px;
            border: none;
            font-weight: 600;
            cursor: pointer;
            background: linear-gradient(90deg, #00f2fe, #4facfe);
            color: #0a1128;
            box-shadow: 0 4px 15px rgba(0, 242, 254, 0.3);
            transition: all 0.3s ease;
            margin-top: 10px;
        }
        button:hover {
            opacity: 0.95;
            transform: translateY(-1px);
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>AirTouch Setup Required</h1>
        <p>Before launching the gesture control system, please grant the following system permissions:</p>
        
        <div class="step">
            <div class="step-icon">📹</div>
            <div class="step-info">
                <div class="step-title">Camera Access</div>
                <div class="step-desc">Used to capture hand motions on-device. No frames leave the machine.</div>
            </div>
            <div id="statusCam" class="step-status status-missing">Missing</div>
        </div>

        <div class="step">
            <div class="step-icon">♿</div>
            <div class="step-info">
                <div class="step-title">Accessibility (Input)</div>
                <div class="step-desc">Allows AirTouch to simulate cursor movements and click events.</div>
            </div>
            <div id="statusAcc" class="step-status status-missing">Missing</div>
        </div>

        <button id="btnCheck">Verify Permissions</button>
    </div>

    <script>
        window.addEventListener('pywebviewready', function() {
            runChecks();
        });

        document.getElementById('btnCheck').addEventListener('click', function() {
            runChecks();
        });

        function runChecks() {
            if (window.pywebview && pywebview.api) {
                pywebview.api.check_permissions().then(function(res) {
                    const acc = res.accessibility;
                    const cam = res.camera;
                    
                    const badgeAcc = document.getElementById('statusAcc');
                    const badgeCam = document.getElementById('statusCam');
                    
                    if (acc) {
                        badgeAcc.innerText = "Granted";
                        badgeAcc.className = "step-status status-ok";
                    } else {
                        badgeAcc.innerText = "Missing";
                        badgeAcc.className = "step-status status-missing";
                    }

                    if (cam) {
                        badgeCam.innerText = "Granted";
                        badgeCam.className = "step-status status-ok";
                    } else {
                        badgeCam.innerText = "Missing";
                        badgeCam.className = "step-status status-missing";
                    }
                    
                    if (acc && cam) {
                        // Notify Python that checks passed
                        pywebview.api.on_success();
                    }
                });
            }
        }
    </script>
</body>
</html>
"""

class OnboardingAPI:
    def __init__(self, device_index: int = 0) -> None:
        self.device_index: int = device_index
        self.win = None
        self.success = False

    def check_permissions(self) -> dict:
        """Invokes Python permission check routines."""
        acc, cam = run_permissions_checks(self.device_index)
        return {"accessibility": acc, "camera": cam}

    def on_success(self) -> None:
        """Callback triggered when all checks succeed."""
        self.success = True
        logger.info("Permissions successfully granted. Closing onboarding.")
        if self.win is not None:
            self.win.destroy()

def check_and_run_onboarding(device_index: int = 0, calibration_path: str = "config/calibration.yaml") -> bool:
    """Verifies permissions and configures first-run calibration.
    
    Returns:
        True if all checks pass and we are ready to start tray, False otherwise.
    """
    acc, cam = run_permissions_checks(device_index)
    
    # If permissions are missing, show onboarding guide
    if not (acc and cam):
        logger.warning("Missing permissions. Launching onboarding guide...")
        api = OnboardingAPI(device_index)
        win = webview.create_window(
            "AirTouch Onboarding", 
            html=ONBOARDING_HTML, 
            js_api=api,
            width=500,
            height=460,
            resizable=False
        )
        api.win = win
        
        def on_closing():
            """Called when window is closed — ensure process doesn't linger."""
            if not api.success:
                logger.info("Onboarding window closed without completing. Terminating.")
                os._exit(0)
        
        win.events.closing += on_closing
        webview.start(debug=False)
        
        # If user closed window without success
        if not api.success:
            return False
            
    # Check if first-run calibration is needed
    if not os.path.exists(calibration_path):
        logger.info("Calibration profile missing. Launching auto-calibration flow...")
        run_guided_calibration()
        
    return True

if __name__ == "__main__":
    check_and_run_onboarding()
