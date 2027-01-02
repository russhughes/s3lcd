# Using s3pad with s3lcd

[gamepad_monitor.py](gamepad_monitor.py) shows live Xbox controller input
on an ESP32-S3 display. The **s3pad** driver handles Bluetooth Low Energy
(BLE) and decodes the input. **s3lcd** draws the controls and diagnostics.

Tested with a LilyGO T-Display-S3 LCD running MicroPython 1.29.0 with
s3lcd and an Xbox Wireless Controller model 1708 running firmware 5.23.6.0.

## Install s3pad

Use the single-file **s3pad v0.2** driver with polling-based connections.
Keep a matching checkout alongside s3lcd. If both repositories share an
owner and host, run these commands from the s3lcd root in a POSIX shell.

```sh
origin=$(git remote get-url origin)
origin=${origin%.git}
git clone --depth 1 "${origin%/s3lcd}/s3pad.git" ../s3pad
```

Alternatively, place the new driver at `../s3pad/s3pad.py`. The installer
copies only that file for controller support. It includes the BLE driver
and `s3pad.Decoder`. Upgrade the monitor and Xbox launchers with the
driver so they can use `pad.state` and polling-based connections.

For a manual install, run this from the s3lcd root to copy the driver.
Then copy your chosen example and its display configuration.

```sh
mpremote connect /dev/ttyACM0 cp ../s3pad/s3pad.py :
```

## Monitor compatibility

The monitor centers the controls and scales them together so the stick
rings stay circular. It adjusts the font size and uses extra screen height
for diagnostics. On round panels, it keeps the controls inside the bezel.

The monitor needs a **visible area of at least 160 × 80 pixels**. The
128 × 128 boards and the 320 × 40 T-Touch-Bar are too small. The s3lcd
installer offers the monitor on these 16 board profiles.

| Display (pixels) | Board profiles |
| --- | --- |
| 160 × 80 | `t-dongle-s3` |
| 240 × 240 | `esp32-s3-lcd-1.28`, `esp32-s3-touch-lcd-1.54` |
| 280 × 240 | `esp32-s3-touch-lcd-1.69` |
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
display configuration and `s3pad.py` to the board, then starts the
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

To switch controllers or replace a stale bond, stop the running example
with **Ctrl-C**. Hold Pair until the logo flashes rapidly, then run this
at the board REPL. Release the controls once connected.

```python
import time
import s3pad

with s3pad.Gamepad(reconnect=False) as pad:
    pad.pair()
    while not pad.poll():
        if pad.state == "failed":
            print(pad.error)
            break
        time.sleep_ms(10)
    else:
        print("Controller ready")
```

Call `pair()` once. The next poll starts fresh pairing. The previous
bond stays saved until the driver stores its replacement. Restart the
monitor or game after pairing. Use `s3pad.Gamepad().forget()` only to
erase the shared bond for the monitor and all Xbox games.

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
A to print the left stick position or Menu to exit. It retries automatically
after a disconnect.

```python
import time
import s3pad

with s3pad.Gamepad() as pad:
    while True:
        if pad.poll():
            if pad.pressed(s3pad.MENU):
                break
            if pad.pressed(s3pad.A):
                print("Left stick", pad.lx, pad.ly)
        elif pad.state == "failed":
            print(pad.error)
            break
        time.sleep_ms(16)
```

Call `poll()` once per frame, including while disconnected. It advances
connection setup, retries after three seconds and returns true when input
is ready. Check `pad.state` for prompts. A quick tap can produce both a
press and a release during one frame.

| API | Meaning |
| --- | --- |
| `pad.lx`, `pad.ly`, `pad.rx`, `pad.ry` | Signed axes from −32768 to 32767, positive right and down, with a center dead zone |
| `pad.lt`, `pad.rt` | Independent triggers from 0 to 1023 |
| `pad.held(s3pad.LEFT)` | Left on the D-pad or left stick |
| `pad.hat` | Physical D-pad only, 0 at rest and 1–8 clockwise from up |
| `pad.connected`, `pad.ready` | BLE link subscribed and neutral input received, respectively |

The driver owns the MicroPython BLE interrupt handler. Use one session at
a time. Leaving the `with` block calls `pad.close()`. By default the driver
stores the bond in ESP32 nonvolatile storage (NVS). Use
`s3pad.Gamepad(persist=False)` for a session without a saved bond.
The driver adds no encryption at rest. Treat board backups as sensitive.

For a playable example, see [Roids with Xbox controls](../roids/roids_xbox.py).
Run it from the s3lcd repository root using the same saved controller.

```sh
python3 utils/examples.py --board t-display-s3 --port /dev/ttyACM0 --run roids --gamepad xbox
```
