"""Waveshare ESP32-S3-Touch-LCD-1.69 240 x 280 ST7789V2 display."""

from machine import Pin
import s3lcd

BOARD = "esp32-s3-touch-lcd-1.69"
TFA = BFA = 0
TALL = 0
WIDE = 1

# The glass exposes the middle 280 rows of the 320-row controller RAM.
_ROTATIONS = (
    (240, 280, 0, 20, False, False, False),
    (280, 240, 20, 0, True, True, False),
    (240, 280, 0, 20, False, True, True),
    (280, 240, 20, 0, True, False, True),
)

BACKLIGHT = Pin(15, Pin.OUT)


def config(rotation=0, options=0):
    """Configure the panel with centered ST7789V2 offsets.

    Args:
        rotation: Clockwise quarter turns from native orientation.
        options: Drawing option flags passed to ESPLCD.

    Returns:
        An ESPLCD instance ready for init().
    """
    bus = s3lcd.SPI_BUS(
        1, mosi=7, sck=6, dc=4, cs=5, pclk=40_000_000, swap_color_bytes=True
    )
    display = s3lcd.ESPLCD(
        bus, 240, 280, rotations=_ROTATIONS, reset=8, inversion_mode=True, color_space=s3lcd.RGB,
        rotation=rotation, options=options,
    )
    BACKLIGHT.value(1)
    return display


def deinit(tft, display_off=False):
    """Release the display bus.

    Args:
        tft: Display returned by config().
        display_off: Turn off the backlight when true.
    """
    tft.deinit()
    if display_off:
        BACKLIGHT.value(0)
