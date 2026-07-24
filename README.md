# Pi Gesture Control

Wave your hand to control things. Swipe up, down, left or right over the sensor and each gesture gets
sent to your API — ready to change a track, adjust a light, or flip through a slideshow without
touching anything.

It feels like magic the first time. It isn't: it's four tiny light detectors noticing your hand at
slightly different moments.

## What you'll learn
- How a gesture sensor works — four detectors and some timing
- Why a gesture is a *sequence*, not a single reading
- Why proximity must be enabled for gestures to work
- How the same ordering idea scales from two sensors to four

## What you'll need

### Hardware
- **Raspberry Pi** (any model with GPIO pins)
- **APDS-9960 gesture sensor** — a small I2C board that also does colour and proximity
- **4 × jumper wires**

### Software
- Python 3 (comes pre-installed on your Pi)
- A free meow meow scratch account — sign up at [meowmeowscratch.com](https://meowmeowscratch.com)

## Wiring diagram

```
   APDS-9960                     Raspberry Pi
  ┌─────────┐
  │  VIN    ├──────────────────── Pin 1  (3.3V)
  │  GND    ├──────────────────── Pin 6  (Ground)
  │  SCL    ├──────────────────── Pin 5  (GPIO3 / SCL)
  │  SDA    ├──────────────────── Pin 3  (GPIO2 / SDA)
  └─────────┘
```

| APDS-9960 pin | Raspberry Pi pin | What it does |
|---|---|---|
| VIN | Pin 1 (3.3V) | Power |
| GND | Pin 6 (Ground) | Return path |
| SCL | Pin 5 (GPIO3) | I2C clock |
| SDA | Pin 3 (GPIO2) | I2C data |

Mount it face up with nothing overhanging it. The sensor's view is a cone about 10–20 cm tall; a case
lid or a nearby wall will confuse it.

## Step-by-step setup

### 1. Turn on I2C

```bash
sudo raspi-config
```

**Interface Options** → **I2C** → **Yes**, then `sudo reboot`.

Check with `i2cdetect -y 1` — you should see `39`.

### 2. Wire it up

With the Pi powered off.

### 3. Install the required libraries

```bash
pip install -r requirements.txt
```

**pip** is Python's installer. This fetches **`meow-sdk`** and
**`adafruit-circuitpython-apds9960`**.

### 4. Get your API key

Sign up at [meowmeowscratch.com](https://meowmeowscratch.com), open account settings, copy your key.

> **Which kind of key should you use?** A **platform token** works across every app you own; an **app
> API key** works for one app only. For a Pi left running, use an **app API key**.

### 5. Set your API key

```bash
export MEOW_API_KEY="your-key-here"
```

### 6. Decide what each gesture means

In `gesture_control.py`:

```python
GESTURE_ACTIONS = {
    "up": "volume_up",
    "down": "volume_down",
    "left": "previous",
    "right": "next",
}
```

These are just labels sent to your API. Whatever reads the endpoint decides what to do with them.

### 7. Create your app

See [API setup](#api-setup): an app called `pi-gesture-control` with a collection endpoint called
`gestures`.

### 8. Run it

```bash
python gesture_control.py
```

```
Gesture control running
Swipe your hand about 10 cm above the sensor.

right  -> next
up     -> volume_up
```

**Swipe with a flat hand, deliberately, about 10 cm above.** Too fast, too slow, or too close and
nothing registers — see below.

## Configuration

| Setting | Default | What it does |
|---|---|---|
| `GESTURE_ACTIONS` | see code | What each direction means |
| `COOLDOWN_S` | `0.6` | Ignore repeats within this window |
| `CHECK_INTERVAL_S` | `0.05` | How often to poll the sensor |

## How the code works

1. **Enable proximity and gesture** detection on the sensor.
2. **Poll for a gesture.** The sensor returns 0 for nothing, or 1–4 for a direction.
3. **Ignore repeats** within the cooldown window.
4. **Look up the name and action**, then send it.

### How four detectors become a direction

The sensor has an infrared LED that shines invisible light upward, and **four detectors arranged in a
square** around it — up, down, left and right.

When your hand passes over, it reflects that IR light back down. Because the detectors sit in
different places, they don't see your hand at the same moment:

```
        UP
         ▢
  LEFT ▢ ● ▢ RIGHT        ● = infrared LED
         ▢                 ▢ = detector
       DOWN

  hand swiping →
  RIGHT detector brightens first, then LEFT
```

Swipe left-to-right and the right detector sees your hand first. Swipe the other way and the left one
does. The sensor watches the order and reports a direction.

**Neither detector knows the direction — the sequence does.** That's now the third kit built on this
idea:

| Kit | Sensors | What the ordering reveals |
|---|---|---|
| [pi-people-counter](https://github.com/meowmeowscratch/pi-people-counter) | 2 light beams | In or out |
| [pi-knob-controller](https://github.com/meowmeowscratch/pi-knob-controller) | 2 switches | Clockwise or anticlockwise |
| **pi-gesture-control** | 4 IR detectors | Up, down, left or right |

Once you notice this pattern, you'll design with it. **One sensor gives you a value; two give you a
direction.**

### Why proximity has to be on

`enable_gesture = True` alone isn't enough — you also need `enable_proximity = True`.

The gesture engine is power-hungry, so the sensor doesn't run it constantly. It uses the proximity
detector as a cheap trigger: only when something comes close does it wake up the gesture processing.

Turn proximity off and gestures silently never fire, with no error. It's the most common reason this
project appears not to work.

### Why gestures are fussy

A gesture is a sequence spread over time, and the sensor needs enough frames to see the order:

- **Too fast** — your hand crosses within one reading, so all four detectors change together and
  there's no ordering to read.
- **Too slow** — the sensor times out waiting for the movement to finish.
- **Too close** — you saturate every detector at once, again with no ordering.
- **Too far** — not enough light reflects back to register at all.

About 10 cm, at a normal deliberate swipe speed, works best. It genuinely takes a few tries to find
the rhythm, and that's normal rather than a fault.

## Troubleshooting

| What you see | What it means | How to fix it |
|---|---|---|
| Empty `i2cdetect` grid | Pi can't see the sensor | Check all four wires, especially ground |
| Never detects anything | Proximity not enabled | Confirm `enable_proximity = True` |
| Detects rarely | Swiping too fast or too close | Slow down; move to about 10 cm |
| Wrong directions reported | Sensor rotated | Turn it 90°, or remap `GESTURE_NAMES` |
| One swipe reports twice | Hand seen again on the way out | Increase `COOLDOWN_S` |
| Works indoors, fails by a window | Sunlight contains lots of infrared | Move it out of direct sun |
| Random gestures with nobody there | Something reflective moving nearby | Clear the area above the sensor |

## API setup

1. **Sign up** at [meowmeowscratch.com](https://meowmeowscratch.com) and log in.
2. **Create an app** named exactly `pi-gesture-control`.
3. **Add a collection endpoint** named exactly `gestures`.
4. **Add these fields:**

   | Field name | Type | What it holds |
   |---|---|---|
   | `gesture` | text | `up`, `down`, `left` or `right` |
   | `action` | text | What you mapped it to |
   | `detected_at` | text | When it happened |

## Where to next

- **[pi-knob-controller](https://github.com/meowmeowscratch/pi-knob-controller)** — the same ordering
  trick with two switches instead of four detectors.
- **[pi-people-counter](https://github.com/meowmeowscratch/pi-people-counter)** — and again, with
  light beams across a doorway.
- **[pi-rgb-notifier](https://github.com/meowmeowscratch/pi-rgb-notifier)** — something for your
  gestures to control.
- [meow meow scratch docs](https://meowmeowscratch.com/docs)
- [meow-sdk on GitHub](https://github.com/meowmeowscratch/meow-sdk)
