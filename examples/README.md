# Example Programs

## Example installer

[utils/examples.py](../utils/examples.py) replaces `upload-examples.sh` and
`test_examples`. Run the commands below from the repository root with
Python 3.9 or later. You can also use the script's full path from another
directory. Running it without arguments opens the interactive board and
example prompts.

### Choose a board and preview an upload

```sh
python3 utils/examples.py --list
python3 utils/examples.py --board t-display-s3-amoled --list
python3 utils/examples.py --board t-display-s3-amoled --run mahjong --dry-run
```

These commands work offline. The [board table](../README.md#supported-devices)
links to the matching firmware and configuration files. Use `t-qt-pro`
for the 4 MiB FN4R2 and `t-qt-pro-n8` for the 8 MiB N8. The LCD and
AMOLED T-Display-S3 models have separate entries.

Use `t-track` for the [LilyGO T-Track display and trackball test](../README.md#lilygo-t-track).

### Upload and run

Install [mpremote](https://docs.micropython.org/en/latest/reference/mpremote.html)
and use `mpremote connect list` to find your port. Replace the example
port with your own, such as `COM7` on Windows. Without `--port` the utility
requires exactly one detected USB serial port. It uses the same port for
every step. Selecting a port does not identify the display model.

```sh
python3 utils/examples.py --board t-dongle-s3 --port /dev/ttyACM0 --run tinylander
python3 utils/examples.py --board esp32-4848s040c_i --port /dev/ttyUSB0 --run mahjong
python3 utils/examples.py --board t-display-s3 --port /dev/ttyACM0 --upload
python3 utils/examples.py --board t-display-s3 --port /dev/ttyACM0 --test
```

| Action | What happens |
| --- | --- |
| `--run NAME` | Install one example and its dependencies, then run it in the foreground. |
| `--upload` | Install all compatible examples and assets. |
| `--test` | Upload once and step through the examples. Press Enter to run, `s` to skip or `q` to quit. |
| `--dry-run` | Print the planned files and actions without invoking tools or accessing the device. |

Press Ctrl-C to stop an active example. Uploads interrupt any program on
the board and replace files with matching names. Back up local
customizations first. Mahjong installs under `/mahjong` and leaves saved
deals alone. Guition uses its frozen display and touch modules. CoreS3
gets its power management helper automatically.

The board list reports skipped demos. For example, the bundled NASA
backgrounds, watch faces and full-screen logos do not include 536 × 240
or 480 × 480 versions. Check the [button mappings](../README.md#memory-variants-and-buttons)
for demos that require external controls.

### Optional firmware flashing

Install [esptool](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/esptool/basic-commands.html)
4 or later. Check your model, flash capacity and PSRAM against the board
table. Back up device files before flashing. Only `--flash` writes firmware.

```sh
python3 utils/examples.py --board t-display-s3-amoled --port /dev/ttyACM0 --flash --dry-run
python3 utils/examples.py --board t-display-s3-amoled --port /dev/ttyACM0 --flash --run mahjong
```

The utility checks the local image and requested files before asking you
to type `FLASH`. It writes the combined image at offset 0. Add
`--erase-all` only when you want to erase **all device data**. With no
other action, `--flash` stops after flashing. For combined actions, wait
for MicroPython to restart before continuing. If the port changes, cancel
with Ctrl-C and repeat the upload or run command on the new port without
`--flash`.

### Optional asset compilation

The examples include compiled fonts and sprites. After editing their
Python sources, pass `--mpy-cross PATH` with a compiler matching your
MicroPython version. Temporary output goes under `NOTES/` and is removed
after the upload. The checked-in modules stay unchanged.

```sh
python3 utils/examples.py --board t-display-s3 --run chango --mpy-cross ../micropython/mpy-cross/build/mpy-cross
```

## bitarray.py

    An example using map_bitarray_to_rgb565 to draw sprites


## bitmap_fonts.py

    Cycles through all characters of four bitmap fonts on the display

## chango.py

    Proportional font test for font2bitmap converter.


## clock.py

    Displays a clock over a background image on the display.

    The buttons on the module can be used to set the time.

    Background images courtesy of the NASA image and video gallery available at
    https://images.nasa.gov/

    The Font is Copyright 2018 The Pacifico Project Authors (https://github.com/googlefonts/Pacifico)
    This Font Software is licensed under the SIL Open Font License, Version 1.1.
    This license is copied below, and is also available with a FAQ at:
    http://scripts.sil.org/OFL


## feathers.py

    Smoothly scroll rainbow-colored mirrored random curves across the display.


## hello.py

    Writes "Hello!" in random colors at random locations on the display.


## hershey.py

    Demo program that draws greetings on display cycling thru hershey fonts and colors.

## jpg.py

    Draw a full screen jpg using the slower but less memory intensive method of blitting
    each Minimum Coded Unit (MCU) block. Usually 8×8pixels but can be other multiples of 8.

    bigbuckbunny.jpg (c) copyright 2008, Blender Foundation / www.bigbuckbunny.org


## [Mini Mahjong](mahjong/)

Match 16 pairs across six layouts. Use the touchscreen on the Guition (480 × 480),
ESP32-S3-BOX (320 × 240), T-HMI (320 × 240), T-Display-S3 Pro (480 × 222)
or WT32-SC01 Plus (480 × 320). Two-button controls are available on the
LilyGO T-Display-S3 (320 × 170) or T-Display-S3 AMOLED (536 × 240).
Includes hints, undo, automatic saves and a scripted test of every layout.

### mono_fonts.py
    mono_fonts.py test for monofont2bitmap converter and bitmap method. This is the older method of
    converting monofonts to bitmaps.  See the newer method in prop_fonts/chango.py that works with
    mono and proportional fonts using the write method.


## noto_fonts.py

    Writes the names of three Noto fonts centered on the display
    using the font. The fonts were converted from True Type fonts using
    the font2bitmap utility.


## proverbs.py

    Displays what I hope are chinese proverbs in simplified chinese to test UTF-8 font support.


## roids.py

    Asteroids style game demo using polygons.


## [scroll_dma.py](scroll_dma.py)

Compare in-place and DMA scrolling on a buffered display. The example reports
shift time, frame rate including `show()`, and extra MicroPython heap use.
Use the default buffered configuration for your board.

## scroll.py

    Smoothly scroll all characters of a font up the display.
    Fonts heights must be even multiples of the screen height (i.e. 8 or 16 pixels high).


## [TinyLander](tiny_lander/)

Land a vector spacecraft on the green pad. Watch the demo, control descent
with one button, or steer and fire the engine with two or three buttons.
Requires at least 128 × 80 pixels.

## tiny_toasters.py

    Flying Tiny Toasters for smaller displays (like the ST7735)

    Uses spritesheet from CircuitPython_Flying_Toasters pendant project
    https://learn.adafruit.com/circuitpython-sprite-animation-pendant-mario-clouds-flying-toasters

    Convert spritesheet bmp to tft.bitmap() method compatible python module using:
        python3 ./sprites2bitmap.py ttoasters.bmp 32 32 4 > ttoast_bitmaps.py


## toasters.py

    Flying Toasters

    Uses spritesheet from CircuitPython_Flying_Toasters pendant project
    https://learn.adafruit.com/circuitpython-sprite-animation-pendant-mario-clouds-flying-toasters

    Convert spritesheet bmp to tft.bitmap() method compatible python module using:
        python3 ./sprites2bitmap.py toasters.bmp 64 64 4 > toast_bitmaps.py


## toasters_jpg.py

    An example using a jpg sprite map to draw sprites on T-Display.  This is an older version of the
    toasters.py and tiny_toasters example.  It uses the jpg_decode() method to grab a bitmap of each
    sprite from the toaster.jpg sprite sheet.

    Youtube video: https://youtu.be/0uWsjKQmCpU

    spritesheet from CircuitPython_Flying_Toasters
    https://learn.adafruit.com/circuitpython-sprite-animation-pendant-mario-clouds-flying-toasters


## watch.py

    Analog Watch Display using jpg for the face and filled polygons for the hands
    Requires face_{width}x{height}.jpg in the same directory as this script. See the create_face.py
    script for creating a face image for a given sized display.

    Previous version video: https://youtu.be/NItKb6umMc4
