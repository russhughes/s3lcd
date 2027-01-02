# Roids

Rotate the ship, fire at asteroids and use thrust to dodge the fragments.
Hyperspace moves the ship to a random location and stops its drift. Clear
the screen and two new asteroids appear.

Choose a launcher based on how you want to play. Both use the same game loop.

| Program | Purpose |
| --- | --- |
| [roids.py](roids.py) | Play with the board's controls. Bluetooth stays off. |
| [roids_xbox.py](roids_xbox.py) | Play with an Xbox Wireless Controller over Bluetooth Low Energy (BLE) using s3pad. |
| [roids_core.py](roids_core.py) | Draw the game, move the ship and asteroids, and handle collisions. Importing this module alone does not start a game. |
| [roids_touch.py](roids_touch.py) | Draw the four touch controls and translate taps and drags into game actions. |
| [roids_tilt.py](roids_tilt.py) | Provide tilt steering, thrust, automatic fire and BOOT hyperspace for the round Waveshare ESP32-S3-LCD-1.28. The board launcher loads it automatically on this model. |

## Install and play

Use a board running [s3lcd firmware](../../firmware/) and a computer with
`mpremote` installed. Run the commands from the **s3lcd repository root**.
Replace `/dev/ttyACM0` with your serial port. Add `--dry-run` to preview the
files without connecting to the board.

### Board controls

The T-Track maps all five actions. To install and start the game, run

```sh
python3 utils/examples.py --board t-track --port /dev/ttyACM0 --run roids
```

For another board, change `--board` to its configuration name. Check its
`tft_buttons.py` in [configs](../configs/) for available actions.

### Two-button controls

The T-Display-S3 LCD and both T-QT Pro variants share these controls.
Run the command for your board. Use `t-qt-pro` for the 4 MiB FN4R2 or
`t-qt-pro-n8` for the 8 MiB N8.

```sh
python3 utils/examples.py --board t-display-s3 --run roids
python3 utils/examples.py --board t-qt-pro --run roids
python3 utils/examples.py --board t-qt-pro-n8 --run roids
```

