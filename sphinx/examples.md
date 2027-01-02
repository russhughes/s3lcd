## Screenshot guide

These PNGs come from the framebuffer of a LilyGO T-Display-S3 LCD running
s3lcd on MicroPython 1.29.0. Each frame shows the native 320 × 170 pixels
or 170 × 320 pixels in portrait orientation.

Run these commands from the repository root. Replace `t-display-s3` with
your board profile and set `PORT` to its serial port. The installer copies
the configuration and assets along with the program. The source links
download individual scripts only. For games with two commands, choose
the first for board controls or the second for an Xbox controller with
[s3pad v0.2](examples/gamepad/README.md#install-s3pad).
For Xbox games and the monitor, place the single driver file at
`../s3pad/s3pad.py` before running the installer. It includes the decoder.

## Display tests

### calibrate_touch

On the Waveshare ESP32-S3-Touch-LCD-1.54 or 1.69, tap nine dots and four check
points. Hold anywhere for one second until the bottom bar turns green,
then lift to redo the previous tap, even on the results screen.
Compare the mean errors in pixels. Lower is better. Tap Save to
replace the board calibration, Retry to start over or Cancel to keep it.

### color_test

![White border and Red label on a red background](../docs/examples/color_test.png)

Cycle through labeled colors to check panel orientation and color order.
If red and blue are reversed, check the panel's color space setting.

### hello

![Overlapping Hello greetings in different colors and opacities](../docs/examples/hello.png)

Draw “Hello!” at random positions in changing colors. This is a quick check
that the display and bitmap font are working together.

### tiny_hello

![Small colored greetings scattered across the screen](../docs/examples/tiny_hello.png)

Fit the same greeting on a smaller screen using an 8 × 8 pixel font.

## Fonts and text

### bitmap_fonts

![Fixed-width glyphs arranged in rows on blue](../docs/examples/bitmap_fonts.png)

Compare the character sets of four fixed-width bitmap fonts, from 8 × 8
through 16 × 32 pixels.

### chango

![Proportional Chango characters on a blue background](../docs/examples/chango.png)

See how the proportional Chango font renders after conversion with
`font2bitmap.py`. Compare the spacing of narrow and wide letters.

### mono_fonts

![White monospaced Inconsolata glyphs on blue](../docs/examples/mono_fonts.png)

Compare the bundled Inconsolata fonts at three sizes. Monospaced letters
keep columns aligned even when the glyph widths differ.

### noto_fonts

![NotoSans, NotoSerif and NotoSansMono centered in red, green and blue](../docs/examples/noto_fonts.png)

Center the names of three converted Noto fonts using each font's own
text measurements.

### hershey

![Multicolored vector lettering scrolling up the screen](../docs/examples/hershey.png)

Draw greetings as a series of line segments. The example cycles through
Hershey vector fonts and colors.

### proverbs

![A Chinese proverb in red on black](../docs/examples/proverbs.png)

Display Chinese proverbs to check UTF-8 text and glyph coverage in
a converted font.

## Images and bitmaps

### bitarray

![Yellow sprites facing different directions on black](../docs/examples/bitarray.png)

Expand packed one-bit sprites into RGB565 pixels with
`map_bitarray_to_rgb565()` and draw the resulting buffers.

### blit_bounce

![A decoded snake logo near the center of the screen](../docs/examples/blit_bounce.png)

Decode a JPEG once and reuse its RGB565 buffer as it moves across the
display edges. Compare it with `jpg_bounce`, which draws the JPEG directly.

### jpg_bounce

![A moving snake logo to the right of center](../docs/examples/jpg_bounce.png)

Move a JPEG across the display boundaries to check clipping when only
part of the image is visible.

### jpg_logo

![Cartoon snake perched on a microchip against a white background](../docs/examples/jpg_logo.png)

Fill the display with a logo sized for the panel. The installer skips
boards without matching artwork.

### jpg_tests

![Overlapping copies of the JPEG logo](../docs/examples/jpg_tests.png)

Compare three ways to draw a JPEG using a file, compressed bytes in memory
and a decoded bitmap.

### alien

![White alien sprites scattered across a black background](../docs/examples/alien.png)

Draw a PNG alien at random positions on the screen.

### png_bounce

![A small alien moving toward the lower right](../docs/examples/png_bounce.png)

Move a PNG across each screen edge to check clipping and transparency.

### png_write

![White greeting on red before saving the cropped PNG](../docs/examples/png_write.png)

Save the greeting area of the framebuffer as `hello.png` on the board.
**This replaces any existing file with that name.**

## Scrolling and animation

### scroll

![Colored character codes on the left and their glyphs on the right](../docs/examples/scroll.png)

Scroll rows of font characters upward. Watch the new row appear at the
bottom as the top row leaves the display.

### feathers

![Rainbow curves mirrored across the middle of the screen](../docs/examples/feathers.png)

Scroll mirrored curves across the screen with a continuously changing
rainbow palette.

### tiny_toasters

![Small winged toasters and toast on black](../docs/examples/tiny_toasters.png)

Animate flying toasters using 32 × 32 sprites for small screens.

### toasters

![Two large flying toasters and a slice of toast](../docs/examples/toasters.png)

Animate larger 64 × 64 sprites from a converted bitmap sheet.

### toasters_jpg

![Flying toaster sprites clipped at the top and bottom edges](../docs/examples/toasters_jpg.png)

Extract individual sprites from a JPEG sheet with `jpg_decode()`.
Compare the result with the converted bitmap version in `toasters`.

## Clocks and slideshows

These examples require artwork that matches the display resolution.
Use `--list` to check availability for your board.

### nasa_images

![Blue and gold clouds of gas and dust in a NASA photograph](../docs/examples/nasa_images.png)

Cycle through photographs from the [NASA Image and Video Library](https://images.nasa.gov/).
The installer selects the image set for your screen.

### nasa_clock

![White clock digits over a NASA photograph of Earth](../docs/examples/nasa_clock.png)

Overlay the time on NASA photographs. The optional hour and minute
button callbacks are disabled by default.

### watch

![White analog clock face with black hands and a red second hand](../docs/examples/watch.png)

Draw an analog watch with a JPEG face and filled polygon hands.
Use [create_face.py](examples/watch/create_face.py) to prepare a custom face.

## Input and games

### rotary

![Rotary encoder display showing seven clockwise steps and one press](../docs/examples/rotary.png)

*The T-Display-S3 preview uses simulated wheel input. Running the interactive
example requires the T-Embed encoder.*

Turn and press the original T-Embed's rotary encoder. Check the signed
position, last direction, switch state and press count.

### gamepad_monitor

![GamePad monitor with left stick pushed left and A and B held](../docs/examples/gamepad_monitor.png)

*This frame replays a recorded controller report with the left stick pushed
left and A and B held. The report rate is zero during replay.*

Pair an Xbox controller and inspect button presses, stick positions and
trigger values. Press View to switch to diagnostics. Follow the
[s3pad setup guide](examples/gamepad/README.md#install-s3pad) first.
The monitor calls `pad.poll()` each frame to pair or reconnect. All
three Xbox games reuse the same saved controller.

### mahjong

![Mini Mahjong Diamond layout with 16 pairs remaining](../docs/examples/mahjong.png)

Match 16 pairs in Mini Mahjong. The installer selects the layout and
controls for the board. See the [game guide](examples/mahjong/README.md)
for touch, button, wheel and tilt controls.

### pinball

![Portrait pinball table with bumpers and two flippers](../docs/examples/pinball.png)

Play in portrait orientation. Press the left and right buttons to move
the flippers. On the T-Dongle-S3, BOOT moves both together.

### roids

![The ship firing with two asteroids to its left](../docs/examples/roids.png)

Rotate the ship, fire at asteroids and use thrust to dodge the fragments.
Both launchers use `roids_core.py` for drawing, movement and collisions.

- **T-Display-S3 LCD and both T-QT Pro variants** — press either button to turn or both to thrust. Firing is automatic.
- **T-Dongle-S3** — release BOOT to rotate and hold it to thrust straight ahead. Firing is automatic.
- **T-Embed** — turn the wheel to steer and hold the switch to thrust.
- **Touch** — the ESP32-S3-BOX, Guition ESP32-4848S040C_I, T-HMI, T-Display-S3 Pro, T-RGB H583 and WT32-SC01 Plus use LEFT, RIGHT, THRUST and FIRE. Hold FIRE to shoot repeatedly. Touch is now the T-HMI default. See [external switch instructions](examples/roids/README.md#touch-controls).
- **Waveshare tilt** — `roids_tilt.py` handles steering and thrust. Lift the near edge to thrust and press BOOT for hyperspace.
- **Xbox** — steer with the D-pad or left stick, hold A to fire or B to thrust, and press X for hyperspace.

Displays with a short side of 128 pixels or less default to half speed.
After Ctrl-C, try `roids.main(speed=0.75)` or `roids_xbox.main(speed=0.75)`.
The [speed setting](examples/roids/README.md#adjust-game-speed) accepts 0.25 to 1.0.

See the [Roids controls guide](examples/roids/README.md#controls) for other mappings.

<!-- roids-files -->

**Automatic installation.** Instead of copying files yourself, run one
command from the repository root. The first uses board controls and the
second uses Xbox. Replace `t-display-s3` with your board profile.

### tinylander

![Lander above the green landing pad in demo mode](../docs/examples/tinylander.png)

Land the spacecraft on the green pad. Try the automatic demo or control
the engine and steering with the available buttons, wheel, tilt sensor
or gamepad. See the [flight controls](examples/tiny_lander/README.md).

## Standalone examples

These programs are outside the installer's `--run` list.

### scroll_dma

![Vertical cyan bars moving across a black background](../docs/examples/scroll_dma.png)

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

The example writes to the serial console. Here is the first glyph,
`s`, captured on the T-Display-S3 with blank rows omitted.

```text
     #######
   ###########
  #####  ####
  ###       #
  ##
  ###
  ####
   #####
    ######
      ######
         ####
          ####
           ###
           ###
  #        ###
  ####  #####
  ##########
   #######
```
