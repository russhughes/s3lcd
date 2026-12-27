# Guition ESP32-4848S040C_I

The board uses a 480×480 ST7701S display, GT911 capacitive touch, 16 MB
flash and 8 MB octal PSRAM. The UART REPL runs at 115200 baud through
the board's USB-to-serial bridge. Native USB is disabled because GPIO19
and GPIO20 carry touch and display signals.

## Upgrade from v0.10.1 or v0.10.2

The new 10 MHz default is in the board profile. With one Guition connected,
run these commands from the repository root to update the profile and
restart the board. Keep your existing firmware and touch driver.

```sh
mpremote fs cp examples/configs/esp32-4848s040c_i/tft_config.py :
mpremote reset
```

## Upgrade from v0.9.0

**Breaking change in s3lcd v0.10.0.** Keep using the dedicated firmware.
The board now loads [tft_config.py](../../examples/configs/esp32-4848s040c_i/tft_config.py)
and [tft_touch.py](../../examples/configs/esp32-4848s040c_i/tft_touch.py)
from the device filesystem. The previous image froze `tft_config` and `gt911`.

1. Back up your files, especially customized configurations and startup scripts.
2. For an upgrade without erasing flash, copy the two files below before
   flashing. Update `from gt911 import GT911` to
   `from tft_touch import Touch as GT911` to keep existing constructor calls.
   Replace `gt911.GT911(...)` with `Touch(...)` if importing `Touch` directly.
3. If you erase flash, copy both files after flashing and before restoring
   your application. If imports fail at startup, interrupt the program over
   UART and repeat the copy. Reset the board after updating files.

To roll back, restore the v0.9.0 firmware and application together.
Back up and move newer configuration files out of the device root so
they cannot override the older frozen modules.

## Install

From the repository root, set `PORT` to your USB-to-serial device.
For a fresh installation, use the matching example installer to flash,
copy both modules and run the color test. The v0.9.0 installer skips them.

```sh
PORT=/dev/ttyUSB0
python3 utils/examples.py --board esp32-4848s040c_i --port "$PORT" --flash --run color_test
```

Omit `--flash` if the matching firmware is installed. With `--flash`
alone, the installer writes only the firmware. To install the board files
manually, use

```sh
PORT=/dev/ttyUSB0
CONFIG=examples/configs/esp32-4848s040c_i
mpremote connect "$PORT" fs cp "$CONFIG/tft_config.py" "$CONFIG/tft_touch.py" :
mpremote connect "$PORT" exec 'import tft_config; from tft_touch import Touch'
```

## Build

With ESP-IDF 5.5.1 activated, a MicroPython v1.29.0 checkout alongside
s3lcd, and the MicroPython submodules and mpy-cross built, run from the
s3lcd root directory.

```sh
make firmware
```

Set `MICROPY_DIR` to use another MicroPython checkout. Intermediate files
go in `build/ESP32_4848S040C_I/`. After a successful build, Make copies the
[combined firmware image](../../firmware/ESP32_4848S040C_I/firmware.bin)
to `firmware/ESP32_4848S040C_I/firmware.bin`. Flash it at offset 0.
Back up existing firmware and files before flashing.
The common fonts and helpers remain frozen. Install the board files separately.

If you previously built v0.9.0, use a fresh build directory for the
upgrade. MicroPython can reuse a cached `frozen_content.c` after modules
are removed from a manifest. That can leave the old display and touch
drivers in the image. Choose an unused directory, for example

```sh
make firmware BUILD="$PWD/build/guition-upgrade"
```

On the current image, `tft_config.py` and `tft_touch.py` come from the
device filesystem. You can update them without rebuilding the firmware.

## Check the panel

```sh
mpremote connect /dev/ttyUSB0 run examples/configs/esp32-4848s040c_i/test_display.py
```

Expect red, green and blue bars from left to right, a white border and
a white dot at the upper left. Touch draws white dots and prints coordinates.
Ctrl-C stops the test and turns off the backlight.

For a rotated display, use the same rotation (0 through 3) for
`tft_config.config(rotation)` and `Touch(rotation=rotation)`. If you call
`tft.rotation(n)` later, set `touch.rotation = n` too.

[Mini Mahjong](../../examples/mahjong/) uses the GT911 touchscreen and
RGB dirty tracking to play six layouts and resume saved games.

## Incorrect colors in gradients

Keep the ST7701S pixel format command at `0x3A, 0x60` as in Guition’s
reference initialization. The panel uses its 18-bit input layout with the
board’s 16 connected RGB data lines. The framebuffer and artwork remain
RGB565. Setting the panel to `0x50` can turn teal gradients into bright
blue with abrupt green patches. Copy the updated `tft_config.py` and
reset the board to correct the colors in every application.

## Sideways drift during redraws

Use the dedicated Guition firmware from s3lcd v0.10.1 or later and copy
the updated [tft_config.py](../../examples/configs/esp32-4848s040c_i/tft_config.py)
to the device root. Reset the board after copying. Earlier configurations
leave the buffers disabled even on new firmware.

The profile defaults to two 10-line bounce buffers at 10 MHz. These use
19,200 bytes of internal RAM to keep RGB data flowing while the CPU
accesses PSRAM. Both zero-copy drawing and dirty tracking use this setting.
At 10 MHz, each refresh takes about 26.3 ms, giving applications more time
to draw than the 21.9 ms available at 12 MHz. To restore the v0.10.2 timing
with bounce buffers, call `tft_config.config(freq=12_000_000)`.

To check support explicitly, call `tft_config.config(bounce_buffer_lines=10)`.
If the panel still drifts, try `tft_config.config(freq=8_000_000)` with
the same buffers. Older firmware without bounce buffer support defaults
to direct scanout at 8 MHz. For the original direct scanout timing use
`tft_config.config(freq=12_000_000, bounce_buffer_lines=0)`.

