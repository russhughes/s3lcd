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

### T-Display-S3 LCD

```sh
python3 utils/examples.py --board t-display-s3 --run roids
```

The ship fires automatically. Hold either button to rotate or both together
to thrust without turning. Release both to coast. This mode has no
hyperspace. Use [Xbox controls](#xbox-controls) for manual fire, simultaneous
steering and thrust, and hyperspace. Assigning a fire, thrust or hyperspace
pin in `tft_buttons.py` switches the launcher to the custom mapping.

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

Roids requires an Xbox controller on the [H583](../../README.md#lilygo-t-rgb-h583).
Follow the [s3pad setup guide](../gamepad/README.md#install-s3pad)
and run this from the s3lcd root.

```sh
python3 utils/examples.py --board t-rgb --run roids --gamepad xbox
```

Follow the [Xbox pairing steps](#xbox-controls). Steer with the D-pad or
left stick, hold A to fire, hold B for thrust and tap X for hyperspace.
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

| Action | [T-Track](../configs/t-track/tft_buttons.py) | [T-Display-S3](../configs/t-display-s3/tft_buttons.py) | Xbox |
| --- | --- | --- | --- |
| Rotate left | Roll left | Left (GPIO 0) | D-pad or left stick left |
| Rotate right | Roll right | Right (GPIO 14) | D-pad or left stick right |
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
- **Guition ESP32-4848S040C_I** with dedicated firmware already has `tft_config.py` frozen in firmware. Use the Xbox row and skip that file.

### Custom controllers

To add a different controller, import `roids_core` and call
`roids_core.main(buttons)`. Provide `left`, `right`, `fire`, `thrust` and
`hyper` attributes. Each input's `value()` returns 0 when active and 1
when idle. Set unused attributes to 0. If the object defines
`poll(display)`, the game calls it before advancing each frame. See
[Controls in roids_xbox.py](roids_xbox.py) for an example.
