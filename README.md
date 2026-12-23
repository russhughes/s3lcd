# s3lcd MicroPython display driver for ESP32-S3

## Overview

s3lcd is a MicroPython C module for ESP32-S3 displays. It uses ESP-IDF’s
`esp_lcd` interfaces for SPI, RM67162 quad SPI, Intel 8080 parallel and
16-bit RGB panels. It builds on [devbis’ st7789_mpy](https://github.com/devbis/st7789_mpy).

**New to s3lcd?** Find your [board and files](#supported-devices), then
follow [Getting started](#getting-started) to draw a test pattern.

This driver is a work in progress. Check your board revision before flashing.

## Contents

- [Features](#features) · [Supported devices](#supported-devices)
- [Getting started](#getting-started) · [Examples](#examples) · [Board-specific notes](#board-specific-notes)
- [Driver API](#driver-api)
  - [Bus configuration](#bus-configuration) · [SPI](#spi_bus) · [I80](#i80_bus) · [RGB](#rgb_bus)
  - [ESPLCD constructor](#esplcd-constructor) · [Custom initialization](#custom-initialization) · [Custom rotations](#custom-rotations)
  - [Display control](#display-control) · [Drawing primitives](#drawing-primitives) · [Text and fonts](#text-and-fonts) · [Images and bitmaps](#images-and-bitmaps)
  - [Software scrolling](#software-scrolling) · [Hardware scrolling](#hardware-scrolling) · [Helper functions](#helper-functions)
- [Building the firmware](#building-the-firmware) · [Acknowledgments](#acknowledgments)

## Features

- RGB565 framebuffer, DMA transfers, rotation and alpha blending
- Lines, rectangles, circles, polygons and bitmap sprites
- Bitmap fonts, converted TrueType fonts and Hershey vector fonts
- JPEG decoding with [TJpgDec](http://elm-chan.org/fsw/tjpgd/00index.html),
  PNG decoding with [pngle](https://github.com/kikuchan/pngle) and
  PNG export with [PNGenc](https://github.com/bitbank2/PNGenc)
- Software scrolling and controller-specific hardware scrolling
- Optional RGB double buffering, direct drawing and dirty tracking

## Supported devices

Choose the **firmware** by flash capacity and PSRAM interface. Choose
**tft_config.py** by display model and wiring. Two boards can use the same
firmware and still need different display configurations.

Each board name links to its `tft_config.py`. The firmware links point to
combined images. The memory links open the hardware specifications.
Dimensions are shown in landscape orientation.

| Board → tft_config.py | Display | Flash / PSRAM (MiB) | Firmware | Other files |
| --- | --- | --- | --- | --- |
| [Banana Pi BPI-Centi-S3](examples/configs/bpi-centi-s3/tft_config.py) | 320 × 170 I80 | [8 / 2 quad](https://docs.banana-pi.org/en/BPI-Centi-S3/BananaPi_BPI-Centi-S3) | [8 MiB](firmware/ESP32_GENERIC_S3/firmware_8MiB.bin) | [Buttons](examples/configs/bpi-centi-s3/tft_buttons.py) |
| [Espressif ESP32-S3-BOX](examples/configs/esp32_s3_box/tft_config.py) | 320 × 240 SPI | [16 / 8 octal](https://components.espressif.com/components/espressif/esp-box) | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [Button template](examples/configs/esp32_s3_box/tft_buttons.py) |
| [Espressif ESP32-S3-BOX-Lite](examples/configs/esp32_s3_box/tft_config.py) | 320 × 240 SPI | [16 / 8 octal](https://components.espressif.com/components/espressif/esp-box-lite) | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [Button template](examples/configs/esp32_s3_box/tft_buttons.py) |
| [Guition ESP32-4848S040C_I](examples/configs/esp32-4848s040c_i/tft_config.py) | 480 × 480 RGB | [16 / 8 octal](boards/ESP32_4848S040C_I/README.md) | [Dedicated](firmware/ESP32_4848S040C_I/firmware.bin) | [GT911](examples/configs/esp32-4848s040c_i/gt911.py) · both frozen |
| [LilyGO T-Display-S3 LCD](examples/configs/t-display-s3/tft_config.py) | 320 × 170 I80 | [16 / 8 octal](https://github.com/Xinyuan-LilyGO/T-Display-S3) | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [Buttons](examples/configs/t-display-s3/tft_buttons.py) |
| [LilyGO T-Display-S3 AMOLED 1.91″](examples/configs/t-display-s3-amoled/tft_config.py) | 536 × 240 QSPI | [16 / 8 octal](https://github.com/Xinyuan-LilyGO/LilyGo-AMOLED-Series) | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [Buttons](examples/configs/t-display-s3-amoled/tft_buttons.py) |
| [LilyGO T-Display-S3 Pro](examples/configs/t-display-s3-pro/tft_config.py) | 480 × 222 SPI | [16 / 8 octal](https://github.com/Xinyuan-LilyGO/T-Display-S3-Pro) | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [CST226SE](examples/configs/t-display-s3-pro/tft_touch.py) · [Buttons](examples/configs/t-display-s3-pro/tft_buttons.py) |
| [LilyGO T-Dongle-S3](examples/configs/t-dongle-s3/tft_config.py) | 160 × 80 SPI | [16 / none](https://wiki.lilygo.cc/products/t-dongle-series/t-dongle-s3/) | [16 MiB](firmware/ESP32_GENERIC_S3/firmware_16MiB.bin) | [Buttons](examples/configs/t-dongle-s3/tft_buttons.py) |
| [LilyGO T-Embed](examples/configs/t-embed/tft_config.py) | 320 × 170 SPI | [16 / 8 octal](https://github.com/Xinyuan-LilyGO/documentation/blob/master/en/products/t-embed-series/t-embed/index.md) | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [Buttons](examples/configs/t-embed/tft_buttons.py) |
| [LilyGO T-HMI](examples/configs/t-hmi/tft_config.py) | 320 × 240 I80 | [16 / octal](https://github.com/Xinyuan-LilyGO/T-HMI) | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [Buttons](examples/configs/t-hmi/tft_buttons.py) |
| [LilyGO T-QT Pro FN4R2](examples/configs/t-qt-pro/tft_config.py) | 128 × 128 SPI | [4 / 2 quad](https://github.com/Xinyuan-LilyGO/T-QT) | [4 MiB](firmware/ESP32_GENERIC_S3/firmware_4MiB.bin) | [Buttons](examples/configs/t-qt-pro/tft_buttons.py) |
| [LilyGO T-QT Pro N8](examples/configs/t-qt-pro/tft_config.py) | 128 × 128 SPI | [8 / none](https://github.com/Xinyuan-LilyGO/T-QT) | [8 MiB](firmware/ESP32_GENERIC_S3/firmware_8MiB.bin) | [Buttons](examples/configs/t-qt-pro/tft_buttons.py) |
| [LilyGO T-Touch Bar LCD](examples/configs/t-touch-bar/tft_config.py) | 320 × 40 SPI | [16 / 8 octal](https://www.lilygo.cc/products/t-touch-bar) | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [FT6336U](examples/configs/t-touch-bar/tft_touch.py) · [Touch test](examples/configs/t-touch-bar/test_touch.py) |
| [LilyGO T-Track](examples/configs/t-track/tft_config.py) | 294 × 126 SPI | [16 / 8 octal](https://lilygo.cc/products/t-track) | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [Trackball](examples/configs/t-track/tft_buttons.py) |
| [M5Stack AtomS3](examples/configs/m5stack-atom-s3/tft_config.py) | 128 × 128 SPI | [8 / none](https://docs.m5stack.com/en/core/AtomS3) | [8 MiB](firmware/ESP32_GENERIC_S3/firmware_8MiB.bin) | [Buttons](examples/configs/m5stack-atom-s3/tft_buttons.py) |
| [M5Stack CoreS3](examples/configs/m5stack-cores3/tft_config.py) | 320 × 240 SPI | [16 / 8 quad](https://docs.m5stack.com/en/core/CoreS3) | [16 MiB](firmware/ESP32_GENERIC_S3/firmware_16MiB.bin) | [Required m5cores3.py](examples/configs/m5stack-cores3/m5cores3.py) · [Buttons](examples/configs/m5stack-cores3/tft_buttons.py) |
| [Waveshare ESP32-S3-LCD-1.28](examples/configs/gc9a01/tft_config.py) | 240 × 240 SPI | [16 / 2 quad](https://docs.waveshare.com/ESP32-S3-LCD-1.28) | [16 MiB](firmware/ESP32_GENERIC_S3/firmware_16MiB.bin) | [BOOT](examples/configs/gc9a01/tft_buttons.py) |
| [WT32-SC01 Plus N16R2](examples/configs/wt32-sc01-plus/tft_config.py) | 480 × 320 I80 | [16 / 2 quad](https://www.seeedstudio.com/WT32-3-5-Inch-Display-p-5542.html) | [16 MiB](firmware/ESP32_GENERIC_S3/firmware_16MiB.bin) | [Buttons](examples/configs/wt32-sc01-plus/tft_buttons.py) |

The [AMOLED guide](examples/configs/t-display-s3-amoled/README.md) covers
display power and brightness. The [Guition guide](boards/ESP32_4848S040C_I/README.md)
includes a touchscreen test.

The generic image names use `SPIRAM_OCT` for octal PSRAM. The other generic
images support quad PSRAM or no PSRAM. Display QSPI and PSRAM type are
independent. Check the exact model if your memory differs from the table.

For example, the **16 MiB** link points to `firmware_16MiB.bin` and
**16 MiB octal** points to `firmware_SPIRAM_OCT_16MiB.bin`.

The [firmware directory](firmware/README.md) also lists images for Unexpected
Maker boards and all generic flash sizes. For an external display, start with
a [configuration](examples/configs/) for the same controller and bus, then
adapt the pins, dimensions, offsets and startup commands to your wiring.

## Getting started

### Precompiled firmware

The [firmware images](firmware/) include the `s3lcd` C module and the Python
fonts and helpers in [modules](modules/). Frozen modules can be imported
directly even though they do not appear in `os.listdir()`.

Run the commands below from the repository root. They use a **T-Display-S3
LCD** on Linux as an example. Replace the port, image and configuration
directory with the ones for your board. If you already have the matching
s3lcd firmware, skip to [display configuration](#display-configuration).

### Installing firmware

Install [esptool](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/esptool/basic-commands.html)
and [mpremote](https://docs.micropython.org/en/latest/reference/mpremote.html)
on your computer. Find the port with `mpremote connect list`. Back up files
you want to keep before flashing. Writing a combined image replaces the
bootloader, partition table and application.

```sh
python3 -m pip install esptool mpremote
mpremote connect list
PORT=/dev/ttyACM0
python3 -m esptool --chip esp32s3 --port "$PORT" flash-id
```

Check the detected flash size against the table. Use the board specifications
to identify PSRAM. If the loader does not respond, hold BOOT, tap RESET and
release BOOT. Flash the **combined** image at offset `0x0`.

```sh
IMAGE=firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin
python3 -m esptool --chip esp32s3 --port "$PORT" write-flash 0x0 "$IMAGE"
```

These commands use esptool 5 syntax. With esptool 4, use `flash_id` and
`write_flash`. Reset the board if it stays in download mode. Check the port
again after reset, especially on native USB boards.

### Display configuration

For a generic image, copy the matching `tft_config.py` to the root of the
device. This replaces any existing copy. **CoreS3** also requires
`m5cores3.py`. **Guition** users with the dedicated image can skip this step.

```sh
PORT=/dev/ttyACM0
CONFIG=examples/configs/t-display-s3
mpremote connect "$PORT" fs cp "$CONFIG/tft_config.py" :
```

For examples that read buttons, copy the matching input file too. Some files
provide sample pin assignments for external buttons. Check the
[board notes](#board-specific-notes) before connecting one.

```sh
mpremote connect "$PORT" fs cp "$CONFIG/tft_buttons.py" :
```

### First display test

Save the following as `bars.py` on your computer. It uses the board's
landscape rotation and scales the bars to the display.

```python
import time
import s3lcd
import tft_config

display = tft_config.config(rotation=tft_config.WIDE)
display.init()
try:
    width, height = display.width(), display.height()
    print(width, height)
    for i, color in enumerate((s3lcd.RED, s3lcd.GREEN, s3lcd.BLUE, s3lcd.WHITE)):
        x = i * width // 4
        display.fill_rect(x, 0, (i + 1) * width // 4 - x, height, color)
    display.show()
    time.sleep(5)
finally:
    tft_config.deinit(display)
```

```sh
mpremote connect "$PORT" run bars.py
```

Expect red, green, blue and white from left to right. The test releases
the display after five seconds. RGB panels stop scanning at that point.
If `import s3lcd` fails, check the firmware. If `import tft_config` fails,
check the copied files. A dark screen with no Python error can mean the
configuration is for a different panel.

## Examples

Use [utils/examples.py](utils/examples.py) to select a board and install
the configuration, example and assets together. With s3lcd firmware already
installed, try the following from the repository root.

```sh
python3 utils/examples.py --list
python3 utils/examples.py --board t-display-s3-amoled --list
python3 utils/examples.py --board t-display-s3-amoled --port /dev/ttyACM0 --run mahjong
```

Use `--dry-run` to inspect the files without connecting. The
[example installer guide](examples/README.md#example-installer) covers
firmware flashing, bulk uploads and interactive testing.

Run [Hello](examples/hello.py) or the [color test](examples/color_test.py)
after installing the configuration. Press Ctrl-C to stop a running example.

```sh
mpremote connect "$PORT" run examples/hello.py
```

See the [example catalog](examples/README.md) for more programs.
[Tiny Lander](examples/tiny_lander/) and [Mini Mahjong](examples/mahjong/)
have their own instructions for controls, supported screens and assets.

## Board-specific notes

### LilyGO T-Display-S3 AMOLED

The 1.91-inch AMOLED and the 1.9-inch LCD share the same 16 MiB octal
firmware. The AMOLED uses an RM67162 over QSPI and the LCD uses an ST7789
over I80. Use `CONFIG=examples/configs/t-display-s3-amoled` for the AMOLED.
See the [AMOLED setup guide](examples/configs/t-display-s3-amoled/README.md)
for power, brightness, pin assignments and the display test. The Plus and
Lite models have different hardware.

### Guition ESP32-4848S040C_I

The [dedicated image](firmware/ESP32_4848S040C_I/firmware.bin) includes
`tft_config` and `gt911`. Use the USB-to-serial bridge, often `/dev/ttyUSB0`.
The [Guition guide](boards/ESP32_4848S040C_I/README.md) covers touch rotation,
RGB timing, buffering and a panel test.

### LilyGO T-Display-S3 Pro

The [Pro configuration](examples/configs/t-display-s3-pro/tft_config.py)
drives the ST7796U over 40 MHz SPI. The visible area starts 49 pixels
into the controller RAM. Use `tft_config.WIDE` for 480 × 222 landscape
and pass the same rotation to the [touch driver](examples/configs/t-display-s3-pro/).
[Mini Mahjong](examples/mahjong/README.md#t-display-s3-pro) uses the touchscreen.

### LilyGO T-Touch Bar LCD

This configuration supports the original backlit model with two GC9D01N
LCDs. LilyGO also sells an AMOLED version with different controllers.
The LCDs share a 40 MHz SPI bus, reset on GPIO15 and backlight on GPIO48.
The [vendor driver](https://github.com/Xinyuan-LilyGO/T-Touch_Bar/tree/85c418abc47400be284a86de2a5c631a577dcd79/lib/T-0.99TFT/src)
and [Flow_image example](https://github.com/Xinyuan-LilyGO/T-Touch_Bar/blob/85c418abc47400be284a86de2a5c631a577dcd79/example/Flow_image/Flow_image.ino)
show the register settings and panel order.

Use the linked firmware with `dual_cs` support. With `tft_config.WIDE`,
draw into one 320 × 40 framebuffer. The physical seam falls between
columns 159 and 160. `show()` sends each panel in one transfer. Keep
`dma_rows=160` to avoid stray pixels along the edges. The test below cycles
through all four rotations and finishes in landscape with a yellow border
around each screen. The installer copies both `tft_config.py` and
`tft_touch.py`. The final command starts a 30-second drawing test.

```sh
python3 utils/examples.py --board t-touch-bar --port /dev/ttyACM0 --run color_test
mpremote connect /dev/ttyACM0 run examples/configs/t-touch-bar/test_display.py
mpremote connect /dev/ttyACM0 run examples/configs/t-touch-bar/test_touch.py
```

The [FT6336U driver](examples/configs/t-touch-bar/tft_touch.py) polls
I²C address `0x38` on SDA GPIO10 and SCL GPIO11. It enables the strip on
GPIO39 and resets it on GPIO9. Pass `i2c=bus` to share an existing bus and
`reset=False` to skip the reset.

```python
import tft_config
from tft_touch import Touch

touch = Touch(rotation=tft_config.WIDE)
point = touch.read()
if point is not None:
    x, y = point
```

Set `touch.rotation` to the display rotation whenever it changes.
`read()` returns the first contact in display pixels, or `None` on release
or in the physical gap. For a continuous slider across both panels, use
`read_raw()`. It returns native `(x, y)` coordinates regardless of rotation,
or `None` on release. The long axis runs from 0 to 359. Values 160 through
199 span the gap.

### LilyGO T-Track

Use the 16 MiB octal firmware linked above with the
[JD9613 configuration](examples/configs/t-track/tft_config.py). It enables
the shared display and trackball supply on GPIO4 and runs SPI at 40 MHz.
The pin assignments follow LilyGO's
[schematic](https://github.com/Xinyuan-LilyGO/T-Track/blob/fd79525cd7aa7af71cf46aecbf3e8cb7d909cfa8/schematic/LilyGo-T-Track.pdf)
and [factory example](https://github.com/Xinyuan-LilyGO/T-Track/tree/fd79525cd7aa7af71cf46aecbf3e8cb7d909cfa8/examples/factory).
SCK, MOSI, DC, RESET and CS use GPIOs 5, 6, 7, 8 and 9 respectively.
The panel stays in its native 126 × 294 orientation. Use `tft_config.WIDE`
for 294 × 126 landscape.

After flashing, install both configuration files and check the display
and trackball from the repository root.

```sh
python3 utils/examples.py --board t-track --port /dev/ttyACM0 --run color_test
mpremote connect /dev/ttyACM0 run examples/configs/t-track/test_display.py
```

The second test shows red, green, blue and white bars in all four
orientations. Roll the ball to move the yellow cursor and click to exit.
The [trackball module](examples/configs/t-track/tft_buttons.py) provides
`Buttons.read()`, which returns horizontal and vertical movement since the
last read and a Boolean click state. Positive movement is right and down
in landscape. Call `buttons.deinit()` to detach the interrupts. The click
switch doubles as BOOT on GPIO0. Hold it while resetting to enter the
bootloader, then release it.

### M5Stack CoreS3

The display configuration imports `m5cores3` to initialize the power
controller and GPIO expander. Copy both files before running the test.

```sh
CONFIG=examples/configs/m5stack-cores3
mpremote connect "$PORT" fs cp "$CONFIG/m5cores3.py" "$CONFIG/tft_config.py" :
```

### Waveshare ESP32-S3-LCD-1.28

This configuration targets the non-touch board with a round GC9A01 panel.
The [Waveshare schematic](https://files.waveshare.com/wiki/ESP32-S3-LCD-1.28/Esp32-s3-lcd-.128-sch.pdf)
shows DC on GPIO8, CS on GPIO9, SCK on GPIO10, MOSI on GPIO11, reset on
GPIO12 and backlight on GPIO40. BOOT on GPIO0 is the only onboard game button.

The [Waveshare configuration](examples/configs/gc9a01/tft_config.py) uses
80 MHz SPI. We verified colors and all four rotations on this board. A
120-frame test with double-buffered DMA and the default 16 rows averaged
45.2 fps at 80 MHz and 29.7 fps at 40 MHz. Each frame filled the screen,
drew a vertical line and called `show()`. If you see display artifacts, set `pclk=40_000_000` in `tft_config.py`.

With the 16 MiB s3lcd firmware installed and only this board connected,
run the color test from the repository root. Check that the centered labels
match the background colors. The round bezel hides the framebuffer corners.

```sh
python3 utils/examples.py --board esp32-s3-lcd-1.28 --run color_test
```

### Memory variants and buttons

- **T-QT Pro** uses the same display configuration for both memory variants.
  [LilyGO lists the part numbers](https://github.com/Xinyuan-LilyGO/T-QT)
  for the 4 MiB FN4R2 and 8 MiB N8 versions.
- **T-Embed** uses the octal image for the original 16 MiB model with OPI PSRAM.
  The example button mapping uses GPIO 17 and 18 for external inputs.
- **T-Dongle-S3** maps both directions to the single GPIO 0 button.
  Two independent controls require a different input mapping.
- **AtomS3 and CoreS3** use Port A in the example button files. Check your
  accessory wiring. **BOX and BOX-Lite** have a placeholder button file.
- **WT32-SC01 Plus** uses the N16R2 configuration shown above. Check the
  module marking before using this image on another revision.

## Driver API

Most applications only need `tft_config.config()`, `init()`, drawing methods,
`show()` and `deinit()`. When writing a board configuration, create a bus and
pass it to `s3lcd.ESPLCD`. In the signatures below, braces mark optional
arguments. They are not part of the Python call.

### Bus configuration

#### SPI_BUS

`s3lcd.SPI_BUS(spi_host, sck, mosi, dc, {cs, quad_pins, spi_mode, pclk, lcd_cmd_bits, lcd_param_bits, dc_low_on_data, octal_mode, lsb_first, swap_color_bytes})`

**Required arguments**

- `spi_host` SPI host to use.
- `sck` sck pin number
- `mosi` MOSI pin number
- `dc` D/C pin number, or `-1` for RM67162 QSPI

**Optional arguments**

- `cs` CS pin number
- `quad_pins` Optional tuple of D1, D2 and D3 GPIOs for the RM67162.
  Use MOSI for D0, set `dc=-1` and supply a CS pin. This mode sends
  32-bit command headers on D0 and pixel data on all four lines.
  The driver sets the command width automatically. Use 8-bit parameters
  and MSB-first transfers. Leave octal mode disabled. See the [AMOLED setup](examples/configs/t-display-s3-amoled/README.md)
  for wiring, initialization and a display test.
- `spi_mode` The current driver uses SPI mode 0 regardless of this argument.
- `pclk` Requested SPI clock in Hz. Start with the default 40 MHz
  (`40_000_000`). If your display controller and wiring support it, try
  `pclk=80_000_000` for 80 MHz. Lower the clock if you see display errors.
  On ESP32-S3 with ESP-IDF 5.5.1, requests for 50 or 60 MHz select 40 MHz,
  and requests above 60 MHz through 80 MHz select 80 MHz.
- `lcd_cmd_bits` Bit-width of LCD command
- `lcd_param_bits` Bit-width of LCD parameter
- `dc_low_on_data` If this flag is enabled, D/C line = 0 means transfer data, D/C line = 1 means transfer command
- `octal_mode` transmit using octal mode (8 data lines)
- `lsb_first` transmit LSB bit first
- `swap_color_bytes` (bool) Swap data byte order

#### I80_BUS

`s3lcd.I80_BUS(data, dc, wr, {rd, cs, pclk, bus_width, lcd_cmd_bits, lcd_param_bits, dc_idle_level, dc_cmd_level, dc_dummy_level, dc_data_level, cs_active_high, reverse_color_bits, swap_color_bytes, pclk_active_neg, pclk_idle_low})`

**Required arguments**

- `data` tuple of pin numbers attached to the data bus in least to most significant bit order
- `dc` data/command pin number
- `wr` write pin number

**Optional arguments**

- `rd` read pin number
- `cs` chip select pin number
- `pclk` clock frequency in Hz
- `bus_width` bus width in bits
- `lcd_cmd_bits` number of bits used to send commands to the LCD
- `lcd_param_bits` number of bits used to send parameters to the LCD
- `dc_idle_level` D/C pin level when idle
- `dc_cmd_level` D/C pin level when sending commands
- `dc_dummy_level` D/C pin level when sending dummy data
- `dc_data_level`  D/C pin level when sending data
- `cs_active_high` CS pin level when active
- `reverse_color_bits` reverse the order of color bits
- `swap_color_bytes` swap the order of color bytes
- `pclk_active_neg` pixel clock is active negative
- `pclk_idle_low` pixel clock is idle low

#### RGB_BUS

`s3lcd.RGB_BUS(data, *, de, pclk, hsync, vsync, freq, pclk_active_neg=False, double_buffer=False, zero_copy=False, dirty_tracking=False)`

Requires ESP-IDF 5.3 or later on an RGB-capable target with PSRAM.
Pass 16 GPIO numbers in RGB565 bit order (D0 through D15), the data-enable
and pixel-clock GPIOs, and the pixel frequency in Hz. Each sync tuple contains
`(gpio, pulse_width, back_porch, front_porch)`. Horizontal timings count pixel
clocks and vertical timings count lines.

The board configuration handles controller startup. Use `inversion_mode=False`
for normal RGB output. The RGB bus generates four rotations from the native
dimensions. It does not take custom rotations or ST7789 initialization options.

By default, `show()` copies directly into the framebuffer being scanned by
the panel. Set `double_buffer=True` to copy into a second panel framebuffer
and queue a swap at a frame boundary. The drawing buffer remains available
for incremental updates. This uses an extra `width * height * 2` bytes of
PSRAM. Before reusing a buffer, `show()` checks the latest VSYNC timestamp
since the previous submission. If that boundary fell within the estimated
DMA prefetch window, it waits for one more VSYNC. The window covers vertical
blanking plus two 4 KiB descriptors of pixel data. Time spent drawing counts
toward the wait. A VSYNC timeout raises `OSError`.

Set `zero_copy=True` for direct drawing at rotation 0. This option enables
two panel buffers automatically and omits the separate drawing buffer.
`show()` queues the completed buffer and waits until the previous one is
available for drawing. The next draw starts from the contents of that older
buffer. Redraw the whole scene each frame or track changes independently for
each buffer. Calling `show()` twice without drawing can restore an older frame.
A nonzero rotation raises `ValueError` in direct mode.

Set `dirty_tracking=True` to preserve incremental drawing in direct mode.
This enables zero-copy drawing and double buffering automatically and
requires rotation 0. After the swap, `show()` copies modified 16×16 tiles
from the displayed buffer to the next drawing buffer. The bitmap uses one
bit per tile (113 bytes at 480×480). Adjacent tiles are copied together.
Use tracking for sparse updates. Full-screen fills and scrolling mark the
whole screen and require a full copy. For full redraws, use `zero_copy=True`
with tracking disabled.

Use `scroll()` for software scrolling. The command methods `reset()`, `idle_mode()`,
`vscrdef()` and `vscsad()` are unavailable on this bus.

### ESPLCD constructor

`s3lcd.ESPLCD(bus, width, height, {reset, rotations, rotation, software_rotation, dual_cs, custom_init, color_space, inversion_mode, dma_rows, options})`

Pass a bus object and the panel’s native width and height in pixels.
The remaining arguments are keyword-only.

| Argument | Purpose |
| --- | --- |
| `reset` | Reset GPIO for SPI or I80. Defaults to `-1` for software reset. |
| `rotation` | Initial orientation index, 0 through 3. Defaults to 0. |
| `dual_cs` | Optional pair of active-low GPIOs for two identical SPI panels mounted 180° apart. Use `software_rotation=True`, omit bus `cs` and pass the combined native height. |
| `software_rotation` | Rotate pixels during SPI transfers. Defaults to `False`. Requires native dimensions and cannot be combined with `rotations`. |
| `rotations` | Override the SPI or I80 [rotation table](#custom-rotations). |
| `custom_init` | Supply a [controller startup sequence](#custom-initialization) for SPI or I80. |
| `color_space` | Choose `s3lcd.RGB` (default) or `s3lcd.BGR` for SPI or I80. |
| `inversion_mode` | Color inversion defaults to `True`. Set to `False` for RGB panels and the RM67162 and JD9613 controllers. |
| `dma_rows` | Rows per SPI or I80 transfer. Defaults to 16. Larger transfers use more DMA-capable memory. |
| `options` | Combine `s3lcd.WRAP_H` and `s3lcd.WRAP_V` with `\|`, or use `s3lcd.WRAP` for both axes. Applies to pixels, lines, polygons and Hershey text. |

SPI and QSPI use two DMA buffers when memory permits. While one block is
sent, the driver copies the next block from the framebuffer and swaps
color bytes if requested. Each buffer uses `2 × max(width, height) × dma_rows`
bytes. On a 240 × 240 display at 16 rows, that's 7,680 bytes per buffer.
If the second buffer doesn't fit, the driver uses one buffer, as I80 does.
In either case, `show()` waits for the final transfer before returning.

With `software_rotation=True`, the driver leaves the controller orientation
unchanged and rotates pixels while filling each DMA buffer. Each buffer uses
`2 × native_width × dma_rows` bytes in every orientation. For the T-Track
at 16 rows this is 4,032 bytes per buffer. No extra framebuffer is needed.

With `dual_cs=(first, second)`, the first panel receives the first half
of the native rows rotated by 180°. The second receives the remaining rows.
Both receive the same initialization and controller commands. Use a
dedicated bus because both chip selects stay active between frames.
The driver waits for the last DMA transfer on each panel before switching.

#### DMA timeouts

SPI, QSPI and I80 wait on a separate completion semaphore for each display.
The wait per block allows 100 ms plus four times the estimated transfer
time of a full DMA buffer at the configured clock. This limits the wait for
the callback. ESP-IDF can also block inside its own bus operations, so the
limit does not cover the entire `show()` call.

If a callback fails to arrive in time, `show()` raises
`OSError(errno.ETIMEDOUT)`. Stop using that display and call `deinit()`.
The driver keeps the DMA buffers allocated and rejects further transfers
even if the callback arrives later. A late callback allows `deinit()` to
finish safely. After successful cleanup, create a new display instance.
If `deinit()` keeps reporting a timeout, reset the board with
`machine.reset()` or cycle power. A MicroPython soft reset is insufficient.

### Custom initialization

For SPI and I80, `custom_init` replaces the default controller startup
sequence. Each tuple contains a nonempty byte string and an optional delay
in milliseconds. The first byte is the command. The rest are parameters.
The driver waits 10 ms after each command, plus the specified delay.

For example, `(b"\x11", 120)` sends Sleep Out and adds 120 ms.
`(b"\x3a\x55",)` sends command `0x3A` with parameter `0x55`.
Use the complete sequence for your controller. The driver applies inversion
and rotation after initialization.

- [RM67162](examples/configs/t-display-s3-amoled/tft_config.py) shows a complete QSPI setup.
- [T-QT Pro](examples/configs/t-qt-pro/tft_config.py) initializes a 128 × 128 GC9107.
- [Waveshare ESP32-S3-LCD-1.28](examples/configs/gc9a01/tft_config.py) uses a
  GC9A01 sequence with zero offsets in all four rotations.
- [Guition](examples/configs/esp32-4848s040c_i/tft_config.py) initializes its
  ST7701S separately before the RGB bus begins scanning.

### Custom rotations

Use `tft_config.WIDE` or `tft_config.TALL` for the board’s preferred
orientation. Rotation 0 can be landscape on boards such as CoreS3.

For SPI or I80, provide four entries in `rotations`, one for each quarter
turn. Each entry contains `(width, height, x_gap, y_gap, swap_xy, mirror_x,
mirror_y)`. Gaps offset the visible area in controller memory. The
[AtomS3 configuration](examples/configs/m5stack-atom-s3/tft_config.py)
shows how to override offsets. RGB panels derive rotations from their size.

<details>
<summary>Built-in SPI and I80 rotation tables</summary>

| Display | Default Orientation Tables |
| ------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 320x480 | ((320, 480, 0, 0, False, True,  False), (480, 320, 0, 0, True,  False, False), (320, 480, 0, 0, False, False, True), (480, 320, 0, 0, True,  True,  True)) |
| 240x320 | ((240, 320, 0, 0, False, False, False), (320, 240, 0, 0, True, True, False), (240, 320, 0, 0, False, True, True), (320, 240, 0, 0, True, False, True))         |
| 170x320 | ((170, 320, 35, 0, False, False, False), (320, 170, 0, 35, True, True, False), (170, 320, 35, 0, False, True, True), (320, 170, 0, 35, True, False, True))     |
| 240x240 | ((240, 240, 0, 0, False, False, False), (240, 240, 0, 0, True, True, False), (240, 240, 0, 80, False, True, True), (240, 240, 80, 0, True, False, True))       |
| 135x240 | ((135, 240, 52, 40, False, False, False), (240, 135, 40, 53, True, True, False), (135, 240, 53, 40, False, True, True), (240, 135, 40, 52, True, False, True)) |
| 128x160 | ((128, 160, 0, 0, False, False, False), (160, 128, 0, 0, True, True, False), (128, 160, 0, 0, False, True, True), (160, 128, 0, 0, True, False, True))         |
| 80x160  | ((80, 160, 26, 1, False, False, False), (160, 80, 1, 26, True, True, False), (80, 160, 26, 1, False, True,  True), (160, 80, 1, 26, True,  False, True))       |
| 128x128 | ((128, 128, 2, 1, False, False, False), (128, 128, 1, 2, True, True, False), (128, 128, 2, 3, False, True, True), (128, 128, 3, 2, True, False, True))         |

</details>

### Display control

Call these methods on the display object returned by `tft_config.config()`.

| Method | Purpose |
| --- | --- |
| `init()` | Initialize the panel and allocate the framebuffer before drawing. |
| `width()`, `height()` | Return the logical dimensions in the current rotation. |
| `rotation(r)` | Select a rotation from 0 to 3. Redraw after changing it. |
| `show()` | Present the framebuffer. See [RGB buffering](#rgb_bus) for frame timing. |
| `inversion_mode(value)` | Enable or disable display color inversion. |
| `idle_mode(value)` | Enable or disable controller idle mode on SPI or I80. |
| `reset()` | Reset an SPI or I80 controller without replaying its initialization sequence. |
| `deinit()` | Release the buffers and bus. Use `tft_config.deinit(display)` to include board-specific shutdown. |

### Drawing primitives

Coordinates are in pixels from the upper left. Use RGB565 colors such as
`s3lcd.RED` or [create your own](#helper-functions). Alpha ranges from 0
(transparent) to 255 (opaque). Call `show()` after drawing a frame.

| Method | Purpose |
| --- | --- |
| `clear(value)` | Repeat the low byte of `value` across the framebuffer. Use `clear(0)` for black. |
| `fill(color)` | Fill the framebuffer with an RGB565 color. |
| `pixel(x, y, color {, alpha})` | Set one pixel. |
| `line(x0, y0, x1, y1, color {, alpha})` | Draw a line between two points. |
| `hline(x, y, width {, color, alpha})` | Draw a horizontal line. |
| `vline(x, y, height {, color, alpha})` | Draw a vertical line. |
| `rect(x, y, width, height {, color, alpha})` | Outline a rectangle from its upper left corner. |
| `fill_rect(x, y, width, height, color {, alpha})` | Fill a rectangle. |
| `circle(x, y, radius {, color, alpha})` | Outline a circle centered at `(x, y)`. |
| `fill_circle(x, y, radius {, color, alpha})` | Fill a circle. |
| `polygon_center(points)` | Return the center of a polygon as an `(x, y)` tuple. |
| `polygon(points, x, y {, color, alpha, angle, cx, cy})` | Draw a polygon outline. |
| `fill_polygon(points, x, y {, color, alpha, angle, cx, cy})` | Draw a filled polygon. |

Where a drawing color is optional, it defaults to white. For polygons, pass
a list of `(x, y)` points, a position and an optional angle in radians about
`(cx, cy)`. See the [watch](examples/watch/watch.py) and [roids](examples/roids.py)
examples for rotation.

### Text and fonts

Bitmap text starts at the upper left of the string. Vector text starts at
the lower left. Foreground defaults to white and background to black.

- `text(font, s, x, y {, fg, bg, alpha})` draws a [fixed-width bitmap font](fonts/bitmap/).
- `write(font, s, x, y {, fg, bg, alpha})` draws UTF-8 text using a
  proportional or monospaced bitmap font and returns the width in pixels.
  Use [font2bitmap.py](utils/font2bitmap.py) to convert [TrueType fonts](fonts/truetype/).
- `write_len(font, s)` measures the width of a string without drawing it.
- `draw(font, s, x, y {, fg, scale, alpha})` draws a [Hershey vector font](fonts/vector/).
  The scale defaults to 1 and can be a positive integer or float.
- `draw_len(font, s {, scale})` measures the scaled vector text in pixels.

### Images and bitmaps

Use the upper left corner of the image for `x` and `y`. RGB565 buffers
require two bytes per pixel.

- `blit_buffer(buffer, x, y, width, height {, alpha})` copies an RGB565 buffer
  into the framebuffer.
- `bitmap((buffer, width, height), x, y {, alpha})` draws an RGB565 tuple
  such as the result of `jpg_decode()`.
- `bitmap(module, x, y {, index, alpha})` draws a bitmap from a converted
  module. The first bitmap has index 0. Use [imgtobitmap.py](utils/imgtobitmap.py)
  for images or [monofont2bitmap.py](utils/monofont2bitmap.py) for
  [monospaced fonts](examples/mono_fonts/). Both tools support 1 to 8 bits per pixel.
- `jpg(source, x, y)` draws a JPEG from a filename, bytes or bytearray.
- `jpg_decode(filename {, x, y, width, height})` returns
  `(buffer, width, height)` for a whole JPEG or a rectangular region.
  See the [JPEG examples](examples/jpg_tests/).
- `png(source, x, y)` draws a PNG from a filename, bytes or bytearray
  with transparency support. See the [PNG examples](examples/png_tests/).
- `png_write(filename {, x, y, width, height})` saves the entire framebuffer
  or a rectangular region and returns the file size in bytes. Supply all
  four region arguments together.

### Software scrolling

`scroll(xstep, ystep {, fill})` shifts the framebuffer in pixels. Positive
steps move right and down. Negative steps move left and up. The optional
fill color defaults to black. Call `show()` to present the result.

### Hardware scrolling

On an ST7789 with 320 rows of display memory, `vscrdef(tfa, height, bfa)`
sets the fixed top rows, scrolling rows and fixed bottom rows.
The three counts must add up to 320, including any rows outside the
visible panel. These commands require a compatible controller on SPI or I80.
For RGB panels use [software scrolling](#software-scrolling).

| Visible display | First visible row | Scroll the entire visible area |
| --- | --- | --- |
| 240 × 320 | 0 | `display.vscrdef(0, 320, 0)` |
| 135 × 240 | 40 | `display.vscrdef(40, 240, 40)` |
| 240 × 240 | 0 | `display.vscrdef(0, 240, 80)` |

Check your panel’s offsets. `vscsad(vssa)` sets the absolute memory row
that appears immediately below the fixed top area. Keep it in the range
`tfa <= vssa < tfa + height`. For example, to advance one row on the
135 × 240 display above, call `display.vscsad(41)`.

### Helper functions

The `s3lcd` module defines `BLACK`, `BLUE`, `RED`, `GREEN`, `CYAN`,
`MAGENTA`, `YELLOW` and `WHITE`.

- `s3lcd.color565(r, g, b)` packs three 8-bit color channels into RGB565.
- `display.map_bitarray_to_rgb565(bitarray, buffer, width {, color, bg_color})`
  expands a 1-bit bitmap into a writable RGB565 buffer for `blit_buffer()`.
  Set bits use `color` and clear bits use `bg_color`.
  See the [sprite example](examples/bitarray.py).

## Building the firmware

### Prerequisites

Use this section to build from source. For ready-made images, see
[Supported devices](#supported-devices). The project images were built
with MicroPython v1.29.0 and ESP-IDF v5.5.1. Install the ESP32-S3 toolchain
and activate ESP-IDF in the shell you will use for the build. See
[MicroPython’s ESP32 port](https://github.com/micropython/micropython/tree/v1.29.0/ports/esp32)
for setup instructions.

### Clone the repositories

Start in a parent directory. Skip the clone commands for repositories you
already have. Use matching versions of MicroPython and mpy-cross.

```sh
git clone --branch v1.29.0 https://github.com/micropython/micropython.git
git clone https://github.com/russhughes/s3lcd.git
make -C micropython/mpy-cross
make -C micropython/ports/esp32 BOARD=ESP32_GENERIC_S3 submodules
cd s3lcd
```

### ESP32-S3 builds

Run `make list-boards` and choose a build command. The examples assume
MicroPython is in `../micropython`.
Set `MICROPY_DIR=/path/to/micropython` on the make command line for another
checkout.

```sh
make list-boards
make firmware                              # Guition ESP32-4848S040C_I
make firmware BOARD=UM_FEATHERS3
make firmware BOARD=ESP32_GENERIC_S3 FLASH_SIZE=8
make firmware BOARD=ESP32_GENERIC_S3 BOARD_VARIANT=SPIRAM_OCT FLASH_SIZE=16
make firmware-generic                      # All eight generic images
make firmware-all                          # All listed boards and variants
```

`list-boards` reads the ESP32-S3 entries in MicroPython's `board.json` files
and includes project boards under `boards/`. A colon separates a board from
a named variant in the listing. The plain board name selects its default
configuration. Each build keeps the board's own settings and frozen manifest.
`src/micropython.cmake` adds the s3lcd C driver and appends the project's
[`manifest.py`](manifest.py), which freezes all Python files in `modules/`.
Display wiring still needs a matching
`tft_config.py` unless the board already includes one.

| Target | Build directory | Combined image |
| --- | --- | --- |
| Default | `build/<board>/` | `firmware/<board>/firmware.bin` |
| Named variant | `build/<board>-<variant>/` | `firmware/<board>/firmware_<variant>.bin` |

#### Generic ESP32-S3 flash sizes

For `ESP32_GENERIC_S3`, set `FLASH_SIZE` to `4` (default), `8`, `16` or `32` in MiB.
Choose the default variant for quad PSRAM or `BOARD_VARIANT=SPIRAM_OCT` for
octal PSRAM. Both `firmware-generic` and `firmware-all` build all four sizes
for each generic variant. Other boards keep their own flash settings.

Generic builds append the flash capacity to the paths above. For example,
the 16 MiB octal build uses `build/ESP32_GENERIC_S3-SPIRAM_OCT-16MiB/`
and writes `firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin`.
See the [firmware table](firmware/README.md) for all eight filenames.

#### Batch builds

Batch builds run sequentially and stop at the first failure. Each successful
build replaces its matching image. To test all targets without replacing
published images, run `make firmware-all FIRMWARE_ROOT="$PWD/NOTES/firmware"`.
Use `BUILD_ROOT` to change the parent directory for intermediate files.
These commands do not flash a device.

## Acknowledgments

- https://github.com/devbis for the original driver this is based on.
- https://github.com/hklang10 for letting me know of the new mp_raise_ValueError().
- https://github.com/aleggon for finding the correct offsets for 240x240 displays and for discovering issues compiling STM32 ports.

-- Russ