## Double buffering

`tft_config.config()` enables double buffering to reduce tearing. Use
`tft_config.config(double_buffer=False)` for lower memory use and faster
updates to a single panel buffer. Both modes preserve the drawing buffer.

Run the moving bar test and watch for breaks in the vertical edges.
The test prints the average update rate before turning off the backlight.

```sh
mpremote connect /dev/ttyUSB0 run examples/configs/esp32-4848s040c_i/test_buffers.py
```

To test a quarter turn, set `rotation=1` or `rotation=3` in the final
`main()` call. On a 240 MHz Guition with a 10 MHz pixel clock, this test
averaged 37.9 updates per second at rotation 0 and 19.0 at rotations
1, 2 and 3 over 72 frames with double buffering enabled. Rotation 0 uses
GDMA for the copy to the panel buffer. Other orientations use CPU rotation.
The test includes drawing and `show()`. The panel refreshes at about 38 Hz.

## Zero-copy drawing

For animation at rotation 0, use `tft_config.config(zero_copy=True)`.
This enables two panel buffers and saves the 450 KiB drawing buffer.
Each call to `show()` switches the drawing surface to the other buffer.
Redraw the whole scene or keep separate state for each buffer. For example,
this loop paints a new background before drawing the next frame.

```python
import s3lcd
import tft_config

display = tft_config.config(zero_copy=True)
try:
    display.init()
    for i in range(600):
        display.fill(s3lcd.BLACK)
        display.fill_rect(abs(i * 4 % 832 - 416), 0, 64, 480, s3lcd.CYAN)
        display.show()
finally:
    tft_config.deinit(display)
```

To benchmark partial updates, set the last line of `test_buffers.py` to
`main(zero_copy=True)`. It clears both buffers at startup and tracks the
previous bar position separately in each one. A 360-frame run on the
Guition averaged 38.0 updates per second at rotation 0.

## Incremental drawing with dirty tiles

At rotation 0, `dirty_tracking=True` keeps both panel buffers in sync after
each swap. The example draws one circle at a time. All three remain visible
until the display is turned off.

```python
from time import sleep_ms
import s3lcd
import tft_config

display = tft_config.config(dirty_tracking=True)
try:
    display.init()
    display.fill(s3lcd.BLACK)
    for i, color in enumerate((s3lcd.RED, s3lcd.GREEN, s3lcd.BLUE)):
        display.fill_circle(80 + i * 160, 240, 32, color)
        display.show()
        sleep_ms(800)
finally:
    tft_config.deinit(display)
```

Run `main(dirty_tracking=True)` in `test_buffers.py` to move the bar using
a single previous position. This reached 38.0 updates per second over 360
frames. A full-screen fill followed by a tracked swap measured 19.0 updates
per second. Leave tracking off when redrawing the entire screen every frame.

## Software scrolling

For continuous scrolling, use `tft_config.config(zero_copy=True)` at
rotation 0 with dirty tracking off. Draw and present the first frame,
then call [`scroll_dma()`](../../README.md#dma-scrolling) **before**
drawing each new frame's content. It reads the last displayed image and
overwrites the drawing buffer.

The Guition sustained 38.0 frames per second in tests of 144 consecutive
one-pixel shifts left, right, up, down and diagonally up-left, including
`show()`. The first DMA call used about 3.4 KiB of internal RAM. Run
the [scrolling graph](../../examples/configs/esp32-4848s040c_i/test_scroll_dma.py)
to measure scrolling with new content drawn every frame.

```sh
mpremote connect /dev/ttyUSB0 run examples/configs/esp32-4848s040c_i/test_scroll_dma.py
```

With the default buffered `tft_config.config()`, both methods shift the
current drawing buffer. They preserve edits made since the last `show()`.
The [buffered benchmark](../../examples/scroll_dma.py) measured 72 one-pixel
shifts left with black fill at rotation 0 and a 10 MHz pixel clock.

| Method | Shift time | FPS including `show()` | Extra framebuffer |
| --- | ---: | ---: | ---: |
| [`scroll()`](../../README.md#software-scrolling) | 20.75 ms | 25.4 | None |
| `scroll_dma()` | 16.30 ms | 28.4 | 450 KiB |

[`show_scroll_dma()`](../../README.md#show-and-scroll) presents the current frame
and prepares the next drawing buffer. On RGB it runs the two operations
sequentially. It can present the first frame itself, even in zero-copy mode.
Draw the new edge after each call, then use `show()` to present the last frame.

At rotation 0, two 72-frame runs per method gave the following averages for
a one-pixel left shift with black fill at 10 MHz.

| RGB configuration | `show()` then `scroll_dma()` | `show_scroll_dma()` |
| --- | ---: | ---: |
| Default double buffering | 28.58 FPS | 28.60 FPS |
| Zero-copy, dirty tracking off | 37.70 FPS | 37.70 FPS |

Use `scroll()` when memory is tight. In dirty-tracked mode, use `scroll()`
and expect a full buffer copy after each swap because every tile is dirty.

## Hardware

The [board configuration](../../examples/configs/esp32-4848s040c_i/tft_config.py)
uses three-wire SPI for startup and a 10 MHz RGB565 bus for pixels. The default
configuration uses one drawing buffer and two panel buffers, each 450 KiB
(1,350 KiB total). Call `tft_config.deinit(tft)`
when done to stop scanout. The configuration leaves the relays alone.

Pin assignments and timings follow the
[ESPHome Guition board configuration](https://devices.esphome.io/devices/guition-esp32-s3-4848s040/).
