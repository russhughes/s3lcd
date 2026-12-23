# Guition ESP32-4848S040C_I

The board uses a 480×480 ST7701S display, GT911 capacitive touch, 16 MB
flash and 8 MB octal PSRAM. The UART REPL runs at 115200 baud through
the board's USB-to-serial bridge. Native USB is disabled because GPIO19
and GPIO20 carry touch and display signals.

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
The board manifest includes `tft_config` and `gt911`.

## Check the panel

```sh
mpremote connect /dev/ttyUSB0 run examples/configs/esp32-4848s040c_i/test_display.py
```

Expect red, green and blue bars from left to right, a white border and
a white dot at the upper left. Touch draws white dots and prints coordinates.
Ctrl-C stops the test and turns off the backlight.

For a rotated display, use the same rotation (0 through 3) for
`tft_config.config(rotation)` and `GT911(rotation)`. If you call
`tft.rotation(n)` later, set `touch.rotation = n` too.

[Mini Mahjong](../../examples/mahjong/) uses the GT911 touchscreen and
RGB dirty tracking to play six layouts and resume saved games.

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
`main()` call. On a 240 MHz Guition with a 12 MHz pixel clock, this test
averaged 45.5 updates per second at rotation 0 and 22.8 at rotations
1, 2 and 3 over 72 frames with double buffering enabled. Rotation 0 uses
GDMA for the copy to the panel buffer. Other orientations use CPU rotation.
The test includes drawing and `show()`. The panel refreshes at about 45.6 Hz.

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
previous bar position separately in each one. A 1,440-frame run on the
Guition averaged 45.6 updates per second at rotation 0.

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
a single previous position. This reached 45.6 updates per second on the
Guition. A full-screen fill followed by a tracked swap measured 15.2 updates
per second. Leave tracking off when redrawing the entire screen every frame.

## Software scrolling

For continuous scrolling, use `tft_config.config(zero_copy=True)` at
rotation 0 with dirty tracking off. Draw and present the first frame,
then call [`scroll_dma()`](../../README.md#dma-scrolling) **before**
drawing each new frame's content. It reads the last displayed image and
overwrites the drawing buffer.

The Guition sustained 45.6 frames per second in tests of 144 consecutive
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
shifts left with black fill at rotation 0 and a 12 MHz pixel clock.

| Method | Shift time | FPS including `show()` | Extra framebuffer |
| --- | ---: | ---: | ---: |
| [`scroll()`](../../README.md#software-scrolling) | 16.83 ms | 29.3 | None |
| `scroll_dma()` | 16.30 ms | 30.4 | 450 KiB |

[`show_scroll_dma()`](../../README.md#show-and-scroll) presents the current frame
and prepares the next drawing buffer. On RGB it runs the two operations
sequentially. It can present the first frame itself, even in zero-copy mode.
Draw the new edge after each call, then use `show()` to present the last frame.

At rotation 0, two 72-frame runs per method gave the following averages for
a one-pixel left shift with black fill at 12 MHz.

| RGB configuration | `show()` then `scroll_dma()` | `show_scroll_dma()` |
| --- | ---: | ---: |
| Default double buffering | 30.43 FPS | 30.39 FPS |
| Zero-copy, dirty tracking off | 45.65 FPS | 45.64 FPS |

Use `scroll()` when memory is tight. In dirty-tracked mode, use `scroll()`
and expect a full buffer copy after each swap because every tile is dirty.

## Hardware

The [board configuration](../../examples/configs/esp32-4848s040c_i/tft_config.py)
uses three-wire SPI for startup and a 12 MHz RGB565 bus for pixels. The default
configuration uses one drawing buffer and two panel buffers, each 450 KiB
(1,350 KiB total). Call `tft_config.deinit(tft)`
when done to stop scanout. The configuration leaves the relays alone.

Pin assignments and timings follow the
[ESPHome Guition board configuration](https://devices.esphome.io/devices/guition-esp32-s3-4848s040/).
