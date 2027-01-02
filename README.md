# s3lcd MicroPython display driver for ESP32-S3

## Overview

s3lcd is a MicroPython C module for ESP32-S3 displays. It uses ESP-IDF’s
`esp_lcd` interfaces for SPI, RM67162 quad SPI, Intel 8080 parallel and
16-bit RGB panels. It builds on [devbis’ st7789_mpy](https://github.com/devbis/st7789_mpy).

**New to s3lcd?** Find your [board and files](#supported-devices), then
follow [Getting started](#getting-started) to draw a test pattern.

**New in [v0.12.1](CHANGELOG.md)** — Waveshare
[Touch LCD 1.54](#waveshare-esp32-s3-touch-lcd-154) and
[Touch LCD 1.69](#waveshare-esp32-s3-touch-lcd-169) profiles, touch calibration
and game controls. The [firmware images](firmware/README.md) are identical
to v0.12.0. If the matching image is already installed, update the Python
files without reflashing.

On Linux or Windows, [download s3lcd_sdl2](https://github.com/russhughes/s3lcd_sdl2/releases/latest)
to run display programs without a board. The packages include
[s3raycast](https://github.com/russhughes/s3raycast) and two playable games.
For a smaller Unix build, try the [Unix SDL2 window](#unix-sdl2-window).

This driver is a work in progress. Check your board revision before flashing.

[Build the searchable HTML guides and API reference](sphinx/README.md).

## Contents

- [Changelog](CHANGELOG.md)
- [Features](#features) · [Supported devices](#supported-devices)
- [Getting started](#getting-started) · [Board-specific notes](#board-specific-notes) · [Examples](#examples)
- [Driver API](#driver-api) · [Performance comparisons](#performance-comparisons)
- [Building the firmware](#building-the-firmware) · [Acknowledgments](#acknowledgments)

## Features

- RGB565 framebuffer, DMA transfers, rotation and alpha blending
- [Asynchronous full-frame drawing](#asynchronous-spi-and-i80) on SPI and I80
- [Selectable DMA staging buffers](#dma-staging-buffers) for block transfers
- Lines, rectangles, circles, polygons and bitmap sprites
- Bitmap fonts, converted TrueType fonts and Hershey vector fonts
- JPEG decoding with [TJpgDec](http://elm-chan.org/fsw/tjpgd/00index.html),
  PNG decoding with [pngle](https://github.com/kikuchan/pngle) and
  PNG export with [PNGenc](https://github.com/bitbank2/PNGenc)
- Software scrolling and controller-specific hardware scrolling
- Optional RGB double buffering, direct drawing and dirty tracking

## Supported devices

Find your exact board revision below. The **Board** link opens the manufacturer's
product page or documentation. **Pixels** gives the landscape resolution.
See [Performance comparisons](#performance-comparisons) for tested clocks,
full-screen updates and scrolling rates.

- **Firmware** links to a combined image. Match the flash capacity and PSRAM
  interface. Both memory sizes are in MiB.
- **Files** lists the display and input modules. Match `tft_config.py` to the
  panel and wiring, even when two boards use the same firmware. CoreS3 also
  needs `m5cores3.py`.
  Copy `tft_buttons.py`, `tft_touch.py`, or both as required by your application
  or the example you want to run.

| Board | Pixels | Bus | Flash /<br>PSRAM | Firmware | Files |
| --- | --- | --- | --- | --- | --- |
| [Banana Pi BPI-Centi-S3](https://docs.banana-pi.org/en/BPI-Centi-S3/BananaPi_BPI-Centi-S3) | 320×170 | I80 | 8 / 2 quad | [8 MiB](firmware/ESP32_GENERIC_S3/firmware_8MiB.bin) | [tft_config.py](examples/configs/bpi-centi-s3/tft_config.py)<br>[tft_buttons.py](examples/configs/bpi-centi-s3/tft_buttons.py) |
| [Espressif ESP32-S3-BOX](https://components.espressif.com/components/espressif/esp-box) | 320×240 | SPI | 16 / 8 octal | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [tft_config.py](examples/configs/esp32_s3_box/tft_config.py)<br>[tft_touch.py](examples/configs/esp32_s3_box/tft_touch.py) (TT21100)<br>[tft_buttons.py](examples/configs/esp32_s3_box/tft_buttons.py) (template) |
| [Espressif ESP32-S3-BOX-Lite](https://components.espressif.com/components/espressif/esp-box-lite) | 320×240 | SPI | 16 / 8 octal | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [tft_config.py](examples/configs/esp32_s3_box/tft_config.py)<br>[tft_buttons.py](examples/configs/esp32_s3_box/tft_buttons.py) (template) |
| [Guition ESP32-4848S040C_I](https://www.guition.com/esp32-display-module/esphome-screen) | 480×480 | RGB | 16 / 8 octal | [Dedicated](firmware/ESP32_4848S040C_I/firmware.bin) | [tft_config.py](examples/configs/esp32-4848s040c_i/tft_config.py)<br>[tft_touch.py](examples/configs/esp32-4848s040c_i/tft_touch.py) |
| [LilyGO T-Display-S3 LCD](https://wiki.lilygo.cc/products/t-display-series/t-display-s3/) | 320×170 | I80 | 16 / 8 octal | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [tft_config.py](examples/configs/t-display-s3/tft_config.py)<br>[tft_buttons.py](examples/configs/t-display-s3/tft_buttons.py) |
| [LilyGO T-Display-S3 AMOLED 1.91″](https://wiki.lilygo.cc/products/t-display-series/t-display-s3-amoled/) | 536×240 | QSPI | 16 / 8 octal | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [tft_config.py](examples/configs/t-display-s3-amoled/tft_config.py)<br>[tft_buttons.py](examples/configs/t-display-s3-amoled/tft_buttons.py) |
| [LilyGO T-Display-S3 Pro](https://wiki.lilygo.cc/products/t-display-series/t-display-s3-pro/) | 480×222 | SPI | 16 / 8 octal | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [tft_config.py](examples/configs/t-display-s3-pro/tft_config.py)<br>[tft_touch.py](examples/configs/t-display-s3-pro/tft_touch.py) (CST226SE)<br>[tft_buttons.py](examples/configs/t-display-s3-pro/tft_buttons.py) |
| [LilyGO T-Dongle-S3](https://wiki.lilygo.cc/products/t-dongle-series/t-dongle-s3/) | 160×80 | SPI | 16 / none | [16 MiB](firmware/ESP32_GENERIC_S3/firmware_16MiB.bin) | [tft_config.py](examples/configs/t-dongle-s3/tft_config.py)<br>[tft_buttons.py](examples/configs/t-dongle-s3/tft_buttons.py) |
| [LilyGO T-Embed](https://wiki.lilygo.cc/products/t-embed-series/t-embed/) | 320×170 | SPI | 16 / 8 octal | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [tft_config.py](examples/configs/t-embed/tft_config.py)<br>[tft_buttons.py](examples/configs/t-embed/tft_buttons.py)<br>[tft_rotary.py](examples/configs/t-embed/tft_rotary.py) |
| [LilyGO T-HMI](https://lilygo.cc/products/t-hmi) | 320×240 | I80 | 16 / 8 octal | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [tft_config.py](examples/configs/t-hmi/tft_config.py)<br>[tft_touch.py](examples/configs/t-hmi/tft_touch.py) (XPT2046)<br>[tft_buttons.py](examples/configs/t-hmi/tft_buttons.py) |
| [LilyGO T-QT Pro FN4R2](https://lilygo.cc/products/t-qt-pro) | 128×128 | SPI | 4 / 2 quad | [4 MiB](firmware/ESP32_GENERIC_S3/firmware_4MiB.bin) | [tft_config.py](examples/configs/t-qt-pro/tft_config.py)<br>[tft_buttons.py](examples/configs/t-qt-pro/tft_buttons.py) |
| [LilyGO T-QT Pro N8](https://lilygo.cc/products/t-qt-pro) | 128×128 | SPI | 8 / none | [8 MiB](firmware/ESP32_GENERIC_S3/firmware_8MiB.bin) | [tft_config.py](examples/configs/t-qt-pro/tft_config.py)<br>[tft_buttons.py](examples/configs/t-qt-pro/tft_buttons.py) |
| [LilyGO T-RGB H583](https://github.com/Xinyuan-LilyGO/LilyGo-T-RGB) | 480×480 | RGB | 16 / 8 octal | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [tft_config.py](examples/configs/t-rgb/tft_config.py)<br>[tft_touch.py](examples/configs/t-rgb/tft_touch.py) (FT3267)<br>[tft_buttons.py](examples/configs/t-rgb/tft_buttons.py) |
| [LilyGO T-Touch Bar LCD](https://lilygo.cc/products/t-touch-bar) | 320×40 | SPI | 16 / 8 octal | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [tft_config.py](examples/configs/t-touch-bar/tft_config.py)<br>[tft_touch.py](examples/configs/t-touch-bar/tft_touch.py) (FT6336U)<br>[test_touch.py](examples/configs/t-touch-bar/test_touch.py) (optional test) |
| [LilyGO T-Track](https://lilygo.cc/products/t-track) | 294×126 | SPI | 16 / 8 octal | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [tft_config.py](examples/configs/t-track/tft_config.py)<br>[tft_buttons.py](examples/configs/t-track/tft_buttons.py) (trackball) |
| [M5Stack AtomS3](https://docs.m5stack.com/en/core/AtomS3) | 128×128 | SPI | 8 / none | [8 MiB](firmware/ESP32_GENERIC_S3/firmware_8MiB.bin) | [tft_config.py](examples/configs/m5stack-atom-s3/tft_config.py)<br>[tft_buttons.py](examples/configs/m5stack-atom-s3/tft_buttons.py) |
| [M5Stack CoreS3](https://docs.m5stack.com/en/core/CoreS3) | 320×240 | SPI | 16 / 8 quad | [16 MiB](firmware/ESP32_GENERIC_S3/firmware_16MiB.bin) | [tft_config.py](examples/configs/m5stack-cores3/tft_config.py)<br>[m5cores3.py](examples/configs/m5stack-cores3/m5cores3.py) (required)<br>[tft_buttons.py](examples/configs/m5stack-cores3/tft_buttons.py) |
| [Waveshare ESP32-S3-LCD-1.28](https://docs.waveshare.com/ESP32-S3-LCD-1.28) | 240×240 | SPI | 16 / 2 quad | [16 MiB](firmware/ESP32_GENERIC_S3/firmware_16MiB.bin) | [tft_config.py](examples/configs/gc9a01/tft_config.py)<br>[tft_buttons.py](examples/configs/gc9a01/tft_buttons.py) (BOOT) |
| [Waveshare ESP32-S3-Touch-LCD-1.54](https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.54) | 240×240 | SPI | 16 / 8 octal | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [tft_config.py](examples/configs/esp32-s3-touch-lcd-1.54/tft_config.py)<br>[tft_buttons.py](examples/configs/esp32-s3-touch-lcd-1.54/tft_buttons.py)<br>[tft_touch.py](examples/configs/esp32-s3-touch-lcd-1.54/tft_touch.py) (CST816) |
| [Waveshare ESP32-S3-Touch-LCD-1.69](https://www.waveshare.com/wiki/ESP32-S3-Touch-LCD-1.69) | 240×280 | SPI | 16 / 8 octal | [16 MiB octal](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) | [tft_config.py](examples/configs/esp32-s3-touch-lcd-1.69/tft_config.py)<br>[tft_touch.py](examples/configs/esp32-s3-touch-lcd-1.69/tft_touch.py) (CST816) |
| [WT32-SC01 Plus N16R2](https://shop.wireless-tag.com/products/wt32-sc01-plus-16mb-flash-3-5-inch-multi-touch-lcd-screen-with-gui-firmware-esp32-s3-development-board-wifi-ble-mcu-compatible-with-arduino) | 480×320 | I80 | 16 / 2 quad | [16 MiB](firmware/ESP32_GENERIC_S3/firmware_16MiB.bin) | [tft_config.py](examples/configs/wt32-sc01-plus/tft_config.py)<br>[tft_touch.py](examples/configs/wt32-sc01-plus/tft_touch.py) (FT6336)<br>[tft_buttons.py](examples/configs/wt32-sc01-plus/tft_buttons.py) |

### Firmware filenames

Generic image names use `SPIRAM_OCT` for octal PSRAM. The other generic
images support quad PSRAM or no PSRAM. Display QSPI and PSRAM type are
independent. Check the exact model if your memory differs from the table.

For example, the **16 MiB** link points to `firmware_16MiB.bin` and
**16 MiB octal** points to `firmware_SPIRAM_OCT_16MiB.bin`.

### Other boards and external displays

The [firmware directory](firmware/README.md) also lists images for Unexpected
Maker boards and all generic flash sizes. For an external display, start with
a [configuration](examples/configs/) for the same controller and bus, then
adapt the pins, dimensions, offsets and startup commands to your wiring.

## Getting started

These steps use a **LilyGO T-Display-S3 LCD** on Linux. Run the commands
from the repository root in the same shell. Substitute your board's port,
firmware and configuration directory from [Supported devices](#supported-devices).

### Precompiled firmware

The [firmware images](firmware/) include the `s3lcd` C module and the Python
fonts and helpers in [modules](modules/). Import these frozen modules
directly even though they do not appear in `os.listdir()`.

- **Already running matching firmware?** Find your port below and skip to
  [Display configuration](#display-configuration).
- **Upgrading?** Read the [API compatibility notes](#api-compatibility-notes)
  before flashing.
- **Compiling from source?** See [Building the firmware](#building-the-firmware).

The example LCD uses the **16 MiB octal** image. The 1.91-inch AMOLED uses
the same image but needs a [different configuration](#lilygo-t-display-s3-amoled).

### Host tools and serial port

Install [esptool](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/esptool/basic-commands.html)
and [mpremote](https://docs.micropython.org/en/latest/reference/mpremote.html)
on your computer. Connect the board and select its port from the list.

```sh
python3 -m pip install esptool mpremote
mpremote connect list
PORT=/dev/ttyACM0
```

### Installing firmware

The commands use esptool 5 syntax. With esptool 4, use `flash_id` and
`write_flash` in place of `flash-id` and `write-flash`.

```sh
python3 -m esptool --chip esp32s3 --port "$PORT" flash-id
```

Compare the detected flash size with the [board table](#supported-devices).
Check the board specifications for the PSRAM interface. If the loader does
not respond, see [Troubleshooting](#troubleshooting).

**Back up files you want to keep before flashing.** Writing a combined
image at offset `0x0` replaces the bootloader, partition table and application.

```sh
IMAGE=firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin
python3 -m esptool --chip esp32s3 --port "$PORT" write-flash 0x0 "$IMAGE"
```

Reset the board if it stays in download mode. Run `mpremote connect list`
again and update `PORT` if the device reappears under a different name.

### Display configuration

Copy the matching `tft_config.py` to the device root. Back up any local
changes first. [CoreS3](#m5stack-cores3) also needs its power helper.
For [Guition](#guition-esp32-4848s040c_i), install the display and touch
files as shown below. For the T-Display-S3 LCD, run

```sh
CONFIG=examples/configs/t-display-s3
mpremote connect "$PORT" fs cp "$CONFIG/tft_config.py" :
```

The first test needs no buttons. For examples that use them, check the
[button mappings](#memory-variants-and-buttons) before wiring external
inputs, then copy the matching file if your board has one.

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
If the colors look right, try the [examples](#examples).

### Troubleshooting

| Symptom | What to check |
| --- | --- |
| The bootloader does not respond | Hold BOOT, tap RESET, release BOOT and retry. |
| The port disappears after reset | Run `mpremote connect list` and update `PORT`, especially on native USB boards. |
| `import s3lcd` fails | Check that the installed firmware includes the driver. |
| `import tft_config` fails | Copy the matching `tft_config.py` to the device root and reset the board. |
| The screen stays dark without a Python error | Check the exact panel revision, configuration and power or backlight settings in the [board notes](#board-specific-notes). |

### RGB display troubleshooting

If the whole image drifts sideways under load, start with the board's
default configuration at rotation 0. On the [T-RGB H583](#lilygo-t-rgb-h583),
run the ring test and drag a finger. The rings should stay centered.

1. Install the updated firmware **and** copy the new `tft_config.py` to
   the board. The original T-RGB configuration leaves bounce buffers off
   even after a firmware upgrade.
2. Retry with `tft_config.config()`. The updated profile uses two 10-line
   bounce buffers at 8 MHz to keep pixels flowing during PSRAM traffic.
   With v0.10.0 firmware, it automatically selects 6 MHz without bounce buffers.
3. If the image still drifts, try `tft_config.config(freq=6_000_000)`.
   On supported firmware this lowers the pixel clock while keeping the
   bounce buffers enabled. Repeat the same workload and check alignment.

If the offset is identical after every reset, check the panel revision
and sync tuple order (GPIO, pulse width, back porch, front porch).

Use the default buffered mode for rotated displays. At rotation 0, choose
a mode based on how the application draws each frame.

| Symptom | What to try |
| --- | --- |
| Old pixels reappear on alternate frames | For partial redraws, use `tft_config.config(dirty_tracking=True)` so unchanged pixels survive buffer swaps. |
| The image shifts during full redraws | Try `tft_config.config(zero_copy=True)` and redraw the entire scene before each `show()`, as TinyLander does on the H583. |
| Direct mode raises `ValueError` after rotation | Use rotation 0 or turn off both `zero_copy` and `dirty_tracking`. |

See [RGB_BUS](#rgb_bus) for details. To compare full-screen updates and
scrolling with the installed board configuration, run the benchmark from
the repository root. It stops the current program and turns off the
display when finished.

```sh
mpremote connect "$PORT" run examples/scroll_dma.py
```

### Unix SDL2 window

Build the optional Unix backend to display a writable RGB565 buffer in a
desktop window. This repository's `unix/` backend provides keyboard and
gamepad input, a few drawing methods and a buffer for MicroPython's `framebuf`.

For programs that use ESP32 bus constructors, virtual pins, DMA emulation
or built-in JPEG and PNG support, use the separate
[s3lcd_sdl2 emulator](https://github.com/russhughes/s3lcd_sdl2).
Both backends import as `s3lcd`. Build only one into each interpreter.

To skip compilation, follow the [desktop guide](https://russhughes.github.io/s3lcd_sdl2/)
for Linux x86-64 or Windows x64.
See [desktop play](https://github.com/russhughes/s3raycast/blob/main/docs/inside-the-vault.md#desktop-play)
for downloads and launchers for Crystal Run and The Sunless Vault.

To build this repository's Unix backend, follow the steps below.

Install a C toolchain, Python 3, GNU Make, pkg-config and SDL2 development
headers (`libsdl2-dev` on Debian and Ubuntu). Start in the s3lcd root with
a sibling MicroPython v1.29.0 checkout.

```sh
MP="$PWD/../micropython"
make -C "$MP/mpy-cross"
make -C "$MP/ports/unix" submodules
make -C "$MP/ports/unix" BUILD=build-sdl-only USER_C_MODULES="$PWD/unix"
"$MP/ports/unix/build-sdl-only/micropython" -X heapsize=4m
```

Run this example in the resulting interpreter. Press Q or close the window
to exit.

```python
import framebuf, s3lcd, time

display = s3lcd.ESPLCD(320, 170, 3)
fb = framebuf.FrameBuffer(display, display.width(), display.height(), framebuf.RGB565)
display.init()
try:
    display.title("s3lcd")
    fb.fill(0x0843)
    fb.text("Hello from MicroPython", 16, 80, 0x47ff)
    display.show()
    while display.poll() not in ("Quit", "Escape", "Q"):
        time.sleep_ms(10)
finally:
    display.deinit()
```

`ESPLCD(width, height, scale)` accepts an optional integer magnification
from 1 to 16 (default 1). The window can be up to 8192 pixels per side.
The buffer always holds two bytes per logical pixel. One display can be
open at a time. Call `show()` after drawing and poll regularly even when
the scene is still. Each `poll()` returns a key name such as `"W"` or
`"Up"`, `"Quit"` for window close, or `None` when idle. Held keys do
not repeat.

Use `init()` to open the window and `deinit()` to close it. `width()` and
`height()` report logical dimensions. Set the caption with `title(text)`.
The following drawing methods take positional arguments. Alpha ranges
from 0 (transparent) to 255 (opaque).

| Method | Default behavior |
| --- | --- |
| `fill(color, alpha)` | Fill the buffer. The default color is black. |
| `fill_rect(x, y, w, h, color, alpha)` | Clip to the display. The default color is white. |
| `text(font, s, x, y, fg, bg, alpha)` | Draw white on black. Pass -1 for a transparent background. |

Color arguments and alpha are optional. Use a fixed-width font with
`WIDTH`, `HEIGHT`, `FIRST`, `LAST` and `FONT`. The width must be a positive
multiple of eight.

For games, call `controls()` once per frame. It consumes the same events
as `poll()`, so choose one input method per loop. The returned tuple is
`(name, buttons, lx, ly, rx, ry, lt, rt, keys, close, focus)`.

- `name` identifies the controller. Without a controller it is `None` and
  the six stick and trigger values are zero. On disconnect, one call returns
  `None` for the name and zero buttons and axes. Keyboard input remains
  available. The next call can select another connected controller.
- `buttons` is a bit mask indexed by SDL controller button number.
- `keys` lists SDL scancode names for held keys and new presses.
- `close` signals a quit request and `focus` reports keyboard focus.

## Board-specific notes

Use the [supported devices table](#supported-devices) for downloads.
The notes below follow the same board order.

### Memory variants and buttons

Check [T-Embed](#lilygo-t-embed), [T-QT Pro](#lilygo-t-qt-pro) and
[WT32-SC01 Plus](#wt32-sc01-plus) for memory variants. For limited or external
controls, see [Banana Pi](#banana-pi-bpi-centi-s3), [ESP32-S3-BOX](#espressif-esp32-s3-box-and-box-lite),
[T-Dongle-S3](#lilygo-t-dongle-s3), [T-Embed](#lilygo-t-embed),
[T-RGB H583](#lilygo-t-rgb-h583), [AtomS3](#m5stack-atoms3), [CoreS3](#m5stack-cores3),
[Waveshare LCD 1.28](#waveshare-esp32-s3-lcd-128),
[Waveshare Touch LCD 1.54](#waveshare-esp32-s3-touch-lcd-154) and
[Waveshare Touch LCD 1.69](#waveshare-esp32-s3-touch-lcd-169).

### Banana Pi BPI-Centi-S3

Check the [example button pins](examples/configs/bpi-centi-s3/tft_buttons.py)
against your wiring. The mapping lacks fire and thrust controls for Roids.

### Espressif ESP32-S3-BOX and BOX-Lite

The tested BOX displayed the color bars correctly at 40 MHz. At 80 MHz
the SPI transfers completed, but the screen stayed white. The BOX-Lite
has not been tested at these speeds.

The original BOX has a [TT21100 touchscreen](examples/configs/esp32_s3_box/tft_touch.py)
on I2C0 (SDA 8, SCL 18, address `0x24`, interrupt GPIO3). The
[example installer](utils/examples.py) copies the touch driver for
`esp32-s3-box` only. [Roids touch controls](examples/roids/README.md#touch-controls)
use this driver. The BOX-Lite shares the LCD configuration.

Create `Touch` after `display.init()` because the LCD and touch controller
[share a reset pin](https://github.com/espressif/esp-bsp/blob/master/bsp/esp-box/esp-box.c).
Set `touch.rotation` to match the display whenever you change orientation.

```python
from tft_touch import Touch

touch = Touch(rotation=0)
# Poll in your application loop.
point = touch.read()  # First active (x, y) in pixels or None
home = touch.home     # Red Home circle, updated by read()
```

With the configuration and touch driver installed, run the
[drawing test](examples/configs/esp32_s3_box/test_touch.py) from the repository
root. Draw with one finger, tap Home to clear and rotate, and press Ctrl-C to exit.

```sh
mpremote connect "$PORT" run examples/configs/esp32_s3_box/test_touch.py
```

[Mini Mahjong](examples/mahjong/README.md#esp32-s3-box) uses the BOX touchscreen
in landscape mode. Tap Home to toggle base-layer shading.

The supplied button file is a template. Set the input pins for your wiring
before using examples that read buttons.

### Guition ESP32-4848S040C_I

**Already on v0.10.1 or later?** Copy the [latest Guition profile](examples/configs/esp32-4848s040c_i/tft_config.py)
to the board root and reset. The profile restores the panel's color
mapping and enables two 10-line bounce buffers at 10 MHz to reduce
sideways drift and give redraws more time between refreshes. The framebuffer
stays RGB565. No firmware reflash is needed. To use the v0.10.2 timing,
call `tft_config.config(freq=12_000_000)`.

```sh
mpremote connect "$PORT" fs cp examples/configs/esp32-4848s040c_i/tft_config.py :
mpremote connect "$PORT" reset
```

Older firmware uses 8 MHz without bounce buffers. For buffered scanout, install
the dedicated firmware and the updated profile.

Use the [dedicated image](firmware/ESP32_4848S040C_I/firmware.bin) with the
USB-to-serial bridge, often `/dev/ttyUSB0`. Starting with s3lcd v0.10.0,
install the board files separately. The example installer handles them
automatically. For manual installation, run from the repository root

```sh
CONFIG=examples/configs/esp32-4848s040c_i
mpremote connect "$PORT" fs cp "$CONFIG/tft_config.py" "$CONFIG/tft_touch.py" :
mpremote connect "$PORT" exec 'import tft_config; from tft_touch import Touch'
```

The [Guition guide](boards/ESP32_4848S040C_I/README.md) covers touch rotation,
RGB timing, buffering and panel and touchscreen tests.

### LilyGO T-Display-S3 LCD

The 1.9-inch LCD uses an ST7789 on I80. Follow [Getting started](#getting-started)
for this model. Check the panel type before choosing between the LCD and
AMOLED configurations.

At 20 MHz, [asynchronous I80](#asynchronous-spi-and-i80) raised the
native 320 × 170 frame rate in The Sunless Vault from 35.0 to 42.2 FPS.
With a 160 × 85 camera scaled to the panel, it rose from 49.5 to 64.3 FPS.
Each result covers 360 scripted frames across three floors, including
the HUD, game logic, controller polling and all display transfers.
The controller was disconnected. These figures measure frames sent to
the panel, independently of its physical refresh rate.

### LilyGO T-Display-S3 AMOLED

The 1.91-inch AMOLED and the 1.9-inch LCD share the same 16 MiB octal
firmware. The AMOLED uses an RM67162 over QSPI and the LCD uses an ST7789
over I80. Use `CONFIG=examples/configs/t-display-s3-amoled` for the AMOLED.
The default is 40 MHz. We also verified [80 MHz QSPI](examples/configs/t-display-s3-amoled/README.md#qspi-clock-and-performance)
on the 1.91-inch AMOLED. See the [AMOLED setup guide](examples/configs/t-display-s3-amoled/README.md)
for power, brightness, pin assignments and the display test. The Plus and
Lite models have different hardware.

### LilyGO T-Display-S3 Pro

The [Pro configuration](examples/configs/t-display-s3-pro/tft_config.py)
drives the ST7796U over 40 MHz SPI by default. The visible area starts 49 pixels
into the controller RAM. Use `tft_config.WIDE` for 480 × 222 landscape
and pass the same rotation to the [touch driver](examples/configs/t-display-s3-pro/).
[Mini Mahjong](examples/mahjong/README.md#t-display-s3-pro) uses the touchscreen.

The test panel also displayed colors, text, borders and fine lines correctly
at 80 MHz in landscape orientation. To repeat that test, set
`pclk=80_000_000` in `tft_config.py` and check for stray pixels during motion.

For continuous scrolling, see the [landscape benchmarks](#earlier-landscape-measurements).
Using `scroll()` in place saves 213,120 bytes on this board. Large opaque
RGB565 blits can still use DMA automatically.

### LilyGO T-Dongle-S3

Both directions map to the single GPIO 0 button. Two independent controls
require a different input mapping. The board has no PSRAM, so scrolling
uses the [CPU fallback](#dma-implementation-and-limitations).

### LilyGO T-Embed

Use the octal image for the original 16 MiB model with OPI PSRAM.
The [T-Embed configuration](examples/configs/t-embed/tft_config.py) uses
40 MHz SPI and landscape rotation 3 with the rotary wheel on the right.
The test panel showed stray red pixels at 80 MHz. Use `config(pclk=...)`
to override the clock for one display. The profile sets `ASYNC_SPI = True`
for games that use [asynchronous SPI](#asynchronous-spi-and-i80). Existing calls
to `show()` still wait for the complete frame.
The example button mapping uses GPIO 17 and 18 for external inputs.

For the built-in wheel, use [tft_rotary.py](examples/configs/t-embed/tft_rotary.py).
It reads GPIO 1 and 2 with MicroPython's hardware `machine.Encoder` and
debounces the center switch on GPIO 0. Release the switch before resetting
the board to avoid entering download mode.

[Mini Mahjong](examples/mahjong/README.md#lilygo-t-embed) uses the wheel to
move between free tiles. Press to select or hold to open the menu.
In [TinyLander](examples/tiny_lander/README.md#lilygo-t-embed) and
[Roids](examples/roids/README.md#lilygo-t-embed), turn the wheel to steer
and hold the center switch for thrust. Roids fires automatically.

Run the [rotary example](examples/README.md#rotary) to check direction,
position and button presses on the display.

```sh
python3 utils/examples.py --board t-embed --port "$PORT" --run rotary
```

### LilyGO T-HMI

The [T-HMI configuration](examples/configs/t-hmi/tft_config.py) uses the
10 MHz default for the 8-bit I80 bus. To try **20 MHz**, add
`pclk=20_000_000,` after `cs=6,` in the `s3lcd.I80_BUS()` call. The test
pattern looked correct at both speeds, and framebuffer checks passed in
all four rotations.

The [XPT2046 driver](examples/configs/t-hmi/tft_touch.py) uses SPI1 with
[LilyGO's pin assignments](https://github.com/Xinyuan-LilyGO/T-HMI/blob/master/examples/factory/pins.h)
(SCK 1, MOSI 3, MISO 4, CS 2, IRQ 9). Set `Touch(rotation=tft_config.WIDE)`
for landscape. The resistive panel needs light pressure. Try a blunt plastic
stylus for precise taps in [Mini Mahjong](examples/mahjong/README.md#lilygo-t-hmi).

`touch.read()` returns a pixel coordinate pair or `None` on release. The
default calibration comes from one panel. If taps are offset, use
`touch.read_raw()` in landscape at (24, 24) and (295, 215). For readings
`(a, b)` and `(c, d)`, set `CALIBRATION = (b, d, a, c)` in the board's
`tft_touch.py` before uploading. The two ADC axes are swapped in landscape.

See the [I80 benchmarks](#sequential-and-combined-updates) for results at both clocks.

### LilyGO T-QT Pro

Both versions share the same display configuration. Check the
[LilyGO part numbers](https://github.com/Xinyuan-LilyGO/T-QT) and select
the 4 MiB image for FN4R2 or the 8 MiB image for N8.

The [display configuration](examples/configs/t-qt-pro/tft_config.py) uses
40 MHz SPI on both versions. The earlier 80 MHz test used the FN4R2.
To reproduce it on that model, set `PCLK = 80_000_000` in `tft_config.py`.

### LilyGO T-RGB H583

Use the `t-rgb` profile for the 2.1-inch half-circle model with FT3267 touch.
The [LilyGO variants](https://github.com/Xinyuan-LilyGO/LilyGo-T-RGB)
use different touch controllers. This profile initializes the ST7701S and
resets touch through the XL9535 on I²C bus 0 (SDA 8, SCL 48).
The [H583 configuration](examples/configs/t-rgb/tft_config.py) uses an
8 MHz RGB pixel clock and two 10-line internal buffers on firmware with
`bounce_buffer_lines` support. This helps keep the image aligned during
PSRAM traffic. Install the updated configuration as well as the firmware.
On v0.10.0 firmware the updated configuration falls back to 6 MHz.
To select that mode explicitly, use `tft_config.config(bounce_buffer_lines=0)`.
To compare both paths at the same clock, also pass `freq=8_000_000`.
The [touch driver](examples/configs/t-rgb/tft_touch.py) polls the FT3267
directly and tolerates occasional I²C timeouts.

After installing the generic 16 MiB octal image, run these commands from
the repository root to check the display and touch.

```sh
mpremote fs cp examples/configs/t-rgb/tft_config.py examples/configs/t-rgb/tft_touch.py :
mpremote run examples/configs/t-rgb/test_display.py
```

Check the rings and color labels. The first touch clears the color bars.
Drag a finger to move the yellow dot and check that the rings stay still.
Press Ctrl-C to exit.

| Game | Onboard controls | Xbox controls |
| --- | --- | --- |
| [Mini Mahjong](examples/mahjong/README.md#lilygo-t-rgb-h583) | Touch | Optional |
| [TinyLander](examples/tiny_lander/README.md#lilygo-t-rgb-h583) | BOOT for vertical descent | Optional for steering and thrust |
| [Roids](examples/roids/README.md#lilygo-t-rgb-h583) | Touch | Optional |

At rotation 0, Mahjong and Roids use `dirty_tracking=True` to preserve
unchanged areas between frames. TinyLander redraws the entire scene, so
it uses `zero_copy=True` to draw directly into the idle RGB buffer.
See [RGB_BUS](#rgb_bus) for buffer and rotation requirements.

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

### M5Stack AtomS3

The example button mapping uses Port A. Check your accessory wiring.

### M5Stack CoreS3

The display configuration imports `m5cores3` to initialize the power
controller and GPIO expander. Copy both files before running the test.

```sh
CONFIG=examples/configs/m5stack-cores3
mpremote connect "$PORT" fs cp "$CONFIG/m5cores3.py" "$CONFIG/tft_config.py" :
```

The example button mapping uses Port A. Check your accessory wiring.

### Waveshare ESP32-S3-LCD-1.28

This configuration targets the non-touch board with a round GC9A01 panel.
The [Waveshare schematic](https://files.waveshare.com/wiki/ESP32-S3-LCD-1.28/Esp32-s3-lcd-.128-sch.pdf)
shows DC on GPIO8, CS on GPIO9, SCK on GPIO10, MOSI on GPIO11, reset on
GPIO12 and backlight on GPIO40. BOOT on GPIO0 is the only onboard game button.

The [Waveshare configuration](examples/configs/gc9a01/tft_config.py) uses
40 MHz SPI by default. We verified colors and all four rotations. A
120-frame test with double-buffered DMA and the default 16 rows averaged
45.2 fps at 80 MHz and 29.7 fps at 40 MHz. Each frame filled the screen,
drew a vertical line and called `show()`.

With the 16 MiB s3lcd firmware installed and only this board connected,
run the color test from the repository root. Check that the centered labels
match the background colors. The round bezel hides the framebuffer corners.

```sh
python3 utils/examples.py --board esp32-s3-lcd-1.28 --run color_test
```

[Roids](examples/roids/README.md#waveshare-esp32-s3-lcd-128) and
[TinyLander](examples/tiny_lander/README.md#waveshare-esp32-s3-lcd-128)
use the onboard accelerometer for tap detection, steering and thrust.
[Mini Mahjong](examples/mahjong/README.md#waveshare-esp32-s3-lcd-128)
uses tilt to move between uncovered tiles, a tap to select and a long BOOT
press for the menu. The installer includes [tft_tilt.py](examples/configs/gc9a01/tft_tilt.py)
for these games when using board controls.

### Waveshare ESP32-S3-Touch-LCD-1.69

Use `esp32-s3-touch-lcd-1.69` with the
[16 MiB flash image for octal PSRAM](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin).
Copy [tft_config.py](examples/configs/esp32-s3-touch-lcd-1.69/tft_config.py)
and [tft_touch.py](examples/configs/esp32-s3-touch-lcd-1.69/tft_touch.py)
to the board root.
The ST7789V2 uses SPI on GPIO 6 (clock), 7 (MOSI), 4 (DC), 5 (CS),
8 (reset) and 15 (backlight). The CST816 uses I2C address `0x15`
on GPIO 11 (SDA) and 10 (SCL), with reset on GPIO 13.
Use the same rotation for the LCD and touch. `TALL` selects 240×280 and
`WIDE` selects 280×240. Keep controls clear of the rounded corners.

Run these examples one at a time from the repository root. The shared
[touch calibration](#touch-calibration) tool saves this board’s settings
in `ws169_calibration.py`.

```sh
python3 utils/examples.py --board esp32-s3-touch-lcd-1.69 --run color_test
python3 utils/examples.py --board esp32-s3-touch-lcd-1.69 --run calibrate_touch
python3 utils/examples.py --board esp32-s3-touch-lcd-1.69 --run roids
python3 utils/examples.py --board esp32-s3-touch-lcd-1.69 --run mahjong
```

### Waveshare ESP32-S3-Touch-LCD-1.54

Use `esp32-s3-touch-lcd-1.54` for the square 240×240 ST7789 display with
CST816 touch. The board has 16 MiB flash and 8 MiB octal PSRAM.
Download the [firmware](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin)
and follow [Getting started](#getting-started).

| Module | Interface | GPIO |
| --- | --- | --- |
| [tft_config.py](examples/configs/esp32-s3-touch-lcd-1.54/tft_config.py) | ST7789 SPI | SCK 38, MOSI 39, CS 21, DC 45, reset 40, backlight 46 |
| [tft_touch.py](examples/configs/esp32-s3-touch-lcd-1.54/tft_touch.py) | CST816 I2C at `0x15` | SCL 41, SDA 42, reset 47 |
| [tft_buttons.py](examples/configs/esp32-s3-touch-lcd-1.54/tft_buttons.py) | Active-low buttons | Minus 0, plus 4 |

This profile uses the [Waveshare pinout](https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.54)
and the generic 16 MiB octal image. On the board, the 40 MHz SPI color test
showed red, green and blue in order, and touch drawing tracked the finger
at rotation 0. These checks did not cover button presses or touch at other rotations.

With s3lcd firmware installed, run these commands from the repository root.

```sh
python3 utils/examples.py --board esp32-s3-touch-lcd-1.54 --run color_test
python3 utils/examples.py --board esp32-s3-touch-lcd-1.54 --run roids
python3 utils/examples.py --board esp32-s3-touch-lcd-1.54 --run mahjong
```

The default SPI clock is **80 MHz**. A five-minute stress test across all
four rotations processed 17,625 frames without visible artifacts, reported
errors or resets. See the [40 and 80 MHz results](#performance-comparisons).
If you see artifacts, set `pclk=40_000_000` in `tft_config.py` and reinstall it.

Check the ST7789 colors and edges, then try the four touch controls in Roids.
For other programs, match `Touch(rotation=...)` to the display rotation.
`read()` returns an `(x, y)` pair or `None` when released. The driver disables
CST816 automatic sleep for polling. Pass an existing bus as `i2c=` when
sharing GPIO41 (SCL) and GPIO42 (SDA) with the IMU or codec.

#### Touch calibration

Run [calibrate_touch.py](examples/configs/esp32-s3-touch-lcd-1.54/calibrate_touch.py)
with the finger or stylus you plan to use.

```sh
python3 utils/examples.py --board esp32-s3-touch-lcd-1.54 --run calibrate_touch
```

Tap the center of each yellow dot and lift between taps. Nine taps fit the
horizontal and vertical scales and offsets. Four more compare the current
and proposed settings on separate targets. Lower mean error is better.
To redo the last tap, **hold anywhere for one second** until the bottom
bar turns green, then lift. Repeat to go back further. This also works
on the results screen and across the two stages.

Choose **Save** to replace the calibration, **Retry** after a missed tap,
or **Cancel** to keep the old settings. Inconsistent readings disable Save.
The saved settings apply to all rotations and survive resets. Reinstalling
the profile leaves them intact. To repeat from the REPL, run
`import calibrate_touch; calibrate_touch.main()`.

For manual adjustment, put an optional
`ws154_calibration.py` in the board root. Set integer `X_SCALE` and `Y_SCALE`
as percentages (100 by default) and `X_OFFSET` and `Y_OFFSET` in pixels
(0 by default). The driver scales each native coordinate, adds its offset,
clips to 0–239 and then rotates. A reduced scale can make the outer pixels
unreachable. Remove the file and reset to restore raw coordinates.

[TinyLander](examples/tiny_lander/README.md#waveshare-esp32-s3-touch-lcd-154)
and Pinball use minus (left) and plus (right). Release minus
during reset because GPIO0 also selects the bootloader.

### WT32-SC01 Plus

The `wt32-sc01-plus` profile targets 16 MiB flash and 2 MiB quad PSRAM.
Check the physical flash capacity with [esptool](#host-tools-and-serial-port)
before flashing. On our N16R2 board, the previous MicroPython image
reported only 8 MiB. The original WT32-SC01 uses a different processor.

The [FT6336 driver](examples/configs/wt32-sc01-plus/tft_touch.py) uses
I2C0 at address `0x38` (SDA 6, SCL 5). Update the
[display configuration](examples/configs/wt32-sc01-plus/tft_config.py)
alongside it. Older configurations assigned GPIO6 to LCD chip select.
Initialize the display before creating `Touch` because both devices share
reset on GPIO4. [Mini Mahjong](examples/mahjong/README.md#wt32-sc01-plus)
and [Roids](examples/roids/README.md#touch-controls) use rotation 1 on both devices.

## Examples

Start with [Choosing an example](examples/README.md#choosing-an-example)
or check the [game compatibility table](examples/README.md#game-compatibility)
for local controls, external buttons and Xbox options.

With the [first display test](#first-display-test) working, run
[Hello](examples/hello.py) on the configured T-Display-S3 LCD.
Press Ctrl-C to stop it.

```sh
mpremote connect "$PORT" run examples/hello.py
```

The [example installer](utils/examples.py) copies the board configuration,
program and assets together. From the repository root, list the boards,
list the programs for your board and try the [color test](examples/color_test.py).

```sh
python3 utils/examples.py --list
python3 utils/examples.py --board t-display-s3 --list
python3 utils/examples.py --board t-display-s3 --port "$PORT" --run color_test
```

Use `--dry-run` to preview files without connecting. For example, to check
the Mini Mahjong installation for the AMOLED model, run

```sh
python3 utils/examples.py --board t-display-s3-amoled --run mahjong --dry-run
```

The [installer guide](examples/README.md#example-installer) covers firmware
flashing, bulk uploads and interactive testing. Browse the
[example catalog](examples/README.md) for more programs.
See the [Mini Mahjong guide](examples/mahjong/) for supported screens,
controls and assets.

### Roids and TinyLander

[Roids](examples/roids/README.md) supports board controls,
[touch](examples/roids/README.md#touch-controls) or an Xbox controller. [TinyLander](examples/tiny_lander/README.md) supports one to
three buttons, T-Embed wheel steering, Waveshare tilt steering and Xbox controls. Once installed, each game
starts on its first import at the MicroPython REPL. Press Ctrl-C to exit.
After a board reset, use the first import again.

| Game | First launch | Play again after Ctrl-C |
| --- | --- | --- |
| Roids with board controls | `import roids` | `roids.main()` |
| Roids with Xbox controls | `import roids_xbox` | `roids_xbox.main()` |
| TinyLander | `import tinylander` | `tinylander.main()` |
| TinyLander with Xbox controls | `import tinylander_xbox` | `tinylander_xbox.main()` |

### Xbox controls with s3pad

The optional s3pad driver reads an Xbox Wireless Controller over Bluetooth
Low Energy. Follow the [s3pad v0.2 setup guide](examples/gamepad/README.md#install-s3pad)
to put `s3pad.py` at `../s3pad/s3pad.py` relative to the s3lcd root.
This file includes the report decoder. When upgrading, reinstall the
monitor or Xbox game with the matching driver.

The tested setup uses a T-Display-S3 LCD
running MicroPython 1.29.0 with s3lcd and a model 1708 controller running
firmware 5.23.6.0.

From the s3lcd root, run one of these commands with `PORT` set to your
board's serial port. The first starts the [gamepad monitor](examples/gamepad/README.md).
The monitor [scales to fit](examples/gamepad/README.md#monitor-compatibility)
a visible area of at least 160 × 80 pixels. Replace `t-display-s3` in the
monitor command with your board profile.
The second starts [Xbox Roids](examples/roids/roids_xbox.py) with all five
actions. The T-Display-S3 LCD and both T-QT Pro variants support
[two-button play](examples/roids/README.md#two-button-controls) with automatic fire.
The third starts TinyLander with Xbox steering and thrust.
The fourth starts [Mini Mahjong](examples/mahjong/README.md#xbox-controls)
with D-pad or left-stick navigation.

```sh
python3 utils/examples.py --board t-display-s3 --port "$PORT" --run gamepad_monitor
python3 utils/examples.py --board t-display-s3 --port "$PORT" --run roids --gamepad xbox
python3 utils/examples.py --board esp32-s3-lcd-1.28 --port "$PORT" --run tinylander --gamepad xbox
python3 utils/examples.py --board esp32-s3-lcd-1.28 --port "$PORT" --run mahjong --gamepad xbox
```

On first use, hold the controller's Pair button until the logo flashes
rapidly. Release all controls once connected. All four examples share the
saved bond, so power on normally next time. In the monitor, press View
to switch between [controls](docs/gamepad_monitor.png) and
[diagnostics](docs/gamepad_diagnostics.png).
If the controller was paired elsewhere, follow the
[reconnection steps](examples/gamepad/README.md#pair-and-reconnect).

## Driver API

Start with the [first display test](#first-display-test) if your board
already has a configuration. To write a configuration, choose a bus
and pass it to [ESPLCD](#esplcd-constructor).

| Task | API |
| --- | --- |
| [Choose a bus](#bus-configuration) | [SPI and QSPI](#spi_bus) · [I80](#i80_bus) · [RGB](#rgb_bus) |
| Configure a panel | [ESPLCD](#esplcd-constructor) · [Custom initialization](#custom-initialization) · [Custom rotations](#custom-rotations) |
| Start a display or change its orientation | [Display control](#display-control) |
| Present complete frames | [Blocking show](#show) · [Asynchronous SPI and I80](#asynchronous-spi-and-i80) · [DMA staging buffers](#dma-staging-buffers) |
| Draw pixels, lines or shapes | [Drawing primitives](#drawing-primitives) · [Polygons](#polygons) |
| Measure and draw a label | [Fixed-width](#fixed-width-bitmap-text) · [Proportional](#proportional-and-monospaced-bitmap-text) · [Vector](#hershey-vector-text) |
| Draw a sprite or photograph | [RGB565](#raw-rgb565-pixels) · [Bitmap](#bitmap-tuples-and-modules) · [JPEG](#jpeg-drawing-and-decoding) · [PNG](#png-drawing-and-screenshots) |
| [Choose a scrolling method](#scrolling) | [Software scrolling](#software-scrolling) · [DMA scrolling](#dma-scrolling) · [Show and scroll](#show-and-scroll) · [Hardware scrolling](#hardware-scrolling) |
| Pack colors or expand a one-bit image | [Helper functions](#helper-functions) |

**Reading the signatures.** Braces enclose optional arguments. Omit
the braces when calling a function. Bus and display constructors accept
keyword arguments. Display methods take positional arguments except for
the keyword-only `detailed_errors` option on `jpg()` and `jpg_decode()`.
Supply the preceding positional arguments to reach an optional one. For example,
`display.circle(20, 20, 8, s3lcd.RED, 128)` sets both color and opacity.
Methods return `None` unless a return value is described.

The [driver source](src/s3lcd.c) contains the C implementations and
MicroPython method registrations.

### API compatibility notes

**Drawing range.** Pass coordinates, dimensions and scroll offsets as
signed 32-bit integers. On ESP32-S3 MicroPython v1.29.0, integer
conversion rejects −2,147,483,648. Use −2,147,483,647 through
2,147,483,647 for portable code. Individual methods may have smaller
limits. Keep polygon vertices near the pivot
and use the translation arguments to place the result on screen.

**Changes in v0.12.0.** Extra positional arguments now raise
`TypeError`. Use `fill(color, alpha)` for translucent fills. `clear()` takes
only an optional byte value. For `bitmap((buffer, width, height), x, y, alpha)`,
omit the sprite index. For `map_bitarray_to_rgb565()`, the last optional
argument is `bg_color`. If you compare exact framebuffer pixels, check
translucent colors, fractional vector text and rotated polygons again.

**Native modules.** The display structure in `s3lcd.h` changed in v0.12.0.
Remove references to `fp`, `work_buffer` and `trans_palette` and recompile
any C code that accesses the structure. The 16-bit coordinate signatures
of `draw_pixel` and `fast_hline` are unchanged.

**SPI and I80 upgrades.** Existing `show()` calls still wait for the frame.
I80 may now use one extra DMA buffer. To recover that memory on a small
board, call `display.dma_buffers(1)` after `display.init()`. Use
`hasattr(display, "dma_buffers")` before calling it on older firmware.
The T-Embed profile now requests 40 MHz. Copy the updated
[configuration](examples/configs/t-embed/tft_config.py) separately.

**Guition upgrade to v0.10.0** — The dedicated image no longer freezes
`tft_config` or `gt911`. Before a non-erasing upgrade, back up customized
files, [install the board modules](#guition-esp32-4848s040c_i) and update
startup scripts. Replace `from gt911 import GT911` with
`from tft_touch import Touch as GT911` to keep existing constructor calls.
After an erase, reinstall the modules before restoring your application.
Use the matching installer. The v0.9.0 installer skips both files.

**JPEG errors.** [JPEG drawing and decoding](#jpeg-drawing-and-decoding)
now include the decoder's explanation in `RuntimeError` messages. Code
that catches `RuntimeError` still works. If you compare the exact message,
pass `detailed_errors=False` on the new firmware. Older firmware does not
accept this keyword. Invalid crop coordinates or dimensions that previously
wrapped or produced an empty buffer can now raise `ValueError`.

**Upgrading an older driver?** Commit `d0d2661` changed drawing defaults,
clipping, alpha blending and scroll fills. If your firmware predates that
commit, including builds from `bf7295b` or the intervening PNG encoder
update `5e74e67`, check these calls before installing new [firmware](firmware/).
The MicroPython version alone does not identify the driver revision.
Existing positional arguments keep their order.

| Affected call | What changes | How to migrate |
| --- | --- | --- |
| [`fill(color, alpha)`](#drawing-primitives) | Earlier builds ignored alpha. The driver now reads it as an integer and blends the color. | For the previous opaque fill, omit alpha or pass 255. Remove placeholders such as `None` to avoid `TypeError`. |
| [`text()` and `write()`](#text-and-fonts) | Alpha now increases opacity. Earlier builds reversed the blend for 0–254. | To reproduce an old fade, use `255 - old_alpha` for 0–254. Keep 255 unchanged. |
| [`write()` and `write_len()`](#proportional-and-monospaced-bitmap-text) | Widths over 65,535 pixels no longer wrap. | Remove any workaround for 16-bit width overflow. |
| [Indexed `bitmap()`](#bitmap-tuples-and-modules) | Partial opacity now blends in framebuffer byte order. Alpha 0 preserves the background. | Remove any background byte-swap workaround. Opaque sprites are unchanged. |
| [`scroll(dx, dy, fill)`](#software-scrolling) | Earlier builds ignored the fill color. Exposed pixels now take that color, including black. | Omit the third argument to keep exposed pixels unchanged. |
| [`polygon()`](#polygons) | Negative angles now rotate the outline. | Pass 0 if you relied on negative angles drawing an unrotated outline. |
| [Bitmap text](#text-and-fonts) and [images](#images-and-bitmaps) | Offscreen copies are clipped. Invalid dimensions, short buffers or malformed glyph tables can raise `ValueError`. Invalid sprite indices raise `OSError`. | Supply the full source and use a valid zero-based index. Pass fonts as modules. |
| [`map_bitarray_to_rgb565()`](#helper-functions) | Missing arguments now raise `TypeError`. A nonpositive width or short output raises `ValueError`. | Pass a display first in the module form. Allocate two bytes per output pixel. |

**Running on older firmware** — Pass explicit colors to `clear()`, `fill()`,
`pixel()`, `line()` and `fill_rect()`. Older bindings required them.
For a translucent screen overlay on those builds, use a full-screen
`fill_rect()`. Keep text and bitmaps fully onscreen until you upgrade.

### Bus configuration

Choose one bus per display. GPIO numbers are integers. The optional
arguments for SPI and I80 are keyword-only. For RGB, only `data` can
be positional.

#### SPI_BUS

`s3lcd.SPI_BUS(spi_host, sck, mosi, dc, {cs, quad_pins, spi_mode, pclk, lcd_cmd_bits, lcd_param_bits, dc_low_on_data, octal_mode, lsb_first, swap_color_bytes})`

**Required arguments**

- `spi_host` selects the ESP-IDF SPI host. The [T-Embed](examples/configs/t-embed/tft_config.py) uses host 1.
- `sck` is the clock GPIO.
- `mosi` is the data output GPIO, also called D0 in QSPI mode.
- `dc` is the data/command GPIO. Use `-1` for RM67162 QSPI.

**Optional arguments**

- `cs` selects the chip-select GPIO. The default `-1` disables hardware chip select.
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
  The Waveshare ESP32-S3-Touch-LCD-1.54 defaults to 80 MHz. After changing
  the clock, copy `tft_config.py` to the board and reset it. Check moving
  graphics for stray pixels or streaks. No firmware rebuild is needed.
  On ESP32-S3 with ESP-IDF 5.5.1, requests for 50 or 60 MHz select 40 MHz,
  and requests above 60 MHz through 80 MHz select 80 MHz.
- `lcd_cmd_bits` and `lcd_param_bits` set the command and parameter widths in bits. Both default to 8.
- `dc_low_on_data` defaults to 0. Set it to 1 for low D/C during data and high D/C during commands.
- `octal_mode` requests eight data lines. Leave it disabled for SPI and RM67162 QSPI. This setting is independent of octal PSRAM.
- `lsb_first=True` transmits each byte least significant bit first.
- `swap_color_bytes=True` exchanges the two bytes in each RGB565 pixel during transfer. This is independent of the RGB/BGR channel order. The last three flags default to `False`.

#### I80_BUS

`s3lcd.I80_BUS(data, dc, wr, {rd, cs, pclk, bus_width, lcd_cmd_bits, lcd_param_bits, dc_idle_level, dc_cmd_level, dc_dummy_level, dc_data_level, cs_active_high, reverse_color_bits, swap_color_bytes, pclk_active_neg, pclk_idle_low})`

Pass `data` as a tuple of eight GPIO numbers in D0 through D7 order.
`dc` selects the data/command GPIO and `wr` selects the write strobe.
The [T-Display-S3 LCD configuration](examples/configs/t-display-s3/tft_config.py)
shows the pin order and how to hold the read line inactive.

| Optional argument | Default | Purpose |
| --- | --- | --- |
| `rd` | `-1` | Read GPIO. The current write-only driver stores this value but does not drive the line. Configure it in the board file if needed. |
| `cs` | `-1` | Chip-select GPIO. The default disables hardware chip select. |
| `pclk` | `10_000_000` | Requested write clock in Hz. |
| `bus_width` | `8` | Data width in bits. Keep this at 8 because the current bus setup routes only D0 through D7. |
| `lcd_cmd_bits`, `lcd_param_bits` | `8` each | Command and parameter widths in bits. |
| `dc_idle_level`, `dc_cmd_level`, `dc_dummy_level` | `0` each | D/C level when idle, sending a command or sending dummy cycles. |
| `dc_data_level` | `1` | D/C level during data transfers. |
| `cs_active_high` | `False` | Assert chip select high. |
| `reverse_color_bits` | `False` | Reverse the bit order of color data. |
| `swap_color_bytes` | `False` | Exchange the two bytes of each RGB565 pixel. |
| `pclk_active_neg` | `False` | Use the falling clock edge for writes. |
| `pclk_idle_low` | `False` | Hold the write clock low when idle. |

#### RGB_BUS

`s3lcd.RGB_BUS(data, *, de, pclk, hsync, vsync, freq, pclk_active_neg=False, double_buffer=False, zero_copy=False, dirty_tracking=False, bounce_buffer_lines=0)`

Requires ESP-IDF 5.3 or later on an RGB-capable target with PSRAM.
Pass 16 GPIO numbers in RGB565 bit order (D0 through D15), the data-enable
and pixel-clock GPIOs, and the pixel frequency in Hz. Each sync tuple contains
`(gpio, pulse_width, back_porch, front_porch)`. Horizontal timings count pixel
clocks and vertical timings count lines. Each pulse width and porch
must be between 1 and 255. Use distinct output-capable GPIOs for all
20 signals. The constructor raises `ValueError` for duplicate pins,
invalid timings or a nonpositive frequency. Set `pclk_active_neg=True`
if the panel needs the falling pixel-clock edge. See the
[Guition timing configuration](examples/configs/esp32-4848s040c_i/tft_config.py).

Set `bounce_buffer_lines` to stage RGB565 scanout through two internal RAM
buffers. The default of zero streams directly from PSRAM. With buffering,
ESP-IDF copies rows from PSRAM while DMA reads the other buffer. This costs
CPU time and `4 * native_width * bounce_buffer_lines` bytes of internal RAM
(19,200 bytes for 10 lines at 480 pixels). ESP-IDF 5.5.1 checks the transfer
count at VSYNC and restarts DMA if it missed a buffer. Flash writes can
still interrupt refills while the cache is disabled.

Use a positive line count that divides the native height into an even number
of chunks, at least four. Each chunk must contain at least 2,048 pixels.
A negative count raises `ValueError` at construction. The driver checks the
dimensions during `init()`. Bounce buffers work alongside double buffering.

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
blanking, two 4 KiB descriptors and both bounce buffers when enabled.
Time spent drawing counts toward the wait. A VSYNC timeout raises `OSError`.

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

Use [`scroll_dma()`](#dma-scrolling) to start a frame from the last
displayed image in untracked zero-copy mode. Use [`scroll()`](#software-scrolling)
to move pixels already in the drawing buffer. The command methods `reset()`, `idle_mode()`,
`vscrdef()` and `vscsad()` are unavailable on this bus.

### ESPLCD constructor

`s3lcd.ESPLCD(bus, width, height, {reset, rotations, rotation, software_rotation, dual_cs, custom_init, color_space, inversion_mode, idle_mode, dma_rows, options})`

Pass a bus object and the panel’s native width and height in pixels.
The remaining arguments are keyword-only.

| Argument | Purpose |
| --- | --- |
| `reset` | Reset GPIO for SPI or I80. Defaults to `-1` for software reset. |
| `rotation` | Initial orientation index, 0 through 3. Defaults to 0. |
| `dual_cs` | Optional pair of active-low GPIOs for two identical SPI panels mounted 180° apart. Use `software_rotation=True`, omit bus `cs` and pass twice the native height of one panel. |
| `software_rotation` | Rotate pixels during SPI transfers. Defaults to `False`. Requires native dimensions and cannot be combined with `rotations`. |
| `rotations` | Override the SPI or I80 [rotation table](#custom-rotations). |
| `custom_init` | Supply a [controller startup sequence](#custom-initialization) for SPI or I80. |
| `color_space` | Choose `s3lcd.RGB` (default) or `s3lcd.BGR` for SPI or I80. |
| `inversion_mode` | Defaults to `True`. Use `False` for normal RGB output and for the RM67162 and JD9613 configurations. |
| `idle_mode` | The constructor accepts this flag but initialization ignores it. Call `display.idle_mode(True)` after `init()` on a compatible controller. |
| `dma_rows` | Rows per SPI or I80 transfer. Defaults to 16. Larger transfers use more DMA-capable memory. |
| `options` | Combine `s3lcd.WRAP_H` and `s3lcd.WRAP_V` with `\|`, or use `s3lcd.WRAP` for both axes. Applies to pixels, lines, polygons and Hershey text. |

The constructor returns a display object. It allocates the first DMA
buffer for SPI or I80 and can raise `OSError` if there is insufficient
DMA-capable memory. Reduce `dma_rows` to lower this allocation. Call
`init()` before using the display. The RGB565 drawing buffer requires
`2 * width * height` bytes. See [RGB buffering](#rgb_bus) for the memory
cost of each RGB mode.

SPI, QSPI and I80 use two DMA buffers for multi-block transfers when memory permits. While one block is
sent, the driver copies the next block from the framebuffer and swaps
color bytes if requested. Each buffer uses `2 × max(width, height) × dma_rows`
bytes. On a 240 × 240 display at 16 rows, that's 7,680 bytes per buffer.
If the second buffer doesn't fit, the driver uses one buffer.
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

#### DMA staging buffers

After `display.init()`, use `display.dma_buffers()` to read the current
number of staging buffers on SPI or I80. Call `display.dma_buffers(2)`
to allocate a second buffer or `display.dma_buffers(1)` to release it.
The method returns the active count. Change the setting between frames,
outside a `pipeline()` callback.

A second buffer lets the CPU copy the next group of rows while DMA sends
the previous group. Both `show()` and `pipeline()` use this setting.
At 320 × 170 with 16 rows per block, the extra buffer costs 10,240 bytes
of DMA-capable memory. If allocation fails, the display remains in
single-buffer mode and raises `OSError(ENOMEM)`. The two full framebuffers
used by `pipeline()` are separate from these small staging buffers.

On a 20 MHz T-Display-S3, a repeated 320 × 170 `show()` took 7.99 ms
with one staging buffer and 6.32 ms with two. In a separate three-floor
Vault comparison, native blocking gameplay rose from 35.0 to 37.6 FPS.
Native `pipeline()` gameplay rose from 42.3 to 42.8 FPS across two
runs with reversed buffer order. Rendering already overlaps most of the
transfer in that mode.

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
- [Guition](examples/configs/esp32-4848s040c_i/tft_config.py) and
  [T-RGB H583](examples/configs/t-rgb/tft_config.py) initialize the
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

The examples below use `display` for the object returned by
`tft_config.config()`. To run a drawing example, put it inside the
`try` block of the [first display test](#first-display-test), with
`s3lcd` imported and the display initialized.

#### `init()` and `deinit()`

Call `display.init()` once before drawing. It claims the bus, initializes
the panel, applies the initial rotation and prepares the framebuffer.
For SPI and I80, the driver resets the controller and runs either its
built-in setup or your [custom initialization](#custom-initialization).

Call `display.deinit()` to release the panel, buffers and bus. Prefer
`tft_config.deinit(display)` when using a board configuration so its
shutdown code also runs. Use `try` and `finally` to release the display
even if the program stops with Ctrl-C. To start again, create a new
display object. Reinitializing an SPI or I80 object raises `ValueError`.

#### Asynchronous SPI and I80

`display.pipeline(draw, count)` calls a zero-argument function once per frame.
The first call draws a complete frame. The driver then sends that frame by DMA
while the next call draws into a second RGB565 buffer. The method returns
after the final transfer and leaves the last frame available for drawing.

Use a positive frame count and redraw every pixel each time. The call
runs the batch synchronously from Python’s perspective. Poll input inside
`draw` for responsive controls. Use `show()` for partial redraws. The temporary
framebuffer costs `width × height × 2` bytes (108,800 bytes at 320 × 170),
plus the sender task and synchronization objects. Use one SPI or I80 display with
hardware rotation. RGB, dual panels and software rotation are unsupported.
The pipeline inherits the display’s [DMA staging buffers](#dma-staging-buffers).
On the T-Display-S3, Vault calls `display.dma_buffers(1)` after initialization
to reclaim 10 KiB while retaining asynchronous full-frame transfers.

This example uses the T-Embed or the parallel T-Display-S3 profile.

```python
import tft_config

display = tft_config.config(rotation=tft_config.WIDE)
display.init()
x = 0

def draw():
    """Draw one complete frame of a moving white square."""
    global x
    display.fill(0)
    display.fill_rect(x, 40, 16, 16, 0xffff)
    x = (x + 2) % (display.width() - 15)

try:
    use_pipeline = (getattr(tft_config, "ASYNC_SPI", False)
                    or (getattr(tft_config, "BOARD", "") == "t-display-s3"
                        and hasattr(display, "dma_buffers")))
    if use_pipeline and hasattr(display, "pipeline"):
        display.pipeline(draw, 120)
    else:
        for _ in range(120):
            draw()
            display.show()
finally:
    display.deinit()
```

Keep `show()`, panel commands, DMA scrolling and teardown outside the
callback. These operations raise `OSError` with code 16 (busy) during a batch.
If the callback raises, the driver waits for any submitted frame, releases
the worker and propagates the exception. Redraw the full screen before
resuming. The usual [DMA timeout rules](#dma-timeouts) apply.

The [combined firmware images](firmware/README.md) support both buses.
Earlier experimental SPI-only builds expose `pipeline()` but reject I80.
The example checks for `dma_buffers()` on the T-Display-S3 to distinguish
the current images from those builds. It uses `show()` on older firmware.

#### `show()`

Present the current framebuffer. Group all drawing for one frame before
calling `show()`. For example, draw the background, tiles and selection
border, then present them together. For continuous scrolling,
[`show_scroll_dma()`](#show-and-scroll) can prepare the next frame during
the transfer.

- **SPI, QSPI and I80** send the entire frame in blocks and wait for the
  last transfer to finish. Completion means the controller received the
  pixels. The panel may still be scanning them out. See [DMA timeouts](#dma-timeouts).
- **RGB** copies or swaps buffers according to the [RGB bus settings](#rgb_bus).
  In zero-copy mode without dirty tracking, redraw the next frame or
  start it with [`scroll_dma()`](#dma-scrolling).
- **Dual SPI panels** receive successive halves of the same frame. Draw
  across the seam using ordinary display coordinates.

#### `width()`, `height()` and `rotation(r)`

`width()` and `height()` return integer pixel counts in the current
orientation. `rotation(r)` selects one of four orientations. It changes
the coordinate system without rotating the existing image in memory.
Query the dimensions again and redraw the scene.

| Index | Orientation relative to the board's rotation 0 |
| --- | --- |
| 0 | Initial entry in the rotation table |
| 1 | One quarter turn |
| 2 | Half turn |
| 3 | Three quarter turns |

For board-independent code, use `tft_config.WIDE` or `tft_config.TALL`.
See [custom rotations](#custom-rotations) for offsets and axis directions.
RGB zero-copy mode only supports rotation 0.

```python
display.rotation(tft_config.WIDE)
w, h = display.width(), display.height()
display.fill(s3lcd.BLACK)
display.rect(0, 0, w, h, s3lcd.WHITE)
display.show()
```

#### Controller commands

These methods take effect immediately. They do not modify the drawing
buffer or require a call to `show()`.

| Method | Behavior |
| --- | --- |
| `inversion_mode(value)` | Pass `True` to enable color inversion or `False` to disable it. Choose the setting that gives correct colors on your panel. |
| `idle_mode(value)` | Pass `True` to send the controller's idle-on command or `False` to leave idle mode. The effect depends on the controller. This does not switch the backlight off. |
| `reset()` | Pulse the configured reset GPIO or issue a software reset when `reset=-1`. The driver does not replay the startup commands or redraw the screen. |

`idle_mode()`, `reset()` and the [hardware scroll commands](#hardware-scrolling)
require a command bus. They raise `NotImplementedError` on RGB panels.
After a controller reset, use the normal shutdown and initialization
sequence to restore the panel settings.

### Drawing primitives

Coordinates are integers in pixels. The upper left pixel is `(0, 0)`.
Positive x goes right and positive y goes down. The last pixel is
`(display.width() - 1, display.height() - 1)`. Width and height are
pixel counts. A rectangle at `(5, 8)` with width 10 covers columns 5–14.

Use an RGB565 integer, a [named color](#helper-functions), or a value
from `s3lcd.color565()`. Shape colors default to `s3lcd.WHITE`.
For shapes, `alpha` controls how much of the new color
is mixed into the existing pixels. Use 0 to leave them unchanged, 128
for approximately half opacity, or 255 for opaque drawing (the default).
Version 0.12.0 rounds each blended RGB565 channel to the nearest value.
Adjacent polygon edges blend their shared endpoint once. Separate drawing
calls can still blend the same pixel more than once.

#### `clear({value})` and `fill({color, alpha})`

`clear()` repeats the low byte of `value` throughout the framebuffer.
`clear(0)` sets every pixel to black, `clear(255)` sets every pixel to
white and `clear(0x12)` produces the RGB565 value `0x1212`.

`fill()` uses a full RGB565 color. Both methods default to black.
Only `fill()` accepts alpha. **Compatibility change** — older versions
ignored this argument. Omit it for an opaque fill.

```python
display.fill(s3lcd.BLUE)
display.fill(s3lcd.BLACK, 128)  # Dim the whole screen on updated firmware
display.show()
```

#### Pixels and lines

| Method | Parameters and behavior |
| --- | --- |
| `pixel(x, y {, color, alpha})` | Set one pixel. There is no pixel readback form. |
| `line(x0, y0, x1, y1 {, color, alpha})` | Draw from the start point to the end point, including both endpoints. |
| `hline(x, y, width {, color, alpha})` | Draw a horizontal run of `width` pixels starting at the left end. |
| `vline(x, y, height {, color, alpha})` | Draw a vertical run of `height` pixels starting at the top end. |

For fully visible shallow or steep lines, the renderer groups consecutive
pixels into horizontal or vertical runs.

For a crosshair centered on the screen, use an odd length so both arms
extend the same distance from the center.

```python
x, y = display.width() // 2, display.height() // 2
display.hline(x - 8, y, 17, s3lcd.GREEN)
display.vline(x, y - 8, 17, s3lcd.GREEN)
display.pixel(x, y, s3lcd.WHITE)
display.show()
```

#### Rectangles and circles

| Method | Parameters and behavior |
| --- | --- |
| `rect(x, y, width, height {, color, alpha})` | Draw a one-pixel outline with its upper left corner at `(x, y)`. |
| `fill_rect(x, y, width, height {, color, alpha})` | Fill a rectangle from its upper left corner. |
| `circle(x, y, radius {, color, alpha})` | Draw a circular outline centered at `(x, y)`. |
| `fill_circle(x, y, radius {, color, alpha})` | Fill the disk centered at `(x, y)`. |

Use positive dimensions and a nonnegative radius. To draw a filled
circle with a contrasting rim, draw the fill first.

```python
x, y = display.width() // 2, display.height() // 2
display.fill_circle(x, y, 12, s3lcd.RED)
display.circle(x, y, 12, s3lcd.WHITE)
display.show()
```

#### Polygons

- `polygon_center(points)` returns the area centroid as an integer
  `(cx, cy)` tuple, truncating toward zero. Supply at least three vertices.
  Zero signed area raises `ValueError`.
- `polygon(points, x, y {, color, alpha, angle, cx, cy})` connects
  successive vertices. Repeat the first point at the end to close the outline.
- `fill_polygon(points, x, y {, color, alpha, angle, cx, cy})` fills the
  enclosed area and closes the last edge automatically. A scan line with
  more than 32 edge intersections raises `RuntimeError`.

Pass a list or tuple of integer `(px, py)` pairs in drawing order.
The driver rotates those local coordinates around `(cx, cy)` (default
`(0, 0)`), then adds the screen offset `(x, y)`. Angles are in radians
and default to zero. Positive angles turn clockwise on screen.
Negative angles turn counterclockwise for both outlines and fills.
**Compatibility change** — earlier `polygon()` ignored negative angles.
Use zero for an unrotated outline.

Local coordinates must fit signed 32-bit integers before and after rotation.
The angle and quarter-turn detection use single precision. Recognized
quarter turns use exact integer arithmetic, even across multiple
revolutions. Other rotations use single
precision for the sine, cosine and coordinates before rounding to the
nearest pixel. A vertex near a half-pixel boundary can move by one pixel
across builds or platforms. Very large distances from the pivot can lose
several pixels of precision or make nearby vertices coincide.
Fills include single-pixel spans in either winding direction. Collinear
paths produce no fill, including paths that become collinear after rounding.

```python
import math

points = [(0, 0), (24, 8), (0, 16)]
cx, cy = display.polygon_center(points)
x, y = display.width() // 2 - cx, display.height() // 2 - cy
angle = math.pi / 6
display.fill_polygon(points, x, y, s3lcd.CYAN, 180, angle, cx, cy)
display.polygon(points + [points[0]], x, y, s3lcd.WHITE, 255, angle, cx, cy)
display.show()
```

See [watch.py](examples/watch/watch.py) and [roids_core.py](examples/roids/roids_core.py)
for animated examples.

### Text and fonts

Choose the method that matches the font module. Each renderer reads a
different data format.

| Font format | Draw | Measure before drawing |
| --- | --- | --- |
| [Fixed-width bitmap](fonts/bitmap/) | `text()` | `len(s) * font.WIDTH` for supported single-byte characters |
| [Converted TrueType](fonts/truetype/) | `write()` | `write_len()` |
| [Hershey vector](fonts/vector/) | `draw()` | `draw_len()` |

`text()` and `write()` clip glyphs at all four edges without wrapping.
Clipping preserves character spacing and the full width returned by
`write()`. Foreground defaults to white, background to black and alpha
to 255. Use `s3lcd.TRANSPARENT` for the background to preserve the pixels
between strokes.

**Compatibility change** — alpha 0 now leaves the display unchanged.
Alpha 255 still draws solid text. To preserve a fade designed for the
old reversed blend, see the [migration table](#api-compatibility-notes).

#### Fixed-width bitmap text

`text(font, s, x, y {, fg, bg, alpha})` draws from the upper left of the
first character. Pass a string, a `bytes` object or an integer character
code. The driver reads one byte per character and skips codes outside
the font's `FIRST` to `LAST` range. An integer uses its low eight bits.
Use `s3lcd.TRANSPARENT` for `fg` to paint only the background. Fixed-width
font modules must store whole bytes per row (a multiple of eight pixels).

```python
import vga1_8x8 as font

display.fill(s3lcd.BLUE)
display.text(font, "LCD", 4, 4, s3lcd.WHITE, s3lcd.TRANSPARENT)
display.show()
```

#### Proportional and monospaced bitmap text

`write(font, s, x, y {, fg, bg, alpha})` renders a UTF-8 string and
returns the number of pixels advanced horizontally. The upper left of
the first glyph is `(x, y)`. Characters missing from the font's `MAP`
are skipped. Use [font2bitmap.py](utils/font2bitmap.py) to include the
characters needed by your application.

`write_len(font, s)` returns the same width in pixels without drawing.
Use it to center a label or check whether it fits. Both methods now report
the full advance even for strings wider than 65,535 pixels. Older builds
wrapped the result at 16 bits.

```python
import NotoSans_32 as font

label = "Ready"
width = display.write_len(font, label)
if width <= display.width() and font.HEIGHT <= display.height():
    x = (display.width() - width) // 2
    y = (display.height() - font.HEIGHT) // 2
    display.write(font, label, x, y, s3lcd.YELLOW, s3lcd.TRANSPARENT)
    display.show()
```

#### Hershey vector text

`draw(font, s, x, y {, color, scale, alpha})` draws the strokes of each
character as lines. The origin is the pen position at the left of the
first character. Strokes can extend above and below `y`. Pass a string
or an integer character code. The renderer handles codes 32 through 127
and leaves the area between strokes unchanged.

`scale` is an integer or float multiplier, default 1. The default stroke
color is white and the default alpha is 255. `draw_len(font, s {, scale})`
returns the scaled advance in pixels. Use the same scale for both calls.
Scale must be finite and between -8,421,504 and 8,421,504 inclusive.
Non-finite scales raise `ValueError`. Larger magnitudes and scaled pen
advances outside the signed 32-bit range raise `OverflowError`.
The pen retains fractional advances between characters and rounds at
placement, so measuring a whole string can differ from adding widths
measured one character at a time.

Opaque glyphs use the line renderer without a coverage mask.
Translucent strokes blend once per pixel within each glyph, including
crossings and wrapped edges. Overlapping glyphs blend separately. The
coverage mask uses one bit per pixel in the glyph's clipped bounding
rectangle. Masks over 128 bytes use temporary heap memory. A glyph covering
a full 480 × 480 display needs 28,800 bytes for its mask.

```python
import romans

scale = 0.75
width = display.draw_len(romans, "S3", scale)
display.draw(romans, "S3", (display.width() - width) // 2,
             display.height() // 2, s3lcd.CYAN, scale)
display.show()
```

### Images and bitmaps

Choose the call by the data you already have. All drawing calls place
the upper left pixel at `(x, y)`. `bitmap()` and `blit_buffer()` clip at
the screen edges, retaining the original source row width. Version 0.12.0
also clips JPEG and PNG drawing, including negative destinations. A failed
decode can leave some pixels drawn. Call `show()` to present the result.

| Input | Method |
| --- | --- |
| Packed RGB565 pixels | `blit_buffer()` |
| RGB565 tuple or indexed bitmap module | `bitmap()` |
| Compressed JPEG to draw once | `jpg()` |
| JPEG to crop or reuse as a sprite | `jpg_decode()`, then `bitmap()` |
| Compressed PNG with optional transparency | `png()` |
| Framebuffer to save as a PNG file | `png_write()` |

#### Raw RGB565 pixels

`blit_buffer(buffer, x, y, width, height {, alpha})` copies pixels from
a readable buffer into the display. Supply at least `2 * width * height`
bytes even when only part of the image is visible. Nonpositive dimensions
or a short source raise `ValueError`. Store rows from top to bottom with
no padding, and pixels from left to right. Each pixel is a little-endian
RGB565 value on ESP32-S3.
The bus handles any byte swap required by the panel.

The source may overlap the destination in the framebuffer. If the source
and display row widths differ, the driver may copy the visible region
first. Allow two temporary bytes per visible pixel in that case.

```python
# Eight rows of eight red pixels. RGB565 red is 0xF800.
pixels = b"\\x00\\xf8" * (8 * 8)
display.blit_buffer(pixels, 0, 0, 8, 8)
display.blit_buffer(pixels, 8, 0, 8, 8, 128)
display.show()
```

#### Bitmap tuples and modules

`bitmap((buffer, width, height), x, y {, alpha})` accepts the three-item
tuple returned by `jpg_decode()`. The first item contains RGB565 pixels.
An incorrect tuple length or an undersized buffer raises `ValueError`.

`bitmap(module, x, y {, index, alpha})` reads a module's `WIDTH`, `HEIGHT`,
`BPP`, `PALETTE` and `BITMAP` fields. If the module defines `BITMAPS`,
select an image with a zero-based index. The default index is 0.
Negative indices and indices at or above the image count raise `OSError`.
For a single image without `BITMAPS`, only index 0 is valid.
Use 1–8 bits per pixel and a palette entry for each visible color index.
A short bitmap or missing palette entry raises `ValueError`.

The fourth argument has different meanings in these calls. For a tuple
it sets opacity. For a module it selects the image, so use
`display.bitmap(sprites, x, y, 0, 128)` for the first image at half opacity.
The default alpha is 255. **Compatibility change** — indexed images now
convert palette colors to framebuffer byte order before blending. This
keeps background colors intact at alpha 0 and corrects translucent colors.

Use [imgtobitmap.py](utils/imgtobitmap.py) for a single image,
[sprites2bitmap.py](utils/sprites2bitmap.py) for a sprite sheet, or
[monofont2bitmap.py](utils/monofont2bitmap.py) for a
[monospaced font](examples/mono_fonts/).

#### JPEG drawing and decoding

`jpg(source, x, y)` decodes directly into the framebuffer at the given
position. `source` can be a filename string on the device or a `bytes`
object containing the compressed file. Use `bytes(data)` if you have a
`bytearray`. The same input forms work with `jpg_decode()` and `png()`.
Read-only VFS streams can omit `write()` and `tell()`. Provide `readinto()`
and `close()`, plus `seek()` for JPEG decoders that skip input bytes.

`jpg_decode(source)` returns `(buffer, width, height)` without drawing.
The buffer is a new RGB565 `bytearray`. It uses two bytes per decoded pixel.
For example, a 320 × 240 image needs 153,600 bytes for the returned pixels,
plus decoder working memory.

`jpg_decode(source, x, y, width, height)` selects a rectangle in the
**source image**. Supply all four region arguments together. Use a
positive size and a nonnegative origin. The returned buffer keeps the
requested dimensions. Pixels outside the source image are black. Negative
origins, zero dimensions and crops too large to represent raise `ValueError`.

Both methods accept the keyword-only option `detailed_errors=True` and
raise `RuntimeError` if TJpgDec fails while preparing the image or
decompressing its pixels. By default the message identifies the
stage, likely cause, symbolic result and numeric code. For example, a
progressive JPEG can produce the following error.

```text
RuntimeError: jpg prepare failed. Unsupported JPEG format (JDR_FMT3), code 8.
```

Try exporting the image as a baseline RGB JPEG. To keep the earlier
message format, pass the keyword-only option `detailed_errors=False`.
The same failure then reads `RuntimeError: jpg prepare failed: 8.`
File errors such as a missing path still raise `OSError`.

```python
display.jpg("photo.jpg", 0, 0, detailed_errors=False)
sprite = display.jpg_decode("photo.jpg", 16, 16, 32, 32, detailed_errors=False)
```

To draw the same crop twice, copy [logo-64x64.jpg](examples/jpg_tests/logo-64x64.jpg)
to the device and decode it once.

```python
sprite = display.jpg_decode("logo-64x64.jpg", 16, 16, 32, 32)
display.bitmap(sprite, 0, 0)
display.bitmap(sprite, 36, 0, 128)
display.show()
```

See [jpg_tests.py](examples/jpg_tests/jpg_tests.py) for file and buffer examples.

#### PNG drawing and screenshots

`png(source, x, y)` decodes a PNG from a filename string or compressed
`bytes`. The decoder blends the PNG's alpha channel with the existing
pixels, so draw the background first. Each sample blends once, including
in interlaced Adam7 images. The decoder ignores PNG gamma metadata.
It uses 8-bit channel values directly and rounds other sample depths
to 8 bits before converting to RGB565.

The decoder accepts padding after the compressed stream in the final
IDAT chunk and checks the entire chunk's CRC.
Incomplete streams and checksum failures raise `RuntimeError`.
Call `png()` outside the `pipeline()` callback to avoid `OSError(EBUSY)`.
See [png_bounce.py](examples/png_tests/png_bounce.py).

`png_write(filename)` saves the entire drawing buffer as a PNG on the
device. `png_write(filename, x, y, width, height)` saves a rectangle of
that buffer. Pass all four region arguments or omit all four. The return
value is the file size in bytes. An empty rectangle or one outside the
framebuffer returns 0. The encoder reads exactly the requested rows.
The encoder accepts up to 853 pixels per row. On wider displays, save
narrower rectangles. A wider export raises `ValueError` before the file
is opened. An I/O error can leave a partial file.
Use a new filename to avoid overwriting an existing image.

To capture a newly drawn frame, save it **before** `show()`. This matters
when an RGB buffer swap changes which buffer is available for drawing.

```python
size = display.png_write("capture.png", 0, 0, 32, 32)
print("PNG bytes", size)
display.show()
```

See [png_write.py](examples/png_tests/png_write.py) for a complete example.

### Scrolling

Choose a method by deciding which frame to display and where to draw the
next pixels. The first three methods work on SPI, QSPI, I80 and RGB.

| Method | Frame order | Extra framebuffer | Best use |
| --- | --- | --- | --- |
| [`scroll()`](#software-scrolling) | Shift in place, draw, then show | None | Limited memory or CPU scrolling |
| [`scroll_dma()`](#dma-scrolling) | Shift, draw, then show | Up to one | Accelerated shifts or copying the last zero-copy RGB frame |
| [`show_scroll_dma()`](#show-and-scroll) | Show the current frame and prepare the next shift | Up to one | Continuous scrolling on SPI, QSPI or I80 |
| [`vscrdef()` and `vscsad()`](#hardware-scrolling) | Change the panel's first visible row immediately | None | Vertical scrolling on compatible controllers |

Both DMA methods reuse the same second surface on buffered displays
and use the CPU for the shift when acceleration is unavailable.
Zero-copy RGB uses the two existing panel buffers. See
[performance comparisons](#performance-comparisons) for measurements and
[DMA implementation and limitations](#dma-implementation-and-limitations)
for memory and transfer requirements.

#### Software scrolling

`scroll(xstep, ystep {, fill})` moves pixels within the drawing buffer.
Positive steps move right and down. Negative steps move left and up.
Pixels that move off the edge are lost. Omitting `fill` leaves exposed
pixels unchanged. Passing a color paints the exposed strips. If either
step reaches or exceeds its screen dimension in magnitude, omitting
`fill` leaves the whole buffer unchanged and supplying it fills the
whole buffer. Two zero steps always leave the buffer unchanged.

**Compatibility change** — older versions ignored the third argument.
Remove it to retain the old behavior. On updated firmware, move a graph
left by one pixel and clear the new column with a single call.

```python
display.scroll(-1, 0, s3lcd.BLACK)
x = display.width() - 1
display.pixel(x, display.height() // 2, s3lcd.GREEN)
display.show()
```

#### DMA scrolling

`scroll_dma(xstep, ystep {, fill})` uses the same directions and exposed-edge
fill rules as [`scroll()`](#software-scrolling). Both methods finish the
shift before returning. Draw the new content, then call `show()`.

**Buffered displays** can scroll immediately after `init()`. Repeated calls
accumulate, and a zero shift does nothing. The driver allocates a second
surface on demand and reuses it until `deinit()`. A 222 × 480 T-Display-S3
Pro needs 213,120 extra bytes. Small transfers, insufficient heap or
unavailable DMA channels fall back to in-place CPU scrolling.

**Zero-copy RGB** requires a successful first `show()`. Each call replaces
the drawing buffer, discarding unsent edits. Calling twice before `show()`
reads the same displayed frame both times. Omitting `fill` preserves the
exposed pixels from that frame. Use `scroll_dma(0, 0)` to copy it unchanged.
Dirty tracking or a nonzero direct rotation raises `ValueError`. Calling
before the first presentation raises `OSError`.

On the Guition, create the display with `tft_config.config(zero_copy=True)`, initialize
it and run the following inside the display's `try` block.

```python
display.fill(s3lcd.BLACK)
display.show()
x = display.width() - 1
for y in range(display.height()):
    display.scroll_dma(-1, 0, s3lcd.BLACK)
    display.pixel(x, y, s3lcd.CYAN)
    display.show()
```

#### Show and scroll

`show_scroll_dma(xstep, ystep {, fill})` **shows the current frame first**
and prepares a shifted copy for the next frame. It has the same effect as
`show()` followed by [`scroll_dma(xstep, ystep, fill)`](#dma-scrolling).
Both operations finish before the method returns `None`.

Use it when you know the next shift as you present the current frame.
Draw new pixels after the call. The next call presents those edits.
Call `show()` once at the end to display the final frame.

```python
display.fill(s3lcd.BLACK)
x = display.width() - 1
for y in range(display.height()):
    display.show_scroll_dma(-1, 0, s3lcd.BLACK)
    display.pixel(x, y, s3lcd.CYAN)
display.show()
```

Omit `fill` to preserve the exposed pixels. A zero shift still presents
the frame. To display the shifted image immediately, use `scroll_dma()`,
draw any new content and then call `show()` instead.

- **SPI, QSPI and I80** can transmit the current image while GDMA reads
  that same image into the second framebuffer. The method reuses the
  buffer allocated by `scroll_dma()`. If acceleration is unavailable,
  the driver performs the operations sequentially.
- **RGB** performs the operations sequentially. Zero-copy RGB requires
  rotation 0 with dirty tracking disabled. The combined call can present
  the first frame itself.

#### Hardware scrolling

On controllers that implement the ST7789 vertical scroll commands,
`vscrdef()` defines a band of controller memory and `vscsad()` selects
which row appears first. These calls act on the panel immediately.
They leave the MicroPython framebuffer unchanged. Use
[software scrolling](#software-scrolling) on RGB panels or when later
drawing must use the shifted pixel positions.

##### `vscrdef(tfa, vsa, bfa)`

The three arguments are row **counts** in the controller's native orientation.

| Argument | Rows |
| --- | --- |
| `tfa` | Fixed area above the scrolling band |
| `vsa` | Height of the scrolling band |
| `bfa` | Fixed area below the scrolling band |

The counts must add up to the height of controller memory, including
hidden rows. These examples assume 320 rows of ST7789 memory. Check the
offsets in your board configuration before using them.

| Visible display | First visible row | Scroll the entire visible area |
| --- | --- | --- |
| 240 × 320 | 0 | `display.vscrdef(0, 320, 0)` |
| 135 × 240 | 40 | `display.vscrdef(40, 240, 40)` |
| 240 × 240 | 0 | `display.vscrdef(0, 240, 80)` |

##### `vscsad(vssa)`

Pass the **absolute controller row** to display immediately below the top
fixed area. Keep it in the range `tfa <= vssa < tfa + vsa`. To wrap a
relative position, use `tfa + (offset % vsa)`. On the 135 × 240 panel
above, present the image once and advance by one row like this.

```python
display.show()
display.vscrdef(40, 240, 40)
display.vscsad(41)
```

Use `display.vscsad(40)` to restore the original start row.

#### DMA implementation and limitations

On ESP32-S3 with ESP-IDF 5.5 or later, the driver requests a GDMA channel
pair on the first eligible copy and releases it at `deinit()`. The same
engine handles non-overlapping PSRAM copies of at least 16 KiB for
scrolling, opaque full-width [RGB565 blits](#images-and-bitmaps) and tuple bitmaps,
and unrotated buffered RGB presentation with double buffering. The CPU
handles unaligned ends, blending, indexed images, strided rectangles and
fills. Earlier supported builds use CPU copies. No application changes
are needed for automatic copies.

A transfer taking longer than 1.5 seconds triggers a check for completion.
The driver keeps the buffers reserved until the hardware signals completion
or ESP-IDF confirms the channel is idle, then raises `OSError`. A permanently
stalled channel may require a hardware reset. After a direct RGB timeout,
call `deinit()` and create a new display.

On the T-Dongle-S3 without PSRAM, both `scroll_dma()` and
[`show_scroll_dma()`](#show-and-scroll) use the CPU for the shift. Neither
allocates a second framebuffer. SPI still uses DMA to send the pixels.
All three scrolling methods delivered about 162 FPS at 40 MHz.

### Helper functions

#### `s3lcd.color565(r, g, b)`

Pass red, green and blue intensities from 0 to 255. The return value
is a 16-bit integer with 5 red bits, 6 green bits and 5 blue bits.
For example, `s3lcd.color565(255, 0, 0)` returns `0xF800` (`s3lcd.RED`).

The `s3lcd` module defines `BLACK`, `BLUE`, `RED`, `GREEN`, `CYAN`, `MAGENTA`,
`YELLOW` and `WHITE`. The value `s3lcd.TRANSPARENT` is a special marker
for [bitmap text](#text-and-fonts). Use alpha for transparent shapes.

#### `display.map_bitarray_to_rgb565(bitarray, buffer, width {, color, bg_color})`

Expand a one-bit image into a caller-supplied writable RGB565 buffer.
Call this method on the display object. It writes into `buffer`, returns
`None` and leaves the framebuffer unchanged until you draw the result.
The module also exports this function. The unbound form requires the
display as its first argument, as in
`s3lcd.map_bitarray_to_rgb565(display, bits, pixels, width)`.

- `bitarray` contains packed rows, most significant bit first. Each row
  starts on a byte boundary. Pad the last byte of a partial row on the right.
- `width` is the number of pixels per row. For an image of height `h`,
  supply exactly `((width + 7) // 8) * h` source bytes.
- Allocate at least `2 * width * h` bytes for `buffer`. The driver
  processes the whole source, including a partial last row. An incomplete
  row contributes eight pixels per supplied byte. A nonpositive width or
  short output buffer raises `ValueError` before any pixels are written.
- Set bits use `color` (default white). Clear bits use `bg_color`
  (default black).

This five-pixel-wide arrow uses one byte per row. The three low bits of
each byte are padding.

```python
bits = bytes((0b00100000, 0b01110000, 0b11111000, 0b00100000, 0b00100000))
pixels = bytearray(5 * 5 * 2)
display.map_bitarray_to_rgb565(bits, pixels, 5, s3lcd.YELLOW, s3lcd.BLUE)
display.blit_buffer(pixels, 0, 0, 5, 5)
display.show()
```

See [bitarray.py](examples/bitarray.py) for an animated sprite example.

## Performance comparisons

Compare full-screen updates and scrolling across the same profiles listed
in [Supported devices](#supported-devices). Board names link to setup notes.
A dash (—) means no confirmed measurement. FPS measures how many frames
the driver processes per second. The display’s physical refresh rate may be lower.

The table records earlier measurements. The T-Embed, T-Display-S3 Pro,
T-QT Pro FN4R2 and Waveshare ESP32-S3-LCD-1.28 were tested at 80 MHz SPI.
Their profiles now default to 40 MHz. The T-Display-S3 LCD row used one
I80 staging buffer. See the [staging comparison](#dma-staging-buffers)
for measurements with two buffers.

| Board | Pixels | Bus | Tested MHz | Show FPS | CPU FPS | DMA FPS | Combined FPS |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| [Banana Pi BPI-Centi-S3](#banana-pi-bpi-centi-s3) | 320×170 | I80 | — | — | — | — | — |
| [Espressif ESP32-S3-BOX](#espressif-esp32-s3-box-and-box-lite) | 320×240 | SPI | 40 | 30.35 | 26.70 | 26.75 | 29.64 |
| [Espressif ESP32-S3-BOX-Lite](#espressif-esp32-s3-box-and-box-lite) | 320×240 | SPI | — | — | — | — | — |
| [Guition ESP32-4848S040C_I](#guition-esp32-4848s040c_i) · default | 480×480 | RGB | 10 | 38.30 | 25.37 | 28.39 | 28.51 |
| Guition ESP32-4848S040C_I · direct scanout | 480×480 | RGB | 12 | 45.38 | 29.31 | 30.41 | 30.42 |
| [LilyGO T-Display-S3 LCD](#lilygo-t-display-s3-lcd) | 320×170 | I80 | 20 | 125.07 | 86.86 | 90.54 | 109.36 |
| [LilyGO T-Display-S3 AMOLED 1.91″](#lilygo-t-display-s3-amoled) | 536×240 | QSPI | 80 | 112.79 | 60.95 | 62.60 | 81.41 |
| [LilyGO T-Display-S3 Pro](#lilygo-t-display-s3-pro) | 480×222 | SPI | 80 | 42.49 | 33.60 | 33.89 | 40.99 |
| [LilyGO T-Dongle-S3](#lilygo-t-dongle-s3) | 160×80 | SPI | 40 | 176.01 | 162.31 | 161.71 | 162.43 |
| [LilyGO T-Embed](#lilygo-t-embed) | 320×170 | SPI | 80 | 79.43 | 63.23 | 63.08 | 75.10 |
| [LilyGO T-HMI](#lilygo-t-hmi) | 320×240 | I80 | 20 | 92.95 | 64.28 | 66.69 | 80.36 |
| [LilyGO T-QT Pro FN4R2](#lilygo-t-qt-pro) | 128×128 | SPI | 80 | 226.33 | 189.40 | 137.03 | 179.18 |
| [LilyGO T-QT Pro N8](#lilygo-t-qt-pro) | 128×128 | SPI | — | — | — | — | — |
| [LilyGO T-RGB H583](#lilygo-t-rgb-h583) | 480×480 | RGB | 8 | 27.19 | 26.87 | 27.08 | 26.83 |
| [LilyGO T-Touch Bar LCD](#lilygo-t-touch-bar-lcd) | 320×40 | SPI | 40 | 164.47 | — | — | — |
| [LilyGO T-Track](#lilygo-t-track) | 294×126 | SPI | 40 | 57.50 | — | — | — |
| [M5Stack AtomS3](#m5stack-atoms3) | 128×128 | SPI | — | — | — | — | — |
| [M5Stack CoreS3](#m5stack-cores3) | 320×240 | SPI | — | — | — | — | — |
| [Waveshare ESP32-S3-LCD-1.28](#waveshare-esp32-s3-lcd-128) | 240×240 | SPI | 80 | 68.63 | 45.45 | 43.89 | 61.87 |
| [Waveshare ESP32-S3-Touch-LCD-1.54](#waveshare-esp32-s3-touch-lcd-154) | 240×240 | SPI | 40 | 39.71 | 34.97 | 34.87 | 38.58 |
| [Waveshare ESP32-S3-Touch-LCD-1.54](#waveshare-esp32-s3-touch-lcd-154) | 240×240 | SPI | 80 | 73.31 | 58.63 | 58.34 | 69.54 |
| [WT32-SC01 Plus N16R2](#wt32-sc01-plus) | 480×320 | I80 | 20 | 35.66 | 20.30 | 20.50 | 25.51 |

### Full-frame pipeline results

The Sunless Vault rendered a 320 × 170 view with the HUD and controller
polling enabled. Each measurement covered 120 scripted frames on each of
three floors with no controller connected. The pipeline timings include
worker startup and the last transfer. These figures measure the full game
loop, including the time spent drawing and transferring pixels.

| Display | Bus clock | Blocking `show()` | `pipeline()` |
| --- | ---: | ---: | ---: |
| T-Embed | 40 MHz SPI | 22.5 FPS | 37.3 FPS |
| T-Display-S3 LCD | 20 MHz I80, one staging buffer | 35.0 FPS | 42.2 FPS |

### Clock and frame rates

**Tested MHz** is the bus or RGB pixel clock used for each measurement.
Start with the default in your board's `tft_config.py`. The Guition default
uses 10 MHz and two 10-line bounce buffers. The older Guition and T-RGB
H583 results used direct scanout. To reproduce those settings, use
`tft_config.config(freq=12_000_000, bounce_buffer_lines=0)` on the Guition
and `tft_config.config(freq=8_000_000, bounce_buffer_lines=0)` on the T-RGB.

**Show FPS** measures `show()` alone. The other three columns include a
one-pixel left shift with black fill on every frame.

- **CPU** runs `scroll()` followed by `show()`.
- **DMA** runs `scroll_dma()` followed by `show()`.
- **Combined** runs [`show_scroll_dma()`](#show-and-scroll) to display the
  current frame and prepare the next shift.

To repeat a measurement, match the clock in `tft_config.py` to the table
and run [scroll_dma.py](examples/scroll_dma.py) from the repository root
with the [serial port](#host-tools-and-serial-port) set. The benchmark
also reports shift times and extra heap use.

```sh
mpremote connect "$PORT" run examples/scroll_dma.py
```

The script defaults to landscape on rectangular displays. Use
`scroll_dma.main(rotation=0)` for the portrait test on the T-Display-S3 Pro.
See the [Guition example](examples/configs/esp32-4848s040c_i/test_scroll_dma.py)
for a live graph drawn with zero-copy RGB.

### Sequential and combined updates

To measure the benefit of overlapping display updates and scrolling,
we compared `show()` followed by
`scroll_dma()` with the combined call on the same firmware. These results
average two runs of 72 frames per method, separate from the single runs
in the [main comparison](#performance-comparisons). Both timings exclude
the final `show()` after the loop.

| Board | Clock | Sequential FPS | `show_scroll_dma()` FPS | Gain |
| --- | ---: | ---: | ---: | ---: |
| [T-Display-S3 AMOLED](#lilygo-t-display-s3-amoled) · 536 × 240 | 40 MHz QSPI | 44.85 | 61.95 | 38.1% |
| T-Display-S3 AMOLED | 80 MHz QSPI | 63.06 | 82.00 | 30.0% |
| [T-Display-S3 Pro](#lilygo-t-display-s3-pro) · 480 × 222 | 40 MHz SPI | 19.70 | 21.91 | 11.2% |
| T-Display-S3 Pro | 80 MHz SPI | 33.99 | 41.13 | 21.0% |
| [T-HMI](#lilygo-t-hmi) · 320 × 240 | 10 MHz I80 | 44.14 | 50.85 | 15.2% |
| T-HMI | 20 MHz I80 | 66.80 | 80.40 | 20.3% |

On the [Guition](boards/ESP32_4848S040C_I/README.md#software-scrolling),
both call sequences reached about 28.6 FPS with default buffering and
37.7 FPS with zero-copy RGB. The RGB driver performs the two operations
sequentially.

### Shift time and full-frame updates

The [benchmark](examples/scroll_dma.py) shifted each image left by one pixel
with black fill for 72 frames. Shift times exclude `show()`. Frame rates
include it. The Guition uses the 10 MHz default with two 10-line bounce
buffers. The T-RGB H583 result predates the switch to bounce buffers.

| Board | `scroll()` shift | `scroll_dma()` shift | `scroll()` FPS | `scroll_dma()` FPS |
| --- | ---: | ---: | ---: | ---: |
| [T-Display-S3 Pro](#lilygo-t-display-s3-pro) · 222 × 480, 40 MHz SPI | 6.18 ms | 5.95 ms | 18.73 | 18.78 |
| [Guition](boards/ESP32_4848S040C_I/README.md#software-scrolling) · 480 × 480, 10 MHz RGB | 20.75 ms | 16.30 ms | 25.4 | 28.4 |
| [T-RGB H583](#lilygo-t-rgb-h583) · 480 × 480, 8 MHz RGB | 15.42 ms | 14.52 ms | 26.87 | 27.08 |

On the Pro, sending each frame took about 47 ms, so the faster shift barely
changed the frame rate. On the Guition, switching to zero-copy RGB with
`scroll_dma()` reached **38.0 FPS** in a separate 144-frame test per direction.

### Earlier landscape measurements

These results predate `show_scroll_dma()`. They show the effect of raising
the bus clock on each board. We timed 100 full-screen transfers on the Pro
and 64 on the T-HMI. Each scrolling test included 72 one-pixel left shifts
with black fill and a `show()` after each shift. The rates measure completed
transfers. The panel refreshes independently.

| Board | Clock | `show()` FPS | `scroll()` + `show()` FPS | `scroll_dma()` + `show()` FPS |
| --- | ---: | ---: | ---: | ---: |
| T-Display-S3 Pro · 480 × 222 | 40 MHz SPI | 22.17 | 19.50 | 19.61 |
| T-Display-S3 Pro · 480 × 222 | 80 MHz SPI | 42.06 | 33.38 | 33.72 |
| T-HMI · 320 × 240 | 10 MHz I80 | 54.22 | 43.05 | 44.10 |
| T-HMI · 320 × 240 | 20 MHz I80 | 92.96 | 64.34 | 66.72 |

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

The standard builds include `s3lcd` without `s3raycast`. For games that
import both modules, follow the [s3raycast build instructions](https://github.com/russhughes/s3raycast/blob/main/docs/boards.md#before-building-for-esp32-s3)
for Guition ESP32-4848S040C_I, LilyGO T-Embed or T-Display-S3 LCD.
Those builds omit optional s3lcd fonts and artwork.

For standard firmware, run `make list-boards` and choose a build command. The examples assume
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
Copy the matching `tft_config.py` to the board for display wiring.

The s3lcd Makefile sets the ESP-IDF maximum log level to WARN and keeps
the MicroPython performance profile (`-O2`). Startup logging remains at
ERROR. Use `esp.osdebug(0, esp.LOG_WARNING)` to include warnings and
`esp.osdebug(None)` to restore the startup level. Compiled-out INFO messages
cannot be enabled at runtime. Python exceptions and `print()` are unaffected.
The setting applies to builds through this Makefile. Projects that include
`src/micropython.cmake` directly control their own ESP-IDF logging.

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
These commands do not flash a device. To try your build, follow
[Installing firmware](#installing-firmware) with `IMAGE` set to the combined
image you just built.

### Maintaining the drawing code

Keep ESP32 panel transfers and MicroPython bindings in `src/s3lcd.c` and
display state in `src/s3lcd.h`. Four headers under `src/` are shared with
the desktop emulator.

| Header | Responsibility |
| --- | --- |
| `s3lcd_pixels.h` | RGB565 blending, clipping and buffer operations |
| `s3lcd_lines.h` | Line clipping, wrapping and shared endpoints |
| `s3lcd_fonts.h` | Glyph lookup, vector strokes and per-glyph coverage |
| `s3lcd_polygon.h` | Rotation, edge intersections, outlines and fills |

After editing a shared header, update both copies. With sibling checkouts,
run this comparison from the s3lcd root.

```sh
make -C ../s3lcd_sdl2 check-drawing S3LCD="$PWD"
```

This checks file contents only. Rebuild the affected board firmware and
desktop interpreters. Compare RGB565 pixels for clipped lines, wrapped
text, rotated polygons and translucent drawing on the board and desktop.
Headless SDL runs can check pixels. Verify panel transfers and timing on
the physical display.

## Acknowledgments

- https://github.com/devbis for the original driver this is based on.
- https://github.com/hklang10 for letting me know of the new mp_raise_ValueError().
- https://github.com/aleggon for finding the correct offsets for 240x240 displays and for discovering issues compiling STM32 ports.

-- Russ
