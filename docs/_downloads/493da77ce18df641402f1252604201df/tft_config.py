"""LilyGO T-Display-S3 AMOLED, 1.91-inch RM67162 in quad SPI mode."""
from machine import Pin
from time import sleep_ms
import s3lcd

BOARD = "t-display-s3-amoled"
TFA = BFA = 0
WIDE = 1
TALL = 0

# LilyGO T-Display-S3-AMOLED/examples/factory/rm67162.cpp, QSPI sequence.
# Repeat as in the factory example. Brightness is set by command 0x51.
_INIT = (
    (b"\x11", 120),
    (b"\x3a\x55",),
    (b"\x51\x00",),
    (b"\x29", 120),
    (b"\x51\xb0",),
) * 3

_ROTATIONS = (
    (240, 536, 0, 0, False, False, False),
    (536, 240, 0, 0, True, True, False),
    (240, 536, 0, 0, False, True, True),
    (536, 240, 0, 0, True, False, True),
)


def config(rotation=0, options=0):
    # GPIO 38 enables panel power on V2.0 and drives the green LED on V1.0.
    Pin(38, Pin.OUT, value=1)
    sleep_ms(150)
    bus = s3lcd.SPI_BUS(2, mosi=18, quad_pins=(7, 48, 5), sck=47, dc=-1, cs=6,
                        pclk=40_000_000, swap_color_bytes=True)
    return s3lcd.ESPLCD(bus, 240, 536, reset=17, rotation=rotation,
                        rotations=_ROTATIONS, custom_init=_INIT,
                        inversion_mode=False, color_space=s3lcd.RGB,
                        options=options)


def deinit(tft, display_off=False):
    tft.deinit()
    if display_off:
        Pin(17, Pin.OUT, value=0)
        Pin(38, Pin.OUT, value=0)
