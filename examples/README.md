# Example Programs

## Choosing an example

1. Find your profile in the [board table](../README.md#supported-devices).
   With the matching firmware installed, start with `color_test` to check
   orientation and colors. Substitute your profile for `t-display-s3` below.
2. Run `--list` to see the default programs and reasons for skipped ones.
   Try `tiny_hello` for small text or [blit_bounce](#images-and-bitmaps)
   for moving graphics. The T-Touch Bar currently offers only `color_test`.
3. For a game, check the [controls](#game-compatibility) before uploading.
   Add `--dry-run` to any install command to preview the files.

Most SPI display profiles default to 40 MHz. The Waveshare ESP32-S3-Touch-LCD-1.54
defaults to 80 MHz. To update an existing installation,
copy the matching `tft_config.py` to the board and reset it. Check moving
graphics as well as static colors. The [T-Embed profile](configs/t-embed/tft_config.py) uses
40 MHz and sets `ASYNC_SPI = True`. Programs can use this flag to select
[full-frame transfers](../README.md#asynchronous-spi-and-i80).
Existing examples that call `show()` still wait for each transfer.

```sh
python3 utils/examples.py --board t-display-s3 --run color_test
python3 utils/examples.py --board t-display-s3 --list
python3 utils/examples.py --board t-display-s3 --run blit_bounce
```

## Game compatibility

Each cell lists the available control options for that game. **Xbox**
provides the full game controls, even when the board's own buttons have
limited functions. A dash means the installer skips that combination.
**Demo** means TinyLander flies automatically without a controller.
The table describes installer support. Hardware testing varies by board.

| Board profile | [Mahjong](mahjong/) | [TinyLander](tiny_lander/) | [Roids](roids/) | [Pinball](#pinball) |
| --- | --- | --- | --- | --- |
| `bpi-centi-s3` | — | 2 buttons / Xbox | Xbox only | 2 buttons |
| `esp32-s3-box` | Touch / Xbox | Demo or Xbox | Touch and manual fire / Xbox | — |
| `esp32-s3-box-lite` | — | Demo or Xbox | Xbox only | — |
| `esp32-s3-lcd-1.28` | Tilt, tap, BOOT / Xbox | Tilt, BOOT / Xbox | Tilt, BOOT / Xbox | — |
| `esp32-s3-touch-lcd-1.54` | Touch / Xbox | 2 buttons / Xbox | Touch and manual fire / Xbox | 2 buttons |
| `esp32-s3-touch-lcd-1.69` | Touch / Xbox | Demo or Xbox | Touch and manual fire / Xbox | — |
| `esp32-4848s040c_i` | Touch / Xbox | Demo or Xbox | Touch and manual fire / Xbox | — |
| `m5stack-atom-s3` | — | External / Xbox | External rotation / Xbox | External |
| `m5stack-cores3` | — | External / Xbox | External rotation / Xbox | External |
| `t-display-s3` | 2 buttons / Xbox | 2 buttons / Xbox | Assisted / Xbox | 2 buttons |
| `t-display-s3-amoled` | 2 buttons / Xbox | 2 buttons / Xbox | Xbox only | 2 buttons |
| `t-display-s3-pro` | Touch / Xbox | 3 buttons / Xbox | Touch and manual fire / Xbox | 2 buttons |
| `t-dongle-s3` | — | BOOT / Xbox | BOOT and auto-fire / Xbox | Both flippers on BOOT |
| `t-embed` | Wheel and press / Xbox | Wheel and press / Xbox | Wheel and auto-fire / Xbox | External |
| `t-hmi` | Touch / Xbox | External / Xbox | Touch or external / Xbox | External |
| `t-qt-pro` | — | 2 buttons / Xbox | Assisted / Xbox | 2 buttons |
| `t-qt-pro-n8` | — | 2 buttons / Xbox | Assisted / Xbox | 2 buttons |
| `t-rgb` | Touch / Xbox | BOOT / Xbox | Touch and manual fire / Xbox | — |
| `t-touch-bar` | — | — | — | — |
| `t-track` | — | Trackball / Xbox | Trackball and BOOT / Xbox | Trackball |
| `wt32-sc01-plus` | Touch / Xbox | 2 inputs / Xbox | Touch and manual fire / Xbox | 2 inputs |

On the [T-Display-S3 LCD and both T-QT Pro variants](roids/README.md#two-button-controls), press either
button to rotate or both to thrust. The ship fires automatically.
For manual fire and hyperspace, use the [Xbox launcher](#roids).

```sh
python3 utils/examples.py --board t-display-s3 --run roids --gamepad xbox
```

- On the **T-RGB H583**, we tested touch Mahjong, BOOT descent and all
  three Xbox games on the 2.1-inch display.
- **External** requires switches on Port A for AtomS3 and CoreS3, or
  GROVE pins for T-Embed Pinball and T-HMI button controls. Check the board's `tft_buttons.py`
  under [configs](configs/) before wiring.
- On the [T-Dongle-S3](roids/README.md#lilygo-t-dongle-s3), release BOOT
  to rotate and hold it to thrust straight ahead. Firing is automatic.
- For Xbox, [install s3pad](gamepad/README.md#install-s3pad) and add
  `--gamepad xbox` to a single `--run mahjong`, `--run tinylander` or
  `--run roids` command. This can enable Roids even when `--list` skips
  its local controls. Bulk uploads and tests omit the Xbox launchers.

## Example installer

[utils/examples.py](../utils/examples.py) replaces `upload-examples.sh` and
`test_examples`. Run the commands below from the repository root with
Python 3.9 or later. You can also use the script's full path from another
directory. Running it without arguments opens the interactive board and
example prompts.

### Choose a board and preview an upload

```sh
python3 utils/examples.py --list
python3 utils/examples.py --board t-display-s3-amoled --list
python3 utils/examples.py --board t-display-s3-amoled --run mahjong --dry-run
```

These commands work offline. The [board table](../README.md#supported-devices)
links to the matching firmware and configuration files. Use `t-qt-pro`
for the 4 MiB FN4R2 and `t-qt-pro-n8` for the 8 MiB N8. The LCD and
AMOLED T-Display-S3 models have separate entries.

Use `t-rgb` for the [LilyGO T-RGB H583](../README.md#lilygo-t-rgb-h583)
with the 2.1-inch half-circle display and FT3267 touch controller.
Use `t-track` for the [LilyGO T-Track display and trackball test](../README.md#lilygo-t-track).

### Upload and run

Install [mpremote](https://docs.micropython.org/en/latest/reference/mpremote.html)
and use `mpremote connect list` to find your port. Replace the example
port with your own, such as `COM7` on Windows. Without `--port` the utility
requires exactly one detected USB serial port. It uses the same port for
every step. Selecting a port does not identify the display model.

```sh
python3 utils/examples.py --board t-dongle-s3 --port /dev/ttyACM0 --run tinylander
python3 utils/examples.py --board esp32-4848s040c_i --port /dev/ttyUSB0 --run mahjong
python3 utils/examples.py --board t-display-s3 --port /dev/ttyACM0 --upload
python3 utils/examples.py --board t-display-s3 --port /dev/ttyACM0 --test
```

| Action | What happens |
| --- | --- |
| `--run NAME` | Install one example and its dependencies, then run it in the foreground. |
| `--upload` | Install all compatible examples and assets. |
| `--test` | Upload once and step through the examples. Press Enter to run, `s` to skip or `q` to quit. |
| `--dry-run` | Print the planned files and actions without invoking tools or accessing the device. |

Press Ctrl-C to stop an active example. Uploads interrupt any program on
the board and replace files with matching names. Back up local
customizations first. Mahjong installs under `/mahjong` and leaves saved
deals alone. The installer uploads `tft_config.py` for every board and
`tft_touch.py` for local touch profiles, including the Guition. CoreS3 gets
its power management helper automatically. With `--flash` alone, install
these files separately before running an application.

The board list reports skipped demos. For example, the bundled NASA
backgrounds, watch faces and full-screen logos do not include 536 × 240
or 480 × 480 versions. Check the [button mappings](../README.md#memory-variants-and-buttons)
for demos that require external controls.

### Xbox gamepad monitor

Follow the [s3pad setup guide](gamepad/README.md#install-s3pad) first.
The [monitor](gamepad/README.md#monitor-compatibility) scales to fit
a visible area of at least 160 × 80 pixels. Xbox games have their own layouts
and can pair directly without the monitor.

The installer reads `../s3pad/s3pad.py` from the s3lcd root. The monitor
is excluded from bulk uploads and tests. The command copies the monitor, display
configuration and single-file s3pad driver. Use the board's USB port.

```sh
python3 utils/examples.py --board t-display-s3 --port /dev/ttyACM0 --run gamepad_monitor
```

Power on a saved Xbox with the logo button. For a first connection, hold
Pair until the light flashes quickly. The monitor saves one bond in ESP32
NVS, retries on disconnect and waits for neutral before displaying input.
To switch controllers or replace a stale bond, follow the
[pairing recovery instructions](gamepad/README.md#pair-and-reconnect).

![Xbox controls with left stick, A and B held](../docs/gamepad_monitor.png)
![Raw values for the same report](../docs/gamepad_diagnostics.png)

View (V) toggles diagnostics. M is Menu. Press a stick inward to highlight
its ring. The D-pad shows the physical hat independently of either stick.
Diagnostics include unsigned axes, triggers, the button mask, total input
reports and reports per second. Model and firmware appear when provided
as text by the controller. Ctrl-C releases the display and BLE session.
The screenshots show a recorded input replayed on the T-Display-S3.

### Optional firmware flashing

Install [esptool](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/esptool/basic-commands.html)
4 or later. Check your model, flash capacity and PSRAM against the board
table. Back up device files before flashing. Only `--flash` writes firmware.

```sh
python3 utils/examples.py --board t-display-s3-amoled --port /dev/ttyACM0 --flash --dry-run
python3 utils/examples.py --board t-display-s3-amoled --port /dev/ttyACM0 --flash --run mahjong
```

The utility checks the local image and requested files before asking you
to type `FLASH`. It writes the combined image at offset 0. Add
`--erase-all` only when you want to erase **all device data**. With no
other action, `--flash` stops after flashing. For combined actions, wait
for MicroPython to restart before continuing. If the port changes, cancel
with Ctrl-C and repeat the upload or run command on the new port without
`--flash`.

### Optional asset compilation

The examples include compiled fonts and sprites. After editing their
Python sources, pass `--mpy-cross PATH` with a compiler matching your
MicroPython version. Temporary output goes under `NOTES/` and is removed
after the upload. The checked-in modules stay unchanged.

```sh
python3 utils/examples.py --board t-display-s3 --run chango --mpy-cross ../micropython/mpy-cross/build/mpy-cross
```

## bitarray.py

    An example using map_bitarray_to_rgb565 to draw sprites


## bitmap_fonts.py

    Cycles through all characters of four bitmap fonts on the display

## chango.py

    Proportional font test for font2bitmap converter.


## Color and text tests

- [calibrate_touch](configs/esp32-s3-touch-lcd-1.54/calibrate_touch.py) fits and
  saves touch settings for the [Waveshare 1.54](../README.md#touch-calibration) and [1.69](../README.md#waveshare-esp32-s3-touch-lcd-169).
  Run `python3 utils/examples.py --board esp32-s3-touch-lcd-1.54 --run calibrate_touch`.
- [color_test](color_test.py) cycles through labeled colors. Check for
  swapped red and blue or upside-down text.
- [tiny_hello](tiny_hello.py) draws greetings with an 8 × 8 font.
- [mono_fonts](mono_fonts/mono_fonts.py) demonstrates the bundled
  Inconsolata fonts at several sizes.

## NASA images and clock

Use `--run nasa_images` for a [slideshow](nasa/nasa_images.py) or
`--run nasa_clock` for a [clock](nasa/nasa_clock.py) over the images.
The installer selects artwork by resolution. The clock's optional
hour and minute button callbacks are commented out by default.

Images courtesy of the [NASA Image and Video Library](https://images.nasa.gov/).
Pacifico is copyright 2018 The Pacifico Project Authors and is distributed
under the [SIL Open Font License 1.1](https://github.com/googlefonts/Pacifico).

## feathers.py

    Smoothly scroll rainbow-colored mirrored random curves across the display.


## hello.py

    Writes "Hello!" in random colors at random locations on the display.


## hershey.py

    Demo program that draws greetings on display cycling thru hershey fonts and colors.

## Images and bitmaps

Use the name in the first column with `--run`. The installer includes
the required image files.

| Example | What it demonstrates |
| --- | --- |
| [blit_bounce](blit_tests/blit_bounce.py) | Decode a JPEG once and move the RGB565 buffer across the edges of the screen. |
| [jpg_bounce](jpg_tests/jpg_bounce.py) | Draw a moving JPEG to check clipping. |
| [jpg_logo](jpg_tests/jpg_logo.py) | Display a full-screen logo where matching artwork exists. |
| [jpg_tests](jpg_tests/jpg_tests.py) | Compare drawing a JPEG from a file, memory and a decoded bitmap. |
| [alien](png_tests/alien.py) | Draw a PNG at random positions. |
| [png_bounce](png_tests/png_bounce.py) | Move a PNG across the edges of the display. |
| [png_write](png_tests/png_write.py) | Save the greeting area as `hello.png` on the board. This replaces any file of that name. |

## Pinball

[Pinball](pinball/pinball.py) uses the tall orientation. On a T-Display-S3,
run this from the s3lcd root.

```sh
python3 utils/examples.py --board t-display-s3 --run pinball
```

Play starts automatically. Use the left and right buttons to move the
corresponding flippers. After Game Over, release both buttons and press
either one to play again. Press Ctrl-C to exit. On the T-Dongle-S3,
BOOT moves both flippers together. See [game compatibility](#game-compatibility)
for boards that require external buttons.

## [Mini Mahjong](mahjong/)

Match 16 pairs across six layouts. Use the touchscreen on the
[Waveshare ESP32-S3-Touch-LCD-1.54](mahjong/README.md#waveshare-esp32-s3-touch-lcd-154) (240 × 240),
[Waveshare ESP32-S3-Touch-LCD-1.69](mahjong/README.md#waveshare-esp32-s3-touch-lcd-169) (280 × 240),
[LilyGO T-RGB H583](mahjong/README.md#lilygo-t-rgb-h583) (480 × 480),
Guition (480 × 480),
ESP32-S3-BOX (320 × 240), T-HMI (320 × 240), T-Display-S3 Pro (480 × 222)
or WT32-SC01 Plus (480 × 320). Two-button controls are available on the
LilyGO T-Display-S3 (320 × 170) or T-Display-S3 AMOLED (536 × 240).
On the [T-Embed](mahjong/README.md#lilygo-t-embed), turn the wheel to move,
press to select and hold to open the menu. On the
[round Waveshare](mahjong/README.md#waveshare-esp32-s3-lcd-128),
tilt to move, tap to select and hold BOOT for the menu.
For [Xbox controls](mahjong/README.md#xbox-controls), add `--gamepad xbox`
to `--run mahjong` on any supported board. The game includes hints, undo,
automatic saves and a scripted test of every layout.

## noto_fonts.py

    Writes the names of three Noto fonts centered on the display
    using the font. The fonts were converted from True Type fonts using
    the font2bitmap utility.


## proverbs.py

    Displays what I hope are chinese proverbs in simplified chinese to test UTF-8 font support.


## Rotary

The [rotary example](rotary.py) displays the original T-Embed's signed
wheel position, last direction, center switch state and press count.

```sh
python3 utils/examples.py --board t-embed --port /dev/ttyACM0 --run rotary
```

After installation, use `import rotary` at the REPL. Press Ctrl-C to stop
and call `rotary.main()` to restart.

For other programs, copy [tft_rotary.py](configs/t-embed/tft_rotary.py)
to the board. It uses hardware pulse counter unit 0 by default. Choose a
different free unit with `Rotary(unit=1)` if needed. Poll every 5–10 ms
to catch short presses. The button must be stable for 20 ms. Rotation
accumulates in hardware between reads. The default is two edges per click.
Use `Rotary(edges=4)` if each click counts twice, or `Rotary(reverse=True)`
to invert the direction.

```python
import time
import tft_rotary

wheel = tft_rotary.Rotary()
try:
    while True:
        steps, pressed = wheel.read()
        if steps:
            print(steps)  # Clockwise is positive.
        if pressed:
            break
        time.sleep_ms(5)
finally:
    wheel.deinit()
```

## [Roids](roids/README.md)

[Touch controls](roids/README.md#touch-controls) use LEFT, RIGHT, THRUST
and FIRE. On the T-HMI, touch is now the default. External switches remain
available through `roids_core.main(tft_buttons.Buttons())`.

On boards with local controls, use `--run roids`. The corresponding REPL
commands are `import roids` and `roids.main()`. Both launchers use [roids_core.py](roids/roids_core.py).
The uploader includes it automatically. If copying files manually, install
it alongside the launcher. The [round Waveshare](roids/README.md#waveshare-esp32-s3-lcd-128)
uses tilt steering and thrust, automatic fire and BOOT for hyperspace.
On the [T-Embed](roids/README.md#lilygo-t-embed), turn to steer and
hold the center switch for thrust. Fire is automatic.

To use the [Xbox
launcher](roids/roids_xbox.py) with the 1708, follow the [s3pad setup instructions](gamepad/README.md#install-s3pad)
and run the [T-Display-S3 example](#game-compatibility) with your board profile.

| Xbox input | Action |
| --- | --- |
| D-pad or left stick, left/right | Rotate |
| A | Fire, hold to repeat |
| B | Thrust |
| X | Hyperspace once per press |

You can turn, thrust and shoot together. Power on a remembered controller
normally. On first use hold Pair until the logo flashes rapidly. Release
all controls to start. If the link drops, the game pauses and retries
automatically. Power the controller on and let the sticks center to resume
the same game. Ctrl-C exits. This mode uses the same board-local bond as
the [monitor](#xbox-gamepad-monitor). At the board REPL, the first
`import roids_xbox` starts the installed game. After Ctrl-C, use
`roids_xbox.main()` to play again. After a reset, use the import again.

### Re-pair in Roids on the T-Display-S3

If you paired the controller with another device, the board may still remember
keys the controller no longer accepts. Try normal power-on first. If the
game stays paused, you can replace the bond without restarting Roids.

1. Hold the controller’s Pair button near the USB port until the logo flashes
   rapidly. Release it. Keep other controllers out of pairing mode.
2. When **Retry in 3s** appears, hold the **board's RIGHT button**
   (GPIO 14) continuously for two seconds. Use the board button, not the
   Xbox D-pad. Release it when **Pair GamePad** appears. If you miss the
   prompt, wait for the next retry.
3. When **Connected** appears, release all controls and center the sticks
   to resume the same game.

Each hold requests one fresh scan. A failed scan leaves the saved bond
in place. Successful pairing updates the bond shared with the monitor.
Use normal power-on next time.

The Xbox option applies only to this single-example launch. The uploader
includes `tft_buttons.py` for recovery on the T-Display-S3. Other boards
keep automatic retries. Regular uploads, tests and the default game do
not start Bluetooth.


## [scroll_dma.py](scroll_dma.py)

Compare in-place and DMA scrolling on a buffered display. The example reports
shift time, frame rate including `show()`, and extra MicroPython heap use.
Use the default buffered configuration for your board. This benchmark runs
directly through mpremote after display setup, outside the installer catalog.

```sh
mpremote run examples/scroll_dma.py
```

## scroll.py

    Smoothly scroll all characters of a font up the display.
    Fonts heights must be even multiples of the screen height (i.e. 8 or 16 pixels high).


## [TinyLander](tiny_lander/)

Land a vector spacecraft on the green pad. Watch the demo, control descent
with one button, or steer and fire the engine with two or three buttons.
On the [T-RGB H583](tiny_lander/README.md#lilygo-t-rgb-h583), press and
release BOOT to start, then hold it for thrust.
On the [T-Embed](tiny_lander/README.md#lilygo-t-embed), press to start, turn to steer and hold for thrust.
On the round Waveshare, tap to start and tilt to steer and control thrust.
TinyLander requires at least 128 × 80 pixels. Both launchers use
`tinylander_core.py`. At the REPL, use `import tinylander` for board
controls. For [Xbox controls](tiny_lander/README.md#xbox-controls),
install with `--run tinylander --gamepad xbox` and use
`import tinylander_xbox`. After Ctrl-C, call `tinylander.main()` or
`tinylander_xbox.main()` to play again.

## tiny_toasters.py

    Flying Tiny Toasters for smaller displays (like the ST7735)

    Uses spritesheet from CircuitPython_Flying_Toasters pendant project
    https://learn.adafruit.com/circuitpython-sprite-animation-pendant-mario-clouds-flying-toasters

    Convert spritesheet bmp to tft.bitmap() method compatible python module using:
        python3 ./sprites2bitmap.py ttoasters.bmp 32 32 4 > ttoast_bitmaps.py


## toasters.py

    Flying Toasters

    Uses spritesheet from CircuitPython_Flying_Toasters pendant project
    https://learn.adafruit.com/circuitpython-sprite-animation-pendant-mario-clouds-flying-toasters

    Convert spritesheet bmp to tft.bitmap() method compatible python module using:
        python3 ./sprites2bitmap.py toasters.bmp 64 64 4 > toast_bitmaps.py


## toasters_jpg.py

    An example using a jpg sprite map to draw sprites on T-Display.  This is an older version of the
    toasters.py and tiny_toasters example.  It uses the jpg_decode() method to grab a bitmap of each
    sprite from the toaster.jpg sprite sheet.

    Youtube video: https://youtu.be/0uWsjKQmCpU

    spritesheet from CircuitPython_Flying_Toasters
    https://learn.adafruit.com/circuitpython-sprite-animation-pendant-mario-clouds-flying-toasters


## watch.py

    Analog Watch Display using jpg for the face and filled polygons for the hands
    Requires face_{width}x{height}.jpg in the same directory as this script. See the create_face.py
    script for creating a face image for a given sized display.

    Previous version video: https://youtu.be/NItKb6umMc4
