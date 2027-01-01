"""Waveshare ESP32-S3-Touch-LCD-1.54 square ST7789 display."""

from machine import Pin
import s3lcd

BOARD = "esp32-s3-touch-lcd-1.54"
TFA = BFA = 0
WIDE = TALL = 0
BACKLIGHT = Pin(46, Pin.OUT)


def config(rotation=0, options=0):
    """Configure the panel using s3lcd's built-in 240x240 ST7789 offsets.

    Args:
        rotation: Clockwise quarter turns from native orientation.
        options: Drawing option flags passed to ESPLCD.

    Returns:
        An ESPLCD instance ready for init().
    """
    bus = s3lcd.SPI_BUS(
        1, mosi=39, sck=38, dc=45, cs=21, pclk=80_000_000, swap_color_bytes=True
    )
    display = s3lcd.ESPLCD(
        bus, 240, 240, reset=40, inversion_mode=True, color_space=s3lcd.RGB,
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
