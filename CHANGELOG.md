# Changelog

This file records user-facing changes to s3lcd. Release numbers refer to
the driver and its bundled firmware, independently of the MicroPython version.

## v0.11.0 — 2026-12-26

### SPI and I80 transfers

- Set the Waveshare GC9A01, T-Display-S3 Pro and T-QT Pro FN4R2 SPI
  profiles to 40 MHz. Both T-QT Pro variants now use the same clock.
  Copy the updated `tft_config.py` to the board and reset it.
- Rebuild all 14 MicroPython v1.29.0 firmware images with the SPI and
  I80 transfer updates. The HTML firmware guide includes all 14 downloads.
- Add `display.dma_buffers()` to query or select one or two staging buffers
  on I80 and SPI. I80 now defaults to two when memory permits and falls back to one.
- Add `ESPLCD.pipeline(draw, count)` to overlap full-frame rendering with SPI
  or I80 DMA on a single panel. Existing `show()` calls remain synchronous.
- Default the T-Embed profile to 40 MHz and enable `ASYNC_SPI` for games
  that support it. Use `config(pclk=...)` to override the clock.

## v0.10.3 — 2026-12-25

### Guition display timing

- Refresh the Guition benchmarks at 10 MHz. All 14 firmware images are unchanged.

- The Guition ESP32-4848S040C_I profile now defaults to 10 MHz with two
  10-line bounce buffers. Copy the [board profile](examples/configs/esp32-4848s040c_i/tft_config.py)
  to the device and reset. Use `tft_config.config(freq=12_000_000)` for the
  v0.10.2 timing. Direct scanout still defaults to 8 MHz.

## v0.10.2 — 2026-12-25

### Guition ESP32-4848S040C_I display fixes

**Already on v0.10.1?** Copy the [updated Guition profile](examples/configs/esp32-4848s040c_i/tft_config.py)
to the board root and reset. All firmware images are unchanged.

- Restore Guition’s ST7701S pixel format setting (`0x3A, 0x60`) to correct
  color shifts in gradients. Update the board’s `tft_config.py` and restart.
  Existing RGB565 artwork and firmware need no changes for this correction.
- The Guition profile defaults to two 10-line RGB bounce buffers at 12 MHz
  to reduce sideways drift during redraws. Copy the updated
  [tft_config.py](examples/configs/esp32-4848s040c_i/tft_config.py) and use
  the dedicated v0.10.1 or later firmware. Older firmware falls back to
  direct scanout at 8 MHz.

## v0.10.1 — 2026-12-25

### RGB display stability

**T-RGB H583 owners** — Install the [16 MiB octal firmware](firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin)
and copy the updated [tft_config.py](examples/configs/t-rgb/tft_config.py)
to the board. The previous configuration leaves bounce buffers disabled.
See the [display test](README.md#lilygo-t-rgb-h583) to check alignment.

- Add optional `RGB_BUS(bounce_buffer_lines=...)` staging in internal RAM
  to reduce image drift under PSRAM load. Keep the two panel framebuffers
  and account for prefetched rows before reusing a drawing buffer.
- Update the T-RGB H583 profile to use 10-line bounce buffers at 8 MHz.
  The updated profile uses 6 MHz on older firmware without this option.
- Rebuild all 14 MicroPython v1.29.0 images with the same RGB API.
  SPI and I80 applications require no changes.

## v0.10.0 — 2026-12-24

### Guition configuration migration

**Guition ESP32-4848S040C_I owners** — The dedicated firmware remains,
but it no longer includes frozen copies of `tft_config` and `gt911`.
The example installer uploads `tft_config.py` and, for local touch
input, `tft_touch.py`, just as it does for other touchscreen boards.

Before upgrading, update any startup scripts that import `gt911`. To keep
existing calls to `GT911(rotation=0)`, change the import to
`from tft_touch import Touch as GT911`. New applications can use
`from tft_touch import Touch` directly.

Use the [Guition upgrade guide](boards/ESP32_4848S040C_I/README.md#upgrade-from-v090)
and the matching installer. The v0.9.0 installer skips both files.

## [v0.9.0] — 2026-12-24

### Added

- RGB and quad SPI display support alongside SPI and 8080 parallel (I80),
  including RGB double buffering and optional zero-copy drawing.
- `scroll_dma()` for hardware-assisted framebuffer scrolling and
  `show_scroll_dma()` to overlap display transfers with scrolling on
  supported configurations.
- [14 firmware images](firmware/README.md) built with MicroPython 1.29.0
  and [19 board profiles](README.md#supported-devices) in the example installer.
- Mini Mahjong, TinyLander, additional Roids controls and an interactive
  GamePad monitor. Compatible examples support optional Bluetooth controllers
  through [s3pad v0.2.0](https://github.com/russhughes/s3pad/tree/v0.2.0).
- [Searchable documentation](https://russhughes.github.io/s3lcd/) with an
  API reference, example screenshots and board-specific benchmarks.

### Changed

- Replaced the shell upload scripts with [`utils/examples.py`](utils/examples.py).
  It selects the firmware and example files for each board.
- The LilyGO T-Display-S3 Pro defaults to 80 MHz SPI. If you see display
  artifacts, set `pclk=40_000_000` in its `tft_config.py`.

### Fixes that may affect existing programs

- `fill()` now honors alpha. Text and indexed bitmaps use 0 for transparent
  and 255 for opaque. Check fades that relied on the previous behavior.
- `scroll(dx, dy, fill)` now fills exposed pixels with the supplied color,
  including black. Omit the third argument to leave those pixels unchanged.
- `polygon()` now applies negative rotation angles. Offscreen bitmap and
  text copies are clipped, and invalid buffers or dimensions can raise errors.
- `jpg()` and `jpg_decode()` now include decoder details in error messages.
  Pass `detailed_errors=False` if your program matches the old message text.

See the [API compatibility notes](README.md#api-compatibility-notes) for
migration examples and the complete list of affected calls.

[v0.9.0]: https://github.com/russhughes/s3lcd/tree/v0.9.0
