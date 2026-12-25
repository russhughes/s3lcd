"""Guition ESP32-4848S040C_I, 480x480 ST7701S with RGB565 input."""

from machine import Pin
from time import sleep_ms
import s3lcd

BOARD = "esp32-4848s040c_i"
TFA = BFA = 0
TALL = 0
WIDE = 1

# ST7701S initialization for the Guition ESP32-4848S040C_I.
# Verified against Guition's 4.0inch_ESP32-4848S040.zip,
# Arduino_ST7701_RGBPanel.h, st7701_type1_init_operations.
# Based on Arduino_GFX v1.2.9 with Guition's panel settings.
# Also referenced lvgl_micropython's _st7701_type9.py.
# Pixel format changed to RGB565.
_INIT = (
    "ff7701000010",  # Command bank 0
    "c03b00", "c10d02", "c23105", "cd00",
    "b00011180e11060708072204120faa3118",
    "b10011190e120708080822041111a93218",
    "ff7701000011",  # Command bank 1
    "b060", "b132", "b207", "b380", "b549", "b785", "b821", "c178", "c278",
    "e0001b02", "e108a0000007a00000004444", "e211114444eda00000eca00000",
    "e300001111", "e44444", "e50ae9d8a00cebd8a00eedd8a010efd8a0",
    "e600001111", "e74444", "e809e8d8a00bead8a00decd8a00feed8a0",
    "eb0200e4e4880040", "ec3c00", "edab89765402ffffffffffff20456798ba",
    "ff7701000013", "e5e4",
    "ff7701000000", "3600", "3a50", "20", "11",  # RGB565, sleep out
)


def _init_panel():
    from binascii import unhexlify

    cs = Pin(39, Pin.OUT, value=1)
    clk = Pin(48, Pin.OUT, value=1)
    data = Pin(47, Pin.OUT, value=0)

    def send(packet):
        # Mode 3, MSB first. Each word has a D/C bit before the eight data bits.
        cs(0)
        try:
            dc = 0
            for byte in packet:
                word = dc | byte
                for shift in range(8, -1, -1):
                    clk(0)
                    data((word >> shift) & 1)
                    clk(1)
                dc = 0x100
        finally:
            cs(1)

    send(b"\x01")
    sleep_ms(150)
    for packet in _INIT:
        send(unhexlify(packet))
    sleep_ms(120)
    send(b"\x29")
    sleep_ms(20)


def config(rotation=0, options=0, *, double_buffer=True, zero_copy=False, dirty_tracking=False):
    """Configure the controller and return an ESPLCD ready for init()."""
    backlight = Pin(38, Pin.OUT, value=0)
    bus = s3lcd.RGB_BUS(
        # D0..D15 in blue, green, red order, least significant bit first.
        (4, 5, 6, 7, 15, 8, 20, 3, 46, 9, 10, 11, 12, 13, 14, 0),
        double_buffer=double_buffer, zero_copy=zero_copy, dirty_tracking=dirty_tracking,
        de=18, pclk=21, freq=12_000_000,
        hsync=(16, 8, 20, 10),  # GPIO, pulse, back porch, front porch
        vsync=(17, 8, 10, 10),
    )
    display = s3lcd.ESPLCD(bus, 480, 480, inversion_mode=False,
                            rotation=rotation, options=options)
    _init_panel()
    backlight(1)
    return display


def deinit(tft, display_off=False):
    """Stop RGB scanout and turn off the backlight."""
    Pin(38, Pin.OUT, value=0)
    tft.deinit()
