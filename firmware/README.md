# ESP32-S3 Firmware

**v0.12.1 reuses all 14 v0.12.0 firmware images byte for byte.**
Both new Waveshare profiles use the generic 16 MiB flash image for octal
PSRAM. If you already run that image, install the board’s Python files
from the [supported devices table](../README.md#supported-devices) without
erasing or reflashing your board.

The v0.12.0 builds include the drawing and image fixes in the
[changelog](../CHANGELOG.md). They use `-O2` and retain ESP-IDF errors
and warnings. The default is ERROR. See the [build settings](../README.md#building-the-firmware)
for details about `esp.osdebug()`.

These 14 combined MicroPython v1.29.0 images include all 40 Python modules in [`modules/`](../modules/).
Fonts and helpers such as `vga1_8x8`, `NotoSans_32`, and `sdcard` can be
imported directly without copying files to the device.

These images include `s3lcd` but omit `s3raycast`. To run games that
import [s3raycast](https://github.com/russhughes/s3raycast), follow the
[combined ESP32-S3 build instructions](https://github.com/russhughes/s3raycast/blob/main/docs/boards.md#before-building-for-esp32-s3).
To play without flashing a board, the
[Linux and Windows packages](https://github.com/russhughes/s3lcd_sdl2/releases/latest)
include both native modules and [both games](https://github.com/russhughes/s3raycast/blob/main/docs/inside-the-vault.md#desktop-play).

Before flashing, run the following from the repository root to verify
all 14 images against the [bundled checksums](SHA256SUMS).

```sh
sha256sum -c firmware/SHA256SUMS
```

For a single download, run `sha256sum` on the file and compare its hash
with the entry for your board and variant in `firmware/SHA256SUMS`.
Several boards use the same filename.

**Upgrading an existing program?** Read the [API compatibility notes](../README.md#api-compatibility-notes)
before flashing. These builds change alpha blending, explicit scroll fills,
negative outline rotations and buffer validation. They also support omitted
colors on `clear()`, `fill()`, `pixel()`, `line()` and `fill_rect()`.

[DMA scrolling](../README.md#dma-scrolling) is available on SPI, QSPI,
I80 and RGB displays. Large opaque full-width RGB565 copies use DMA
automatically when resources are available.

## SPI and I80 transfers

For the [Waveshare ESP32-S3-Touch-LCD-1.54](../README.md#waveshare-esp32-s3-touch-lcd-154),
use the [16 MiB image for octal PSRAM](ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin).
The board configuration sets the SPI clock to 80 MHz.
The [Waveshare ESP32-S3-Touch-LCD-1.69](../README.md#waveshare-esp32-s3-touch-lcd-169)
uses the same firmware with its own 40 MHz SPI profile.

All images include [`pipeline(draw, count)`](../README.md#asynchronous-spi-and-i80)
for full-frame animations and [`dma_buffers()`](../README.md#dma-staging-buffers)
for choosing one or two staging buffers. Existing `show()` calls remain
synchronous. I80 now requests a second DMA buffer for multi-block transfers
and falls back to one if memory is tight.

For the T-Embed, copy the [40 MHz profile](../examples/configs/t-embed/tft_config.py)
to the device root. For the T-Display-S3 LCD, use its
[20 MHz I80 profile](../examples/configs/t-display-s3/tft_config.py).
Both use the [16 MiB octal image](ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin).
The Python profiles are separate from the images. Updating a profile alone
cannot add native methods to older firmware.

## RGB displays and the T-RGB H583

All 14 images include the [RGB_BUS](../README.md#rgb_bus)
`bounce_buffer_lines` option. It stages rows in internal RAM to reduce
image drift when other tasks use PSRAM. The default is zero, so existing
RGB configurations keep their current behavior unless they enable it.
SPI and I80 displays need no configuration changes.

For the **LilyGO T-RGB H583**, install the
[16 MiB octal image](ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin)
and update [tft_config.py](../examples/configs/t-rgb/tft_config.py).
From the s3lcd repository root, run

```sh
mpremote fs cp examples/configs/t-rgb/tft_config.py :
mpremote reset
```

The new profile uses two 10-line buffers at 8 MHz, consuming 19,200 bytes
of internal RAM. If you keep v0.10.0 firmware, the same profile falls back
to 6 MHz without bounce buffers. Use the
[display and touch test](../README.md#lilygo-t-rgb-h583) to check alignment.
See [RGB troubleshooting](../README.md#rgb-display-troubleshooting) if the
image still shifts.

## Guition ESP32-4848S040C_I

The latest [Guition profile](../examples/configs/esp32-4848s040c_i/tft_config.py)
corrects the panel color mapping and enables two 10-line bounce buffers
at 10 MHz. If you already use v0.10.1 or later firmware, copy the new profile to
the device root and reset to apply the RGB timing change. The SPI and I80
pipeline does not apply to the Guition RGB panel.

[firmware.bin](ESP32_4848S040C_I/firmware.bin) includes MicroPython v1.29.0,
the RGB display driver and common modules for the 16 MB flash and
8 MB octal PSRAM board. Starting with s3lcd v0.10.0, install
`tft_config.py` and `tft_touch.py` separately. Read the
[upgrade instructions](../boards/ESP32_4848S040C_I/README.md#upgrade-from-v090)
before flashing the combined image at offset 0.
[Build instructions and display test](../boards/ESP32_4848S040C_I/)

## Unexpected Maker

The [FeatherS3](UM_FEATHERS3/firmware.bin), [NanoS3](UM_NANOS3/firmware.bin),
[ProS3](UM_PROS3/firmware.bin), and [TinyS3](UM_TINYS3/firmware.bin) images
also include their respective `feathers3`, `nanos3`, `pros3`, and `tinys3`
modules. [TinyWATCH S3](UM_TINYWATCHS3/firmware.bin) uses the standard
ESP32 manifest plus the project modules.

These MicroPython v1.29.0 builds use the upstream board settings. MicroPython
detects the physical flash capacity at startup and uses the space after the
first 2 MiB for the filesystem.

## Generic ESP32-S3

These MicroPython v1.29.0 images include s3lcd. Match the flash capacity
and PSRAM interface to your board. The capacity in the filename refers to
flash, independent of how much PSRAM is installed. Flash the combined image
at offset 0. Supply a `tft_config.py` for the display wiring.

| Flash | Quad PSRAM or no PSRAM | Octal PSRAM |
| --- | --- | --- |
| 4 MiB | [firmware_4MiB.bin](ESP32_GENERIC_S3/firmware_4MiB.bin) | [firmware_SPIRAM_OCT_4MiB.bin](ESP32_GENERIC_S3/firmware_SPIRAM_OCT_4MiB.bin) |
| 8 MiB | [firmware_8MiB.bin](ESP32_GENERIC_S3/firmware_8MiB.bin) | [firmware_SPIRAM_OCT_8MiB.bin](ESP32_GENERIC_S3/firmware_SPIRAM_OCT_8MiB.bin) |
| 16 MiB | [firmware_16MiB.bin](ESP32_GENERIC_S3/firmware_16MiB.bin) | [firmware_SPIRAM_OCT_16MiB.bin](ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin) |
| 32 MiB | [firmware_32MiB.bin](ESP32_GENERIC_S3/firmware_32MiB.bin) | [firmware_SPIRAM_OCT_32MiB.bin](ESP32_GENERIC_S3/firmware_SPIRAM_OCT_32MiB.bin) |

### Choosing an image for a display board

Use the [board and configuration table](../README.md#supported-devices)
to match your model and memory variant to a firmware image, `tft_config.py`
and any additional files. Check the PSRAM interface independently of the
display bus. For example, the T-Display-S3 LCD and AMOLED use the same
16 MiB octal image with different display configurations.

Run `make firmware-generic` from the repository root to rebuild all eight images.
See the [build instructions](../README.md#generic-esp32-s3-flash-sizes).
