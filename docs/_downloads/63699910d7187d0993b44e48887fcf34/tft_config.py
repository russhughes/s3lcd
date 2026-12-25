"""LilyGO T-Touch Bar with two 40 x 160 GC9D01N LCDs."""

from machine import Pin
from time import sleep_ms
import s3lcd

BOARD = "t-touch-bar"
TFA = BFA = 0
TALL = 0
WIDE = 1

# LilyGO's GC9D01N register sequence. Both panels use MADCTL 0 here.
# The driver rotates the first panel by 180 degrees while staging pixels.
# https://github.com/Xinyuan-LilyGO/T-Touch_Bar/blob/85c418abc47400be284a86de2a5c631a577dcd79/lib/T-0.99TFT/src/TFT_GC9D01N.cpp
_INIT = (
    (b"\xfe",),
    (b"\xef",),
    (b"\x80\xff",),
    (b"\x81\xff",),
    (b"\x82\xff",),
    (b"\x83\xff",),
    (b"\x84\xff",),
    (b"\x85\xff",),
    (b"\x86\xff",),
    (b"\x87\xff",),
    (b"\x88\xff",),
    (b"\x89\xff",),
    (b"\x8a\xff",),
    (b"\x8b\xff",),
    (b"\x8c\xff",),
    (b"\x8d\xff",),
    (b"\x8e\xff",),
    (b"\x8f\xff",),
    (b"\x3a\x05",),
    (b"\xec\x11",),
    (b"\x7e\x7a",),
    (b"\x74\x02\x0e\x00\x00\x28\x00\x00",),
    (b"\x98\x3e",),
    (b"\x99\x3e",),
    (b"\xb5\x0e\x0e",),
    (b"\x60\x38\x09\x6d\x67",),
    (b"\x63\x38\xad\x6d\x67\x05",),
    (b"\x64\x38\x0b\x70\xab\x6d\x67",),
    (b"\x66\x38\x0f\x70\xaf\x6d\x67",),
    (b"\x6a\x00\x00",),
    (b"\x68\x3b\x08\x04\x00\x04\x64\x67",),
    (b"\x6c\x22\x02\x22\x02\x22\x22\x50",),
    (b"\x6e\x00\x00\x00\x00\x07\x01\x13\x11\x0b\x09\x16\x15\x1d\x1e\x00\x00\x00\x00\x1e\x1d\x15\x16\x0a\x0c\x12\x14\x02\x08\x00\x00\x00\x00",),
    (b"\xa9\x1b",),
    (b"\xa8\x6b",),
    (b"\xa8\x6d",),
    (b"\xa7\x40",),
    (b"\xad\x47",),
    (b"\xaf\x73",),
    (b"\xaf\x73",),
    (b"\xac\x44",),
    (b"\xa3\x6c",),
    (b"\xcb\x00",),
    (b"\xcd\x22",),
    (b"\xc2\x10",),
    (b"\xc5\x00",),
    (b"\xc6\x0e",),
    (b"\xc7\x1f",),
    (b"\xc8\x0e",),
    (b"\xbf\x00",),
    (b"\xf9\x20",),
    (b"\x9b\x3b",),
    (b"\x93\x33\x7f\x00",),
    (b"\x70\x0e\x0f\x03\x0e\x0f\x03",),
    (b"\x71\x0e\x16\x03",),
    (b"\x91\x0e\x09",),
    (b"\xc3\x2c",),
    (b"\xc4\x1a",),
    (b"\xf0\x51\x13\x0c\x06\x00\x2f",),
    (b"\xf2\x51\x13\x0c\x06\x00\x33",),
    (b"\xf1\x3c\x94\x4f\x33\x34\xcf",),
    (b"\xf3\x4d\x94\x4f\x33\x34\xcf",),
    (b"\x36\x00",),
    (b"\x11", 200),
    (b"\x29", 200),
)


def config(rotation=0, options=0):
    """Both panels share SPI, reset and backlight. CS14 is first in landscape."""
    Pin(48, Pin.OUT, value=1)
    # Reset both controllers together before starting SPI. Leave GPIO15 high
    # so the panel driver does not replace this pulse with its short reset.
    Pin(14, Pin.OUT, value=0)
    Pin(13, Pin.OUT, value=0)
    rst = Pin(15, Pin.OUT, value=0)
    sleep_ms(100)
    rst.value(1)
    sleep_ms(480)
    bus = s3lcd.SPI_BUS(
        1, sck=17, mosi=18, dc=16, pclk=40_000_000, swap_color_bytes=True
    )
    # Smaller writes left dots along opposite edges. Send all 160 native
    # rows of each panel together and repeat the vendor startup sequence.
    return s3lcd.ESPLCD(
        bus, 40, 320, reset=-1, rotation=rotation, software_rotation=True,
        dual_cs=(14, 13), inversion_mode=False, color_space=s3lcd.RGB,
        custom_init=_INIT * 2, dma_rows=160, options=options,
    )


def deinit(tft, display_off=False):
    tft.deinit()
    if display_off:
        Pin(48, Pin.OUT, value=0)
