# TinyLander

![TinyLander mid-flight on 135 × 240, 240 × 240, and 320 × 240 displays](tinylander.png)

A vector landing game for MicroPython and s3lcd displays, ported from
the TinyLander example in [st7789_mpy](https://github.com/russhughes/st7789_mpy).

Watch the demo flights or press and release any button to start. A 3, 2, 1
countdown precedes your first flight. Retries start immediately.
On wide screens the demo may launch closer to a distant pad to conserve
fuel.

Land on the green pad with both feet inside its ends. Release all buttons
after touchdown, then press any button to try again.

## Run with s3lcd

Use a display with at least 128 columns and 80 rows. The default orientation
is `tft_config.WIDE`. Below 160 columns the instruments use two rows.
The [s3lcd firmware](../../firmware/) includes the `vga1_8x8` font.

From the repository root, install your board's configuration and the game.
For example, on the T-Dongle-S3 use

```sh
mpremote cp examples/configs/t-dongle-s3/tft_config.py examples/configs/t-dongle-s3/tft_buttons.py examples/tiny_lander/tinylander_core.py examples/tiny_lander/tinylander.py :
mpremote exec "import tinylander"
```

At the board REPL, `import tinylander` starts the first game. Press Ctrl-C
to exit. Call `tinylander.main()` to play again in the same session. After
a board reset, use the import again.

To run from RAM with the board configuration and `tinylander_core.py` installed, use
`mpremote run examples/tiny_lander/tinylander.py`. Press Ctrl-C to exit.
The PNG above is a screenshot. The game draws the scenery and ship in code.

## LilyGO T-Embed

From the s3lcd root, run

```sh
python3 utils/examples.py --board t-embed --run tinylander
```

With the wheel on the right, press and release the center switch to start
or retry. Turn one click per heading step. Hold the switch for thrust.
You can turn and thrust together. Release to cut power. The first flight
starts after the countdown. Turns during the demo and countdown are ignored.

For manual installation, copy [tft_rotary.py](../configs/t-embed/tft_rotary.py)
with the T-Embed display configuration and the two TinyLander files.
The [Xbox launcher](#xbox-controls) leaves the encoder unused.

## LilyGO T-RGB H583

For one-button descent on the [H583](../../README.md#lilygo-t-rgb-h583),
run this from the s3lcd root.

```sh
python3 utils/examples.py --board t-rgb --run tinylander
```

Press and release BOOT to start or retry. The ship starts above the pad.
Hold BOOT to thrust and release it to fall. For steering as well as
thrust, install the [Xbox launcher](#xbox-controls) instead.

```sh
python3 utils/examples.py --board t-rgb --run tinylander --gamepad xbox
```

The 332 × 332 flight area fits inside the 480 × 480 panel. The thrust
bar sits above it and the angle gauge below it. Player flights allow
30% higher touchdown speeds than the demo and up to three steps
(16.875°) from upright. Xbox flights start with 25% less horizontal
drift than the demo. At rotation 0, the game redraws each frame directly
into the idle RGB buffer with `zero_copy=True`.

## Waveshare ESP32-S3-Touch-LCD-1.54

On the [square Waveshare](../../README.md#waveshare-esp32-s3-touch-lcd-154),
hold minus to rotate left or plus to rotate right. Hold both to thrust.

```sh
python3 utils/examples.py --board esp32-s3-touch-lcd-1.54 --run tinylander
```

## Waveshare ESP32-S3-LCD-1.28

From the s3lcd root, run

```sh
python3 utils/examples.py --board esp32-s3-lcd-1.28 --run tinylander
```

For manual installation, copy `tinylander.py` and `tinylander_core.py`
from this folder. Add `tft_config.py`, `tft_buttons.py` and `tft_tilt.py`
from the [round board configuration](../configs/gc9a01/).

Hold the board in a comfortable position with the screen facing up.
Tap the display firmly or press and release rear BOOT to start or retry.
Hold still during HOLD LEVEL to set neutral. The QMI8658 hardware detector
uses the FIRM preset and accepts only Z-axis taps. A double tap counts
as one action. Detection stops during flight and resumes at the retry
prompt. Timer 0 stays available.
Release BOOT before resetting the board.

- Tilt left to rotate right and tilt right to rotate left. Steering
  starts at 10° and stops at 7°. The ship turns one step every three ticks, or every two past 22°.
  Return to neutral to stop turning.
- Lift the bottom edge closest to you to increase thrust. The THR bar fills from
  6° to 26° of pitch relative to neutral. Return to neutral to cut power.
  Partial thrust consumes fuel in proportion to engine power. Steering
  and thrust work together.

The 166 × 166 play area fits inside the circle. Player flights use a
42-pixel pad, 25% less initial drift and 30% higher touchdown speed
limits than the demo. The ship can land within three steps (16.875°)
of upright. The lower gauge shows
ship angle. Green means the ship is upright enough to land. Check both
speed readings too. If tilt is unavailable, the game uses vertical
descent. To request that mode explicitly after Ctrl-C, run
`import tft_buttons` and `tinylander.main(buttons=(tft_buttons.Buttons().button,))`.

## Xbox controls

Follow the [s3pad v0.2 setup guide](../gamepad/README.md#install-s3pad)
to put the driver at `../s3pad/s3pad.py`. From the s3lcd root, run

```sh
python3 utils/examples.py --board t-display-s3 --port /dev/ttyACM0 --run tinylander --gamepad xbox
```

For a manual install, copy `tinylander_core.py`, `tinylander_xbox.py`
and `s3pad.py` to the board root along with your board's `tft_config.py`
and any helpers it imports.

For the first connection, hold the controller’s Pair button until the logo flashes rapidly.
Release all controls after connecting. Press A to start or retry. Steer
with the D-pad or left stick and hold B for thrust. The game pauses on
disconnect. Turn the controller back on and release the controls to resume.

At the REPL use `import tinylander_xbox`, then `tinylander_xbox.main()`
after Ctrl-C. If the controller was paired elsewhere, follow the
[pairing recovery instructions](../gamepad/README.md#pair-and-reconnect).

## Button controls

- **T-Dongle-S3 or one button** — Press and release BOOT to start. The
  lander starts directly above the pad. Hold the button to thrust and
  release to fall. Tap to keep the descent speed green near the ground.
- **Two buttons** — Hold left or right to rotate. Hold both to thrust.
- **Three buttons** — Steer with left and right. The separate thrust
  button lets you fire the engine while turning.
- **No buttons** — The demo repeats automatically.

The game reads active-low pins from `tft_buttons.Buttons()`. You can also
pass initialized pins directly. Use one pin for thrust, two for left and
right, or three for left, right and thrust. Use `buttons=()` to watch the
demo without reading any pins. After exiting the first game with Ctrl-C,
you can restart with custom controls.

```python
tinylander.main(rotation=1, buttons=(left_pin, right_pin, thrust_pin))
```

Each frame includes the terrain, stars, instruments and lander. One
`show()` presents the entire frame, including on double-buffered RGB panels.

## Instruments

- **F** shows remaining fuel as a percentage. Only an empty tank reads 0%.
- **A** shows the smallest gap between the ship and ground in screen pixels.
- **X** and **Y** show speed in screen pixels per tick. Positive values
  mean right and down. The game targets 60 ms per tick. A speed just
  over the limit displays at least one hundredth above the last green
  reading. Speeds of 10 or more use one decimal place to fit the display.
  Landing checks use the full fixed-point speed.

Keep both speeds green as you descend. Upward motion turns **Y** red
because the ship must be level or descending at touchdown. Both feet must be over the pad
and the ship must be within two rotation steps (11.25 degrees) of upright
except on the T-RGB H583 and round Waveshare, which allow three steps.

## Tuning the flight

Set `GRAVITY` and `THRUST` in screen heights per tick squared. Set
`START_VX`, `MAX_SPEED`, `SAFE_VX` and `SAFE_VY` in screen heights per tick.
The game multiplies each value by the display height once at startup.
Using the same scale on both axes keeps thrust aligned with the ship.

Each pixel contains 1,024 fixed-point units. At startup the game rounds
the settings to whole units and prepares all 64 ship orientations, their
collision profiles and thrust vectors. On a 135-pixel-high screen, gravity
adds 41 units to downward speed each tick. Upright thrust subtracts 111.
The game rounds positions to pixels for collision checks and drawing.

## License and credits

Copyright (c) 2026 Russ Hughes. The game code and documentation are
available under the [MIT License](../../LICENSE).

Juan Gallostra’s [midpoint displacement article](https://bitesofcode.wordpress.com/2016/12/23/landscape-generation-using-midpoint-displacement/)
inspired the terrain generator.

The [VGA font](../../modules/vga1_8x8.py) comes from [st7789_mpy](https://github.com/russhughes/st7789_mpy).
