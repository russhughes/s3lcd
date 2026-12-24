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
Keep the s3pad checkout next to s3lcd and run this from the s3lcd root.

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

Keep the `s3pad` and `s3lcd` checkouts side by side. The Xbox launcher was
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

1. Hold the Xbox Pair button until the logo flashes rapidly, then release it.
2. Wait for **Retry in 3s**. Hold the **board's RIGHT button (GPIO 14)**
   for two seconds. The Xbox D-pad cannot trigger this shortcut.
3. Release RIGHT when **Pair Xbox** appears. If you miss the prompt,
   wait for the next retry.
4. At **Connected**, release all controls to resume play.

A short press leaves automatic retries enabled. A failed scan keeps the
previous saved bond. A successful pairing replaces it. Use normal power-on
next time.

On other boards, exit with Ctrl-C and follow the [monitor's instructions
for clearing the saved bond](../gamepad/README.md#pair-and-reconnect).
Then start Xbox Roids again with the controller in pairing mode.

## Files on the board

The uploader includes `roids_core.py` for both launchers. If you copy files
manually, put the launcher and `roids_core.py` together at the board's root
and provide the board's `tft_config.py`.

- **Board controls** use `tft_buttons.py` with a `Buttons` class except on the T-Embed, which uses `tft_rotary.py`.
- **Xbox controls** require `s3pad.py`, `controllers/__init__.py` and
  `controllers/xbox.py`. Preserve the `controllers` directory. The launcher
  uses the firmware's `vga1_8x8` font and also needs `tft_buttons.py` on the
  T-Display-S3 for the recovery button.

To add a different controller, import `roids_core` and call
`roids_core.main(buttons)`. Provide `left`, `right`, `fire`, `thrust` and
`hyper` attributes. Each input's `value()` returns 0 when active and 1
when idle. Set unused attributes to 0. If the object defines
`poll(display)`, the game calls it before advancing each frame. See
[Controls in roids_xbox.py](roids_xbox.py) for an example.
