# Using s3pad with s3lcd

[gamepad_monitor.py](gamepad_monitor.py) shows live Xbox controller input
on an ESP32-S3 display. The **s3pad** driver handles Bluetooth Low Energy
(BLE) and decodes the input. **s3lcd** draws the controls and diagnostics.

Tested with a LilyGO T-Display-S3 LCD running MicroPython 1.29.0 with
s3lcd and an Xbox Wireless Controller model 1708 running firmware 5.23.6.0.

## Install s3pad

The monitor and Xbox games use **s3pad v0.1.0**. If you already have
that version beside s3lcd, skip the clone step.

Look for the `s3pad` repository under the same account that hosts
`s3lcd`. If you have access to both and your s3lcd origin ends in
`/s3lcd.git`, run these commands from the s3lcd root in a POSIX shell.

```sh
origin=$(git remote get-url origin)
git clone --branch v0.1.0 --depth 1 "${origin%/s3lcd.git}/s3pad.git" ../s3pad
```

For a fork or a different host, use the clone URL from the s3pad project
page in place of `"${origin%/s3lcd.git}/s3pad.git"` above.

Alternatively, download the source archive for tag `v0.1.0` and extract it
beside s3lcd. Rename the extracted directory to `s3pad`. Check that
`s3pad.py` is directly inside that directory before running the installer.

```text
MicroPython/
├── s3lcd/
│   └── examples/gamepad/gamepad_monitor.py
└── s3pad/
    ├── s3pad.py
    └── controllers/
        ├── __init__.py
        └── xbox.py
```

## Monitor compatibility

The monitor centers the controls and scales them together so the stick
rings stay circular. It adjusts the font size and uses extra screen height
for diagnostics. On round panels, it keeps the controls inside the bezel.

The monitor needs a **visible area of at least 160 × 80 pixels**. The
128 × 128 boards and the 320 × 40 T-Touch-Bar are too small. The s3lcd
installer offers the monitor on these 15 board profiles.

| Display (pixels) | Board profiles |
| --- | --- |
| 160 × 80 | `t-dongle-s3` |
| 240 × 240 | `esp32-s3-lcd-1.28` |
| 294 × 126 | `t-track` |
| 320 × 170 | `bpi-centi-s3`, `t-display-s3`, `t-embed` |
| 320 × 240 | `esp32-s3-box`, `esp32-s3-box-lite`, `m5stack-cores3`, `t-hmi` |
| 480 × 222 | `t-display-s3-pro` |
| 480 × 320 | `wt32-sc01-plus` |
| 480 × 480 | `esp32-4848s040c_i`, `t-rgb` |
| 536 × 240 | `t-display-s3-amoled` |

The monitor was tested on a T-Display-S3. Layout checks for all 15
profiles used simulated displays.

Run `python3 utils/examples.py --list` to find your board name. Substitute
it for `t-display-s3` in the monitor command below.

## Install and run the monitor

Connect the board by USB. From the **s3lcd repository root**, run the
following commands with Python 3 and `mpremote` installed. Replace
`/dev/ttyACM0` with the board's port.

```sh
mpremote connect list
python3 utils/examples.py --board t-display-s3 --list
python3 utils/examples.py --board t-display-s3 --port /dev/ttyACM0 --run gamepad_monitor
```

The [example installer](../README.md#example-installer) copies the monitor,
display configuration and three s3pad files to the board, then starts the
monitor. It leaves the firmware intact. Add `--dry-run` to preview the
files. Bulk uploads and tests skip this example.

## Pair and reconnect

1. **First use** — Turn on the Xbox controller. Hold the small Pair button
   near its USB port until the logo flashes rapidly, then release it.
   Keep only one Xbox controller in pairing mode.
2. **Connected** — Release all buttons and triggers and let both sticks
   center. If the display still says *Release controls*, move a stick
   once and let go. The driver waits for a neutral report before enabling input.
3. **Later sessions** — Press the Xbox logo to power on normally. The
   monitor remembers one controller across board resets and retries three
   seconds after a disconnect or connection timeout.

Press **Ctrl-C** in the terminal to release the display and BLE connection.
To restart the installed monitor from the MicroPython REPL, run
`import gamepad_monitor; gamepad_monitor.main()`.

If pairing with another device prevents reconnection, T-Display-S3 users
can [re-pair in Roids](../README.md#re-pair-in-roids-on-the-t-display-s3).
The monitor uses the same saved bond. The RIGHT button shortcut is specific
to Roids.

To switch controllers or replace a stale bond, stop the monitor and run
the following at the board REPL. This removes the saved s3pad bond used
by both the monitor and Roids. Start the monitor again and pair.

```python
import s3pad
s3pad.Gamepad(persist=True).forget()
```

## Read the display

Press **View** (the overlapping squares) to switch pages. These screenshots
show the same recorded input with the left stick pushed left and A+B held.

![Controls showing the left stick, A and B](../../docs/gamepad_monitor.png)
![Diagnostics for the same input](../../docs/gamepad_diagnostics.png)

- **Controls** — The two dots track the sticks. Click a stick to highlight
  its ring. The bars show trigger travel. The D-pad shows physical input
  independently of the left stick. V and M represent View and Menu.
- **Diagnostics** — L and R show raw unsigned X/Y values from 0 to 65535.
  LT and RT range from 0 to 1023. The hexadecimal mask shows the physical
  buttons. PAD shows the D-pad direction. The page also shows total reports,
  reports per second and the model and firmware when available.
- **DROP and BAD** — DROP counts reports discarded when the queue overflows.
  BAD counts rejected reports. If DROP rises, poll more frequently and
  reduce time spent drawing or printing between polls.

## Use s3pad in your own game

After installing the driver, this example runs without a display. Press
A to print the left stick position or Menu to exit. It also exits on
disconnect. The monitor shows how to retry in a loop.

```python
import time
import s3pad

pad = s3pad.Gamepad(persist=True)
try:
    if pad.remembered:
        pad.connect()
    else:
        pad.pair()

    while pad.connected:
        if pad.poll():
            if pad.pressed(s3pad.MENU):
                break
            if pad.pressed(s3pad.A):
                print("Left stick", pad.lx, pad.ly)
        time.sleep_ms(16)
finally:
    pad.close()
```

Call `poll()` once per game frame. It returns immediately and reports
whether input is ready. Use `held()` for continuous actions and `pressed()`
or `released()` for transitions. A short tap can produce both transitions
in one frame.

| API | Meaning |
| --- | --- |
| `pad.lx`, `pad.ly`, `pad.rx`, `pad.ry` | Signed axes from −32768 to 32767, positive right and down, with a center dead zone |
| `pad.lt`, `pad.rt` | Independent triggers from 0 to 1023 |
| `pad.held(s3pad.LEFT)` | Left on the D-pad or left stick |
| `pad.hat` | Physical D-pad only, 0 at rest and 1–8 clockwise from up |
| `pad.connected`, `pad.ready` | BLE link subscribed and neutral input received, respectively |

The driver owns the MicroPython BLE interrupt handler. Use one session at
a time. By default `Gamepad()` keeps keys in RAM. The monitor uses
`persist=True` to store the bond in ESP32 nonvolatile storage (NVS).
The driver adds no encryption at rest. Treat board backups as sensitive.

For a playable example, see [Roids with Xbox controls](../roids/roids_xbox.py).
Run it from the s3lcd repository root using the same saved controller.

```sh
python3 utils/examples.py --board t-display-s3 --port /dev/ttyACM0 --run roids --gamepad xbox
```
