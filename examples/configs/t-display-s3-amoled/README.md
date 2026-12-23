# LilyGO T-Display-S3 AMOLED

Use this setup for the **1.91-inch, 240 × 536 RM67162** board. The
[170 × 320 T-Display-S3 LCD](../t-display-s3/) uses a different
controller and parallel bus. Check the model before copying a configuration.

## Display a test pattern

Follow the [firmware installation instructions](../../../README.md#installing-firmware)
if you are starting with a factory board.

1. For the 16 MiB flash board with 8 MiB octal PSRAM, use the
   [s3lcd firmware with QSPI support](../../../firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin).
   Flash the combined image at offset `0x0`. Skip flashing if this firmware
   is already installed. To build it yourself, see [ESP32-S3 builds](../../../README.md#esp32-s3-builds).
2. From the repository root, copy the board configuration to the device.
   Replace `/dev/ttyACM0` with your serial port. This replaces any existing
   `tft_config.py` on the device.

   ```sh
   mpremote connect /dev/ttyACM0 fs cp examples/configs/t-display-s3-amoled/tft_config.py :
   ```

3. Save this example as `bars.py` on your computer.

   ```python
   import time
   import tft_config

   display = tft_config.config(rotation=tft_config.WIDE)
   display.init()
   try:
       width = display.width() // 4
       colors = (0xF800, 0x07E0, 0x001F, 0xFFFF)
       for i, color in enumerate(colors):
           display.fill_rect(i * width, 0, width, display.height(), color)
       display.show()
       time.sleep(5)
   finally:
       tft_config.deinit(display)
   ```

4. Run the example. The display should show four equal vertical bars in
   red, green, blue and white from left to right.

   ```sh
   mpremote connect /dev/ttyACM0 run bars.py
   ```

Use `tft_config.TALL` (rotation 0) for 240 × 536 portrait or
`tft_config.WIDE` (rotation 1) for 536 × 240 landscape. Rotations 2 and 3
reverse those orientations. The [button configuration](tft_buttons.py) uses GPIO 0 and GPIO 21.
On touch versions GPIO 21 can be the touch interrupt. Check the pinout
before assigning that pin to a button. For a two-button example, see
[Mini Mahjong](../../mahjong/README.md#t-display-s3-amoled).

## QSPI wiring and startup

The [board configuration](tft_config.py)
uses SPI host 2 at 40 MHz. These connections are on the board.

| Signal | ESP32-S3 GPIO | Driver setting |
| --- | --- | --- |
| Clock | 47 | `sck=47` |
| Chip select | 6 | `cs=6` |
| D0 | 18 | `mosi=18` |
| D1, D2, D3 | 7, 48, 5 | `quad_pins=(7, 48, 5)` in that order |
| Panel reset | 17 | `reset=17` on `ESPLCD` |
| Panel power (V2.0) | 38 | Driven high before initialization |
| Tearing effect (TE) | 9 | Panel output, unused by this configuration |

According to [LilyGO’s pinout](https://github.com/Xinyuan-LilyGO/LilyGo-AMOLED-Series),
GPIO 38 enables display power on V2.0 and drives the green LED on V1.0.
The AMOLED has no separate backlight. If the screen stays dark, check
that the installed `tft_config.BOARD` is `"t-display-s3-amoled"` and that
GPIO 38 is high on V2.0. If `SPI_BUS` rejects `quad_pins`, check the firmware
version and use the image linked above.

The RM67162 uses D0 for command headers and all four lines for pixel data.
Set `dc=-1` because GPIO 7 carries D1. The configuration uses
`swap_color_bytes=True` for RGB565 pixels and `inversion_mode=False`.

## QSPI clock and performance

The tested 1.91-inch board displayed the color bars, text, border and fine
lines correctly at both 40 and 80 MHz. The AMOLED pixel layout can make
fine edges difficult to judge by eye. At 80 MHz, the edges of the final
test pattern also looked correct under a microscope.

To try 80 MHz, change
`pclk=40_000_000` to `pclk=80_000_000` in [tft_config.py](tft_config.py)
and copy it to the board. Restore the 40 MHz default if you see artifacts
or the display stops updating.

The [scrolling benchmark](../../scroll_dma.py) timed 72 full-screen updates
per method at 536 × 240. Each scroll shifts the image one pixel left with
black fill. The first two scrolling methods call `show()` after the shift.
[`show_scroll_dma()`](../../../README.md#show-and-scroll) presents the
current frame while preparing the next shift. The panel refreshes independently.

| QSPI clock | `show()` alone | `scroll()` + `show()` | `scroll_dma()` + `show()` | `show_scroll_dma()` |
| --- | ---: | ---: | ---: | ---: |
| 40 MHz | 65.23 FPS | 43.83 FPS | 44.63 FPS | 61.62 FPS |
| 80 MHz | 112.79 FPS | 60.95 FPS | 62.60 FPS | 81.41 FPS |

## Brightness and shutdown

The configuration follows the [LilyGO factory QSPI startup sequence](https://github.com/Xinyuan-LilyGO/T-Display-S3-AMOLED/blob/main/examples/factory/rm67162.cpp)
and runs it three times with a lower final brightness. Each pass wakes the panel, selects RGB565, sets brightness to
zero, turns on the display and sets the desired brightness.

To change startup brightness, edit the last `0x51` command in `_INIT` in
`tft_config.py`. Change `(b"\x51\xb0",)` to `(b"\x51\x80",)` for a dimmer
display. The second byte ranges from `0x00` (dark) to `0xFF` (maximum).
Keep the earlier `(b"\x51\x00",)` entry. Copy the edited configuration
back to the board and rerun the example.

`tft_config.deinit(display)` releases the bus and buffers. To also hold the
panel in reset and drive GPIO 38 low, use
`tft_config.deinit(display, display_off=True)`.
