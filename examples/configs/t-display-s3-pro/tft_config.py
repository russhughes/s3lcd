"""LilyGO T-Display-S3 Pro, 222 x 480 ST7796U SPI LCD."""

from machine import Pin
from time import sleep_ms
import s3lcd

BOARD = "t-display-s3-pro"
TFA = BFA = 0
TALL = 0
WIDE = 1

# LilyGO's TFT_eSPI Setup214, ST7796_Init.h and ST7796_Rotation.h
# https://github.com/Xinyuan-LilyGO/T-Display-S3-Pro/tree/master/lib/TFT_eSPI
_INIT = (
    (b"\x01", 120),
    (b"\x11", 120),
    (b"\xf0\xc3",),
    (b"\xf0\x96",),
    (b"\x36\x48",),
    (b"\x3a\x55",),
    (b"\xb4\x01",),
    (b"\xb6\x80\x02\x3b",),
    (b"\xe8\x40\x8a\x00\x00\x29\x19\xa5\x33",),
    (b"\xc1\x06",),
    (b"\xc2\xa7",),
    (b"\xc5\x18", 120),
    (b"\xe0\xf0\x09\x0b\x06\x04\x15\x2f\x54\x42\x3c\x17\x14\x18\x1b",),
    (b"\xe1\xe0\x09\x0b\x06\x04\x03\x2b\x43\x42\x3b\x16\x14\x17\x1b", 120),
    (b"\xf0\x3c",),
    (b"\xf0\x69", 120),
    (b"\x29", 120),
)

# The 222 visible columns are centered in 320 columns of controller RAM.
_ROTATIONS = (
    (222, 480, 49, 0, False, True, False),
    (480, 222, 0, 49, True, False, False),
    (222, 480, 49, 0, False, False, True),
    (480, 222, 0, 49, True, True, True),
)


def config(rotation=0, options=0):
    Pin(14, Pin.OUT, value=1)  # Deselect the SD card on the shared SPI bus.
    bl = Pin(48, Pin.OUT, value=0)
    sleep_ms(120)
    # Reduce to 40 MHz if your panel shows display artifacts.
    bus = s3lcd.SPI_BUS(
        1, mosi=17, sck=18, dc=9, cs=39, pclk=80_000_000, swap_color_bytes=True
    )
    display = s3lcd.ESPLCD(
        bus, 222, 480, reset=47, rotation=rotation, rotations=_ROTATIONS,
        custom_init=_INIT, color_space=s3lcd.BGR, inversion_mode=True, options=options,
    )
    bl.value(1)
    return display


def deinit(tft, display_off=False):
    tft.deinit()
    if display_off:
        Pin(48, Pin.OUT, value=0)
