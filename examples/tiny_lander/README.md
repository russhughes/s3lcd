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
mpremote cp examples/configs/t-dongle-s3/tft_config.py examples/configs/t-dongle-s3/tft_buttons.py examples/tiny_lander/tinylander.py :
mpremote exec "import tinylander"
```

At the board REPL, `import tinylander` starts the first game. Press Ctrl-C
to exit. Call `tinylander.main()` to play again in the same session. After
a board reset, use the import again.

To run from RAM with an existing board configuration, use
`mpremote run examples/tiny_lander/tinylander.py`. Press Ctrl-C to exit.
The PNG above is a screenshot. The game draws the scenery and ship in code.

## Controls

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
and the ship must be within two rotation steps (11.25 degrees) of upright.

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