The ship fires automatically. Hold either button to rotate or both together
to thrust without turning. Release both to coast. This mode has no
hyperspace. Use [Xbox controls](#xbox-controls) for manual fire, simultaneous
steering and thrust, and hyperspace. Assigning a fire, thrust or hyperspace
pin in `tft_buttons.py` switches the launcher to the custom mapping.

### LilyGO T-Dongle-S3

```sh
python3 utils/examples.py --board t-dongle-s3 --run roids
```

The ship fires automatically and turns slowly while BOOT is released.
When the nose points where you want to go, hold BOOT to stop turning
and accelerate. Release BOOT to coast and resume turning. Tap for a
short burst of thrust. This mode has no hyperspace.

### Touch controls

Run the command for your board. Use the dedicated s3lcd firmware on the Guition.
The BOX-Lite requires the [Xbox launcher](#xbox-controls).

```sh
python3 utils/examples.py --board esp32-s3-box --run roids
python3 utils/examples.py --board esp32-4848s040c_i --run roids
python3 utils/examples.py --board t-hmi --run roids
python3 utils/examples.py --board t-display-s3-pro --run roids
python3 utils/examples.py --board t-rgb --run roids
python3 utils/examples.py --board esp32-s3-touch-lcd-1.54 --run roids
python3 utils/examples.py --board esp32-s3-touch-lcd-1.69 --run roids
python3 utils/examples.py --board wt32-sc01-plus --run roids
```

Hold **LEFT** or **RIGHT** to rotate, **THRUST** to accelerate or **FIRE** to
shoot repeatedly. Slide between controls or lift your finger to coast.
Touch play has no hyperspace.

The game tracks one contact at a time. Use a GamePad to turn and
thrust simultaneously. The buttons sit below the playfield. On the round
[H583](#lilygo-t-rgb-h583), they sit closer together to clear the bezel.

**T-HMI compatibility.** Touch is now the default. To play with external
GROVE switches, the installer still includes [tft_buttons.py](../configs/t-hmi/tft_buttons.py).
Run these lines at the REPL after installation.

```python
import roids_core, tft_buttons
roids_core.main(tft_buttons.Buttons())
```

### LilyGO T-Embed

Run this from the s3lcd root with the original T-Embed connected.

```sh
python3 utils/examples.py --board t-embed --run roids
```

Turn the wheel to rotate the ship one step per click. Hold the center
switch for thrust and keep turning to steer while accelerating. Release
to coast. The ship fires automatically. Use [Xbox controls](#xbox-controls)
for manual fire and hyperspace. The installer copies
[tft_rotary.py](../configs/t-embed/tft_rotary.py) for wheel control.

### LilyGO T-RGB H583

Use the [touch controls](#touch-controls) on the [H583](../../README.md#lilygo-t-rgb-h583)
or add `--gamepad xbox` for the [GamePad launcher](#xbox-controls).
Touch play uses a 368-pixel circle above the buttons. GamePad play
uses the full circle.

Objects wrap across the circle. Asteroids start at one-third speed and
reach normal speed over 12 seconds. Shots travel at most 240 pixels.
The game uses dirty tracking to update moving objects without copying
the entire 480 × 480 frame.

### Waveshare ESP32-S3-LCD-1.28

```sh
python3 utils/examples.py --board esp32-s3-lcd-1.28 --port /dev/ttyACM0 --run roids
```

Hold the screen face up. Tap firmly or press and release rear BOOT.
Stay still during HOLD LEVEL to set neutral. The QMI8658 hardware detector
uses the FIRM preset and accepts only Z-axis taps. Detection stops during
play and leaves Timer 0 available.
After calibration a three-second countdown gives you time to get ready.
The first two asteroids appear near the rim. Asteroids start at one-third
speed and gradually reach normal speed over 12 seconds. Steering and
automatic fire respond at the usual rate.

- Tilt left to turn right or right to turn left, as in TinyLander.
  Return to neutral to stop turning.
- Lift the edge closest to you to increase thrust. Lower it to neutral
  to coast. The ship fires automatically while alive.
- Press BOOT for one hyperspace jump. Release before jumping again.
  The ship respawns at the center after a collision.

Objects wrap to the opposite side of the circle. For manual installation
include [roids_tilt.py](roids_tilt.py) and
[tft_tilt.py](../configs/gc9a01/tft_tilt.py) with the usual board files.
Append `--gamepad xbox` for manual fire and Xbox controls without tilt.

### Xbox controls

Place the [s3pad v0.2 driver](../gamepad/README.md#install-s3pad) at
`../s3pad/s3pad.py` relative to the s3lcd root. The Xbox launcher was
tested with an Xbox Wireless Controller model 1708 running BLE firmware
5.23.6.0. To install and start it on the T-Display-S3, run

```sh
python3 utils/examples.py --board t-display-s3 --port /dev/ttyACM0 --run roids --gamepad xbox
```

1. On first use, turn on the Xbox controller and hold the small Pair
   button near its USB port until the logo flashes rapidly. Release Pair.
   Keep only one controller in pairing mode.
2. When **Connected** appears, release all buttons and triggers and center
   both sticks. If the game is still waiting, move a stick and let go.
3. On later runs, power on with the Xbox logo button. Roids shares its
   saved bond with the [gamepad monitor](../gamepad/README.md).

## Controls

| Action | [T-Track](../configs/t-track/tft_buttons.py) | [T-Display-S3 LCD](../configs/t-display-s3/tft_buttons.py) and [T-QT Pro](../configs/t-qt-pro/tft_buttons.py) | Xbox |
| --- | --- | --- | --- |
| Rotate left | Roll left | Left (GPIO 0) | D-pad or left stick left |
| Rotate right | Roll right | Right (GPIO 14 on LCD, GPIO 47 on T-QT Pro) | D-pad or left stick right |
| Fire | BOOT | Automatic | Hold A to repeat |
| Thrust | Roll up | Both buttons | Hold B |
| Hyperspace | Roll down | Unassigned | Tap X once per jump |

With Xbox controls you can turn, thrust and fire together. Up to eight missiles can be in flight.
Shots can cross an edge but travel at most 75% of the shorter display
dimension, capped at 240 pixels. On the round Waveshare the maximum
range is 180 pixels.

## Restart from the MicroPython REPL

Press **Ctrl-C** to exit. With the files installed, use the command for
your launcher. The first import starts the game. MicroPython caches that
import, so call `main()` to play again in the same session.

| Controls | First launch or after reset | Play again after Ctrl-C |
| --- | --- | --- |
| Board | `import roids` | `roids.main()` |
| Xbox | `import roids_xbox` | `roids_xbox.main()` |

## Adjust game speed

Displays with a shorter side of 128 pixels or less start at half speed.
Larger displays keep the original speed. The setting scales ship movement,
turning, asteroid motion, missile travel and firing rate. The game still
checks the controls every frame.

After pressing **Ctrl-C**, restart with a multiplier from `0.25` to `1.0`.

```python
roids.main(speed=0.75)       # Three-quarter speed with board controls
```

For GamePad play, use `roids_xbox.main(speed=0.75)`. Use `1.0` for the
original speed or omit `speed` to return to the default. To change the
default for both launchers, set `ROIDS_SPEED = 0.75` in the board's
`tft_config.py`. The installer replaces that file on each upload.

## Reconnect or re-pair the Xbox

If the controller powers off, Roids pauses before advancing the next frame.
Power it on normally and release all controls to resume the same game.
Roids retries a failed connection after three seconds.

### After pairing with another device

The board can still remember a bond that the controller no longer accepts.
If normal power-on fails on a **T-Display-S3**, you can replace the bond
without quitting the game.

1. Hold the controller’s Pair button until the logo flashes rapidly, then release it.
2. Wait for **Retry in 3s**. Hold the **board's RIGHT button (GPIO 14)**
   for two seconds. The Xbox D-pad cannot trigger this shortcut.
3. Release RIGHT when **Pair GamePad** appears. If you miss the prompt,
   wait for the next retry.
4. At **Connected**, release all controls to resume play.

A short press leaves automatic retries enabled. A failed scan keeps the
previous saved bond. A successful pairing replaces it. Use normal power-on
next time.

On other boards, exit with Ctrl-C and follow the
[pairing recovery instructions](../gamepad/README.md#pair-and-reconnect).
After pairing succeeds, restart Xbox Roids and power on normally.

## Files on the board

**Manual installation.** Choose one row. Copy every file in that row to
the board's root directory.
Get the `tft_*` files from [your board's configuration folder](../configs/).
Then run the command in the last column at the MicroPython REPL.

| Controller | Files to copy | Start the game |
| --- | --- | --- |
| Board buttons, external switches or T-Track trackball | [roids.py](roids.py)<br>[roids_core.py](roids_core.py)<br>`tft_config.py`<br>`tft_buttons.py` | `import roids` |
| Guition touch (dedicated firmware) | [roids.py](roids.py)<br>[roids_core.py](roids_core.py)<br>[roids_touch.py](roids_touch.py)<br>[tft_config.py](../configs/esp32-4848s040c_i/tft_config.py)<br>[tft_touch.py](../configs/esp32-4848s040c_i/tft_touch.py) | `import roids` |
| ESP32-S3-BOX touch | [roids.py](roids.py)<br>[roids_core.py](roids_core.py)<br>[roids_touch.py](roids_touch.py)<br>[tft_config.py](../configs/esp32_s3_box/tft_config.py)<br>[tft_touch.py](../configs/esp32_s3_box/tft_touch.py) | `import roids` |
| T-HMI touch | [roids.py](roids.py)<br>[roids_core.py](roids_core.py)<br>[roids_touch.py](roids_touch.py)<br>[tft_config.py](../configs/t-hmi/tft_config.py)<br>[tft_touch.py](../configs/t-hmi/tft_touch.py) | `import roids` |
| T-Display-S3 Pro touch | [roids.py](roids.py)<br>[roids_core.py](roids_core.py)<br>[roids_touch.py](roids_touch.py)<br>[tft_config.py](../configs/t-display-s3-pro/tft_config.py)<br>[tft_touch.py](../configs/t-display-s3-pro/tft_touch.py) | `import roids` |
| T-RGB H583 touch | [roids.py](roids.py)<br>[roids_core.py](roids_core.py)<br>[roids_touch.py](roids_touch.py)<br>[tft_config.py](../configs/t-rgb/tft_config.py)<br>[tft_touch.py](../configs/t-rgb/tft_touch.py) | `import roids` |
| Waveshare ESP32-S3-Touch-LCD-1.54 touch | [roids.py](roids.py)<br>[roids_core.py](roids_core.py)<br>[roids_touch.py](roids_touch.py)<br>[tft_config.py](../configs/esp32-s3-touch-lcd-1.54/tft_config.py)<br>[tft_touch.py](../configs/esp32-s3-touch-lcd-1.54/tft_touch.py) | `import roids` |
| Waveshare ESP32-S3-Touch-LCD-1.69 touch | [roids.py](roids.py)<br>[roids_core.py](roids_core.py)<br>[roids_touch.py](roids_touch.py)<br>[tft_config.py](../configs/esp32-s3-touch-lcd-1.69/tft_config.py)<br>[tft_touch.py](../configs/esp32-s3-touch-lcd-1.69/tft_touch.py) | `import roids` |
| WT32-SC01 Plus touch | [roids.py](roids.py)<br>[roids_core.py](roids_core.py)<br>[roids_touch.py](roids_touch.py)<br>[tft_config.py](../configs/wt32-sc01-plus/tft_config.py)<br>[tft_touch.py](../configs/wt32-sc01-plus/tft_touch.py) | `import roids` |
| T-Embed wheel | [roids.py](roids.py)<br>[roids_core.py](roids_core.py)<br>[tft_config.py](../configs/t-embed/tft_config.py)<br>[tft_rotary.py](../configs/t-embed/tft_rotary.py) | `import roids` |
| Waveshare ESP32-S3-LCD-1.28 tilt | [roids.py](roids.py)<br>[roids_core.py](roids_core.py)<br>[roids_tilt.py](roids_tilt.py)<br>[tft_config.py](../configs/gc9a01/tft_config.py)<br>[tft_buttons.py](../configs/gc9a01/tft_buttons.py)<br>[tft_tilt.py](../configs/gc9a01/tft_tilt.py) | `import roids` |
| Xbox Wireless Controller | [roids_xbox.py](roids_xbox.py)<br>[roids_core.py](roids_core.py)<br>`tft_config.py`<br>`s3pad.py` | `import roids_xbox` |

**Xbox files.** [s3pad v0.2](../gamepad/README.md#install-s3pad) includes
the BLE driver and decoder in `s3pad.py`.
The Xbox launcher uses `roids_core.py` directly. You can leave out `roids.py`
and the tilt modules even on the Waveshare.

**Board exceptions**

- **T-Display-S3 LCD with Xbox** also needs [tft_buttons.py](../configs/t-display-s3/tft_buttons.py) for the pairing recovery button.
- **M5Stack CoreS3** also needs [m5cores3.py](../configs/m5stack-cores3/m5cores3.py) for either launcher.

### Custom controllers

To add a different controller, import `roids_core` and call
`roids_core.main(buttons)`. Provide `left`, `right`, `fire`, `thrust` and
`hyper` attributes. Each input's `value()` returns 0 when active and 1
when idle. Set unused attributes to 0. If the object defines
`poll(display)`, the game calls it before advancing each frame. See
[Controls in roids_xbox.py](roids_xbox.py) for an example.
