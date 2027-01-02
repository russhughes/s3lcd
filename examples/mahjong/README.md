# Mini Mahjong for s3lcd

![Diamond layout on the 480 × 480 Guition display](board.png)

Match 16 pairs to clear the board. This port of
[Mini Mahjong for the LilyGO T5 4.7](https://github.com/russhughes/lilygo_t547)
keeps the original game's six layouts, eight tile designs, solvable deals and save format.

## Supported boards

- [Guition ESP32-4848S040C_I](#guition-esp32-4848s040c_i)
- [Espressif ESP32-S3-BOX](#esp32-s3-box)
- [LilyGO T-Display-S3](#t-display-s3)
- [LilyGO T-Display-S3 AMOLED](#t-display-s3-amoled)
- [LilyGO T-Display-S3 Pro](#t-display-s3-pro)
- [LilyGO T-Embed](#lilygo-t-embed)
- [LilyGO T-RGB H583](#lilygo-t-rgb-h583)
- [LilyGO T-HMI](#lilygo-t-hmi)
- [WT32-SC01 Plus](#wt32-sc01-plus)
- [Waveshare ESP32-S3-LCD-1.28](#waveshare-esp32-s3-lcd-128)
- [Waveshare ESP32-S3-Touch-LCD-1.54](#waveshare-esp32-s3-touch-lcd-154)
- [Waveshare ESP32-S3-Touch-LCD-1.69](#waveshare-esp32-s3-touch-lcd-169)

## Play

Select two matching **free** tiles. Both must be uncovered and have an open
left or right side on their own layer. Select a tile again to deselect
it. On the touchscreen, gold marks your selection and aqua marks the hint pair.

On the button and wheel layouts, a thick black border blinks around the current
tile. The tile face stays visible. Gold with a checkmark marks your
selection and purple marks a hint. Blinking pauses in the menu.

| Control | Action |
| --- | --- |
| Undo | Restore the most recently removed pair, even after a win. |
| Hint | Highlight a playable pair. If the board says **No moves**, try Undo. |
| Restart | Restore the current deal with all tiles in place. |
| New Deal | Shuffle the tiles and advance to the next layout. |
| Shade base | Darken the bottom layer to distinguish raised tiles. |

On the touchscreen, confirm Restart or New Deal on the other button.
Tap anywhere else to cancel. The game automatically saves completed moves,
the deal and the shading preference in alternating `save0.json` and `save1.json` files in
`/mahjong`. The next launch resumes the latest valid save.

## Xbox controls

All eleven board profiles above support Xbox controls. Follow the
[s3pad v0.2 setup guide](../gamepad/README.md#install-s3pad) to put the
driver at `../s3pad/s3pad.py`. From the s3lcd root, run

```sh
python3 utils/examples.py --board esp32-s3-lcd-1.28 --run mahjong --gamepad xbox
```

Replace the board name for other displays. The installer copies
`mahjong_xbox.py` and `s3pad.py` to the board root and puts the game
and matching artwork in `/mahjong`. The decoder is part of `s3pad.py`.
The default installation uses the board controls.
Both modes share the same saves.

On the first connection, hold the controller's Pair button until the
logo flashes rapidly. Release the sticks, buttons and triggers when
prompted. On later runs, power on the controller normally.

| Xbox input | Action |
| --- | --- |
| D-pad or left stick | Move to a nearby free tile or navigate a menu. Hold to repeat. |
| A | Select a tile or activate the highlighted menu item. |
| B | Clear the selection or hint, cancel a confirmation or close the menu. |
| Menu | Open or close the menu. |
| X | Show a hint on the board. |
| Y | Undo the last match, including after a win. |

The cyan cursor moves between playable tiles. Gold marks the selection
and purple marks hints. Use Menu to toggle shading, restart or deal
again. Restart and New Deal both open with Cancel highlighted.

At the REPL, `import mahjong_xbox` starts the game. Press Ctrl-C to exit,
then call `mahjong_xbox.main()` to replay. If the controller disconnects,
the game waits for reconnection and neutral input, then redraws the
current deal and any open menu. If the controller was paired elsewhere,
exit with Ctrl-C and follow the [shared pairing recovery instructions](../gamepad/README.md#pair-and-reconnect).
The monitor and all Xbox games share the replacement bond.

## Waveshare ESP32-S3-Touch-LCD-1.54

The [square Waveshare](../../README.md#waveshare-esp32-s3-touch-lcd-154)
uses 40 × 42 pixel tiles. A touch selects the first tile under your finger.
Lift before selecting another tile. Blocked tiles ignore taps.
Tap two free matching tiles to remove them.
Tap **Shade** at the top to highlight the upper layers. The bottom row
contains Undo, Hint, Restart and New Deal.

```sh
python3 utils/examples.py --board esp32-s3-touch-lcd-1.54 --run mahjong
```

## Waveshare ESP32-S3-Touch-LCD-1.69

The landscape profile centers the 240-pixel tile set between the rounded
corners. Tap a tile to select it, then lift before choosing the next tile.

```sh
python3 utils/examples.py --board esp32-s3-touch-lcd-1.69 --run mahjong
```

## Waveshare ESP32-S3-LCD-1.28

From the s3lcd root, install the game on the round 240 × 240 display.

```sh
python3 utils/examples.py --board esp32-s3-lcd-1.28 --run mahjong
```

Hold the screen face up. Tap once or press and release the rear BOOT
button to start. Hold still for calibration.

A pulsing cyan frame marks the cursor. The other tiles dim slightly,
except for the gold selection and purple hints. Those colors stay visible
even under the cursor.

- On the board, tilt left to move right and right to move left.
  Tilt up to move down and down to move up. Hold a direction for 0.18 seconds to move.
  The cursor favors the nearest uncovered
  tile within 45° of the movement direction and stays
  put at the edge. Even partial coverage excludes a tile. If both sides
  are blocked, trying to select the tile flashes its border red and keeps
  your previous selection. On the board, movement repeats after a 0.7-second
  pause and then every 0.38 seconds. Return to neutral to stop.
- Tap the screen firmly or briefly press BOOT to select. The QMI8658
  hardware detector uses the FIRM preset and accepts only Z-axis taps.
  Tap location has no effect. A double tap counts as one selection.
  To deselect, wait at least 0.45 seconds and tap again.
- Hold rear BOOT (GPIO0) for 0.7 seconds and release at the menu prompt
  to open or close the menu. Menus and confirmations use only vertical
  tilt, with the same reversed direction as the board. A short tilt
  moves one item. Hold for one second to repeat every 0.65 seconds.
  The highlight stops at the first and last items. Tap to select.
  Restart and New Deal default to Cancel.
- To reset the level position, keep holding BOOT for two seconds until
  the level prompt appears. Release and hold still in your preferred
  position. The game keeps your selection and menu position.
- After a win, tap to open the menu with New Deal highlighted.

The installer adds `tft_buttons.py` and `tft_tilt.py` at the board root,
plus `compact.py`, `round_board.py` and `ui240.bin` alongside the shared
game files under `/mahjong`. The game reads hardware tap events over I²C and
leaves Timer 0 available. Press Ctrl-C to restore the sensor and exit.

## ESP32-S3-BOX

![Diamond layout with touch controls on the 320 × 240 BOX](board320x240.png)

Tap a tile to select it. The bottom row contains Undo, Hint, Restart and
New Deal. Tap **Shade base** or the red Home circle below the display to
toggle shading. The game uses the original BOX's TT21100 in rotation 0.
The BOX-Lite lacks the required touchscreen.

With s3lcd firmware installed, run this from the repository root.

```sh
python3 utils/examples.py --board esp32-s3-box --port /dev/ttyACM0 --run mahjong
```

The installer copies the [display and touch drivers](../configs/esp32_s3_box/),
game modules and `ui320x240.bin`. Press Ctrl-C to exit.

## T-Display-S3 Pro

![Diamond layout with touch controls on the 480 × 222 Pro](board480x222.png)

The 480 × 222 landscape layout places touch controls to the left of the
tiles. Tap a tile to select it. Use **Shade base** to distinguish layers.
The [Pro configuration](../configs/t-display-s3-pro/) uses the CST226SE
touchscreen in rotation 1.

With s3lcd firmware installed, run this from the repository root.

```sh
python3 utils/examples.py --board t-display-s3-pro --port /dev/ttyACM0 --run mahjong
```

The installer copies the display and touch drivers, game modules and
`ui480x222.bin`. Saved games stay in `/mahjong`.

## LilyGO T-RGB H583

The 2.1-inch half-circle display uses a centered grid and inset touch controls.
The installer selects `ui_h583.bin` using the board profile because the
square Guition has the same 480 × 480 resolution.

```sh
python3 utils/examples.py --board t-rgb --run mahjong
```

For [Xbox controls](#xbox-controls), use the same layout and saved deals.

```sh
python3 utils/examples.py --board t-rgb --run mahjong --gamepad xbox
```

## LilyGO T-Embed

Use the original 320 × 170 T-Embed with the wheel on the right. From the
s3lcd root, run the following command with your board's serial port.

```sh
python3 utils/examples.py --board t-embed --port /dev/ttyACM0 --run mahjong
```

| Wheel action | On the board | In the menu |
| --- | --- | --- |
| Turn clockwise | Next free tile | Next item |
| Turn counterclockwise | Previous free tile | Previous item |
| Press and release | Pick or deselect a tile | Choose the highlighted item |
| Hold for 0.7 seconds | Open the menu | Close the menu or cancel confirmation |

Release the button before turning. The cursor wraps at either end.
Restart and New Deal ask for confirmation. Turn one click to change the
choice and press to accept. After a win, press to open the menu at New Deal.

The installer includes [tft_rotary.py](../configs/t-embed/tft_rotary.py).
No external buttons are needed. Press Ctrl-C to exit. To restart the
installed game from the REPL, run

```python
import sys
sys.path.insert(0, "/mahjong")
import play
play.run()
```

## T-Display-S3

![320 × 170 layout with a blinking black border on a free tile](board320.png)

The game uses both front buttons and all 32 tiles. In landscape mode
the first button uses GPIO 0 and the second uses GPIO 14.

| Action | Result |
| --- | --- |
| First button | Move to the previous free tile. |
| Second button | Move to the next free tile. |
| Tap both together | Select or deselect a tile, or choose a menu item. |
| Hold both for 0.7 seconds | Open or close the menu. |

The cursor visits free tiles from left to right, top to bottom, and wraps
at either end of the list.

In the menu, the first button moves up and the second moves down.
Tap both to choose. **Shade**
toggles the bottom layer shading. Restart and New Deal start on Cancel.
Move to Confirm and tap both to proceed.

Use the [16 MiB octal PSRAM image](../../firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin).
From the repository root, install the configuration, game and compact
artwork. Skip the directory creation on updates.

```sh
mpremote connect /dev/ttyACM0 fs cp examples/configs/t-display-s3/tft_config.py examples/configs/t-display-s3/tft_buttons.py :
mpremote connect /dev/ttyACM0 fs mkdir :mahjong
mpremote connect /dev/ttyACM0 fs cp examples/mahjong/game.py examples/mahjong/layouts.py examples/mahjong/saves.py \
    examples/mahjong/screen.py examples/mahjong/play.py examples/mahjong/compact.py \
    examples/mahjong/ui320.bin :mahjong/
mpremote connect /dev/ttyACM0 run examples/mahjong/play.py
```

## T-Display-S3 AMOLED

![536 × 240 layout](board536.png)

The 1.91-inch RM67162 model uses quad SPI. Install the
[16 MiB octal PSRAM firmware](../../firmware/ESP32_GENERIC_S3/firmware_SPIRAM_OCT_16MiB.bin)
with `quad_pins` support. The two-button layout uses GPIO 0 and GPIO 21
with the same controls as the LCD version. On touch models GPIO 21 may
be the touch interrupt. Use a separate active-low button in that case.

Skip the directory creation on updates.

```sh
mpremote connect /dev/ttyACM0 fs cp examples/configs/t-display-s3-amoled/tft_config.py examples/configs/t-display-s3-amoled/tft_buttons.py :
mpremote connect /dev/ttyACM0 fs mkdir :mahjong
mpremote connect /dev/ttyACM0 fs cp examples/mahjong/game.py examples/mahjong/layouts.py examples/mahjong/saves.py \
    examples/mahjong/screen.py examples/mahjong/play.py examples/mahjong/compact.py \
    examples/mahjong/ui536.bin :mahjong/
mpremote connect /dev/ttyACM0 run examples/mahjong/play.py
```

## LilyGO T-HMI

The T-HMI uses the [same 320 × 240 layout as the BOX](#esp32-s3-box) in
landscape rotation 1. Press and release a tile to select it. Use **Shade base**
at the top right to distinguish the lower layer. A blunt plastic stylus
helps with small targets on the resistive screen.

From the repository root, install and run the game with

```sh
python3 utils/examples.py --board t-hmi --port /dev/ttyACM0 --run mahjong
```

The installer copies the [T-HMI drivers](../configs/t-hmi/), game modules
and `ui320x240.bin`. Existing saves stay in `/mahjong`.

## WT32-SC01 Plus

![Diamond layout on the 480 × 320 WT32-SC01 Plus](board480x320.png)

The 480 × 320 landscape layout places the controls in a column to the
left of the tiles. Use rotation 1 for both the ST7796 and FT6336.
With s3lcd firmware installed, run the following from the repository root.

```sh
python3 utils/examples.py --board wt32-sc01-plus --port /dev/ttyACM0 --run mahjong
```

The installer copies the
[display and touch drivers](../configs/wt32-sc01-plus/), game modules and
`ui480x320.bin`. Check the [memory variant](../../README.md#wt32-sc01-plus)
before flashing firmware.

## Guition ESP32-4848S040C_I

Use the [Guition firmware](../../firmware/ESP32_4848S040C_I/firmware.bin)
and install the display and touch files. See the [Guition board guide](../../boards/ESP32_4848S040C_I/)
for setup instructions. The game needs no separate fonts.
Run the following commands from the repository root, replacing
`/dev/ttyUSB0` if necessary. Skip the directory creation on updates.

```sh
CONFIG=examples/configs/esp32-4848s040c_i
mpremote connect /dev/ttyUSB0 fs cp "$CONFIG/tft_config.py" "$CONFIG/tft_touch.py" :
mpremote connect /dev/ttyUSB0 fs mkdir :mahjong
mpremote connect /dev/ttyUSB0 fs cp examples/mahjong/game.py examples/mahjong/layouts.py examples/mahjong/saves.py \
    examples/mahjong/screen.py examples/mahjong/play.py examples/mahjong/ui.bin :mahjong/
mpremote connect /dev/ttyUSB0 run examples/mahjong/play.py
```

Press Ctrl-C to stop. To start the installed copy after a reset, run

```sh
mpremote connect /dev/ttyUSB0 exec "import sys; sys.path.insert(0,'/mahjong'); import play; play.run()"
```

## Testing

Use `play.run(trace=True)` to log tilt, wheel, button or touchscreen actions.
Use `play.run(autoplay=True)` to solve all six layouts using the board's
normal game actions without loading or changing your saves. For example,
to run the T-Display-S3 test after installation, use

```sh
mpremote connect /dev/ttyACM0 exec "import sys; sys.path.insert(0,'/mahjong'); import play; play.run(autoplay=True)"
```

## Display and artwork

The Guition and T-RGB H583 use rotation 0 for both display and touch.
The game calls `show()` once per visible change and uses RGB dirty tracking to preserve unchanged
areas across buffer swaps. Tile selection redraws only the affected free
tiles. A match redraws the stack from the bottom up.

[layouts.py](layouts.py) defines the pixel geometry and artwork file for
each display. The installer, artwork generator and game use the same table.
The six tile arrangements and blocking rules live in [game.py](game.py).
Tile positions use half-grid units so raised tiles can overlap two rows.

| Screen | Tile spacing | Input | RGB565 archive |
| --- | --- | --- | --- |
| 480 × 480 H583 | 58 × 62 | Touch | `ui_h583.bin` |
| 480 × 480 Guition | 76 × 86 | Touch | `ui.bin` |
| 480 × 320 | 60 × 76 | Touch | `ui480x320.bin` |
| 480 × 222 | 56 × 55 | Touch | `ui480x222.bin` |
| 320 × 240 | 52 × 43 | Touch | `ui320x240.bin` |
| 240 × 240 square | 40 × 42 | Touch | `ui240_touch.bin` |
| 240 × 240 round | 30 × 36 | Tilt, tap and BOOT | `ui240.bin` |
| 320 × 170 | 40 × 42 | Buttons | `ui320.bin` |
| 536 × 240 | 60 × 60 | Buttons | `ui536.bin` |

To regenerate the compressed archives
after editing [the vector designs](tiles.py) or [the layout artwork](artwork.py),
install Pillow on the host and run `python3 examples/mahjong/artwork.py`.
The generator uses the repository's [Noto fonts](../../fonts/truetype/LICENSE_OFL.txt).
Each board only needs its own artwork file.

## License

Copyright © 2026 Russ Hughes. The game and original artwork are available
under the [MIT License](LICENSE).
