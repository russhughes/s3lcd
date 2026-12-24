Run these commands from the repository root. Replace `t-display-s3` with
your board profile and set `PORT` to its serial port. The installer copies
the configuration and assets along with the program. The source links
download individual scripts only. For games with two commands, choose
the first for board controls or the second for an Xbox controller with
[s3pad v0.2](examples/gamepad/README.md#install-s3pad).
For Xbox games and the monitor, place the single driver file at
`../s3pad/s3pad.py` before running the installer. It includes the decoder.

## Display tests

### color_test

Cycle through labeled colors to check panel orientation and color order.
If red and blue are reversed, check the panel's color space setting.

### hello

Draw “Hello!” at random positions in changing colors. This is a quick check
that the display and bitmap font are working together.

### tiny_hello

Fit the same greeting on a smaller screen using an 8 × 8 pixel font.

## Fonts and text

### bitmap_fonts

Compare the character sets of four fixed-width bitmap fonts, from 8 × 8
through 16 × 32 pixels.

### chango

See how the proportional Chango font renders after conversion with
`font2bitmap.py`. Compare the spacing of narrow and wide letters.

### mono_fonts

Compare the bundled Inconsolata fonts at three sizes. Monospaced letters
keep columns aligned even when the glyph widths differ.

### noto_fonts

Center the names of three converted Noto fonts using each font's own
text measurements.

### hershey

Draw greetings as a series of line segments. The example cycles through
Hershey vector fonts and colors.

### proverbs

Display Chinese proverbs to check UTF-8 text and glyph coverage in
a converted font.

## Images and bitmaps

### bitarray

Expand packed one-bit sprites into RGB565 pixels with
`map_bitarray_to_rgb565()` and draw the resulting buffers.

### blit_bounce

Decode a JPEG once and reuse its RGB565 buffer as it moves across the
display edges. Compare it with `jpg_bounce`, which draws the JPEG directly.

### jpg_bounce

Move a JPEG across the display boundaries to check clipping when only
part of the image is visible.

### jpg_logo

Fill the display with a logo sized for the panel. The installer skips
boards without matching artwork.

### jpg_tests

Compare three ways to draw a JPEG using a file, compressed bytes in memory
and a decoded bitmap.

### alien

Draw a PNG alien at random positions on the screen.

### png_bounce

Move a PNG across each screen edge to check clipping and transparency.

### png_write

Save the greeting area of the framebuffer as `hello.png` on the board.
**This replaces any existing file with that name.**

## Scrolling and animation

### scroll

Scroll rows of font characters upward. Watch the new row appear at the
bottom as the top row leaves the display.

### feathers

Scroll mirrored curves across the screen with a continuously changing
rainbow palette.

### tiny_toasters

Animate flying toasters using 32 × 32 sprites for small screens.

### toasters

Animate larger 64 × 64 sprites from a converted bitmap sheet.

### toasters_jpg

Extract individual sprites from a JPEG sheet with `jpg_decode()`.
Compare the result with the converted bitmap version in `toasters`.

## Clocks and slideshows

These examples require artwork that matches the display resolution.
Use `--list` to check availability for your board.

### nasa_images

Cycle through photographs from the [NASA Image and Video Library](https://images.nasa.gov/).
The installer selects the image set for your screen.

### nasa_clock

Overlay the time on NASA photographs. The optional hour and minute
button callbacks are disabled by default.

### watch

Draw an analog watch with a JPEG face and filled polygon hands.
Use [create_face.py](examples/watch/create_face.py) to prepare a custom face.

## Input and games

### rotary

Turn and press the original T-Embed's rotary encoder. Check the signed
position, last direction, switch state and press count.

### gamepad_monitor

Pair an Xbox controller and inspect button presses, stick positions and
trigger values. Press View to switch to diagnostics. Follow the
[s3pad setup guide](examples/gamepad/README.md#install-s3pad) first.
The monitor calls `pad.poll()` each frame to pair or reconnect. All
three Xbox games reuse the same saved controller.

### mahjong

Match 16 pairs in Mini Mahjong. The installer selects the layout and
controls for the board. See the [game guide](examples/mahjong/README.md)
for touch, button, wheel and tilt controls.

### pinball

Play in portrait orientation. Press the left and right buttons to move
the flippers. On the T-Dongle-S3, BOOT moves both together.

### roids

Rotate the ship, fire at asteroids and use thrust to dodge the fragments.
Both launchers use `roids_core.py` for drawing, movement and collisions.

- **T-Display-S3 LCD** — press either button to turn or both to thrust. Firing is automatic.
- **T-Embed** — turn the wheel to steer and hold the switch to thrust.
- **Waveshare tilt** — `roids_tilt.py` handles steering and thrust. Lift the near edge to thrust and press BOOT for hyperspace.
- **Xbox** — steer with the D-pad or left stick, hold A to fire or B to thrust, and press X for hyperspace.

See the [Roids controls guide](examples/roids/README.md#controls) for other mappings.

<!-- roids-files -->

**Automatic installation.** Instead of copying files yourself, run one
command from the repository root. The first uses board controls and the
second uses Xbox. Replace `t-display-s3` with your board profile.

### tinylander

Land the spacecraft on the green pad. Try the automatic demo or control
the engine and steering with the available buttons, wheel, tilt sensor
or gamepad. See the [flight controls](examples/tiny_lander/README.md).

## Standalone examples

These programs are outside the installer's `--run` list.

### scroll_dma

Compare full-screen updates, CPU scrolling, DMA scrolling and combined
`show_scroll_dma()` calls. Install a buffered display configuration first.
The [benchmark](examples/scroll_dma.py) prints timings and frame rates
to the serial console.

```sh
mpremote connect "$PORT" run examples/scroll_dma.py
```

### font_decode

Run [font_decode.py](examples/font_decode.py) to print the letters and digit
in `s3lcd` as rows of `#` characters. It reads glyph offsets and pixel data
from [NotoSans_32.py](modules/NotoSans_32.py), frozen into the s3lcd firmware.
No display configuration is needed.

```sh
mpremote connect "$PORT" run examples/font_decode.py
```

To run the same example on your computer from the repository root, use
`PYTHONPATH=modules python3 examples/font_decode.py`.
