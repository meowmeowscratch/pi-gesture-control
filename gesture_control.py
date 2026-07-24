"""
Pi Gesture Control
==================
Wave your hand to control something. Reads swipe gestures from an
APDS-9960 sensor and sends each one to meow meow scratch.

The sensor has FOUR infrared detectors arranged in a square, plus an
LED that shines invisible light outwards. When your hand passes over,
it reflects that light back -- and because the detectors sit in
different places, they see your hand at slightly different moments.

Swipe left to right and the right-hand detector brightens first. That
ordering is the gesture. It's the same principle as the two beams in
pi-people-counter and the two switches in pi-knob-controller, with four
sensors instead of two.

Setup:
  pip install -r requirements.txt
  export MEOW_API_KEY="your-key"
  python gesture_control.py
"""

# --- Imports ---
import os
import sys
import time
from datetime import datetime, timezone

import board
import busio
# adafruit_apds9960: driver for the APDS-9960 gesture and proximity sensor
from adafruit_apds9960.apds9960 import APDS9960

from meow_sdk import Meow, MeowError, AuthError, RateLimitError

# --- Configuration ---

API_KEY = os.environ.get("MEOW_API_KEY")
if not API_KEY:
    print("Set MEOW_API_KEY environment variable")
    sys.exit(1)

APP = "pi-gesture-control"
ENDPOINT = "gestures"

# The library reports a gesture as a number. This maps those to names,
# and to whatever action you want each to mean.
GESTURE_NAMES = {
    1: "up",
    2: "down",
    3: "left",
    4: "right",
}

# What each gesture should do. Change these to whatever suits the thing
# you're controlling -- they're just labels sent to your API.
GESTURE_ACTIONS = {
    "up": "volume_up",
    "down": "volume_down",
    "left": "previous",
    "right": "next",
}

# Ignore repeat gestures within this many seconds. One hand movement can
# occasionally register twice as your hand leaves the sensor's view.
COOLDOWN_S = 0.6

CHECK_INTERVAL_S = 0.05


def main():
    i2c = busio.I2C(board.SCL, board.SDA)
    sensor = APDS9960(i2c)

    # The sensor can measure colour, proximity and gestures. Gesture
    # detection needs proximity switched on too -- the sensor uses it to
    # know when a hand is close enough to start watching for a swipe.
    sensor.enable_proximity = True
    sensor.enable_gesture = True

    api = Meow(api_key=API_KEY)

    last_gesture_time = 0.0

    print("Gesture control running")
    print("Swipe your hand about 10 cm above the sensor.")
    print("Press Ctrl+C to stop\n")

    try:
        while True:
            # gesture() returns 0 when nothing has happened, or 1-4 for a
            # detected swipe. The library does the hard work of comparing
            # the four detectors for us.
            code = sensor.gesture()

            if code == 0:
                time.sleep(CHECK_INTERVAL_S)
                continue

            now = time.time()
            if now - last_gesture_time < COOLDOWN_S:
                # Too soon after the last one -- almost certainly the same
                # hand movement being seen twice.
                time.sleep(CHECK_INTERVAL_S)
                continue

            last_gesture_time = now

            name = GESTURE_NAMES.get(code, "unknown")
            action = GESTURE_ACTIONS.get(name, "none")

            record = {
                "gesture": name,
                "action": action,
                "detected_at": datetime.now(timezone.utc).isoformat(),
            }

            try:
                api.send(APP, ENDPOINT, record)
                print(f"{name:<6} -> {action}")
            except AuthError as e:
                print(f"API key rejected: {e}")
                if e.hint:
                    print(f"Hint: {e.hint}")
                sys.exit(1)
            except RateLimitError as e:
                print(f"Rate limited: {e}")
            except MeowError as e:
                print(f"Send failed: {e}")
                if e.hint:
                    print(f"Hint: {e.hint}")

            time.sleep(CHECK_INTERVAL_S)
    except KeyboardInterrupt:
        print("\nStopped. Goodbye!")


if __name__ == "__main__":
    main()
