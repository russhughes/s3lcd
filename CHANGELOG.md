# Changelog

This file records user-facing changes to s3lcd. Release numbers refer to
the driver and its bundled firmware, independently of the MicroPython version.

## Unreleased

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
