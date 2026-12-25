"""LilyGO T-RGB H583 2.1-inch half circle, 480x480 ST7701S with XL9535 control lines."""

from binascii import unhexlify
from machine import I2C, Pin
from time import sleep_ms
import s3lcd

BOARD = "t-rgb"
ROUND = True
TFA = BFA = TALL = WIDE = 0

# st7701_2_1_inches from github.com/Xinyuan-LilyGO/LilyGo-T-RGB/src/RGBPanelInit.h
# Copyright (c) 2024 Shenzhen Xin Yuan Electronic Technology Co., Ltd (MIT, see LICENSE).
_INIT = (
    "ff7701000010",
    "c03b00",
    "c10b02",
    "c20702",
    "cc10",
    "cd08",
    "b00011160e110605090821061310293118",
    "b10011160e1107050909210513112a3118",
    "ff7701000011",
    "b06d",
    "b137",
    "b281",
    "b380",
    "b543",
    "b785",
    "b820",
    "c178",
    "c278",
    "c38c",
    "d088",
    "e0000002",
    "e103a0000004a00000002020",
    "e200000000000000000000000000",
    "e300001100",
    "e42200",
    "e505eca0a007eea0a00000000000000000",
    "e600001100",
    "e72200",
    "e806eda0a008efa0a00000000000000000",
    "eb00004040000000",
    "edffffffba0abf45ffff54fba0abffffff",
    "ef100d04083f1f",
    "ff7701000013",
    "ef08",
    "ff7701000000",
    "3608",
    "3a66",
    "11",
    "29",
)


def _init_panel():
    """Power and reset both controllers, then send 9-bit words via XL9535."""
    i2c = I2C(0, sda=Pin(8), scl=Pin(48), freq=400000)
    port = bytearray(1)

    def write(value):
        port[0] = value
        i2c.writeto_mem(0x20, 2, port)

    # P00 stays input, P02 enables power and P07 deselects the SD card.
    idle = 0xfe | (i2c.readfrom_mem(0x20, 2, 1)[0] & 1)
    write(idle)
    i2c.writeto_mem(0x20, 6, b"\x01")
    sleep_ms(20)
    write(idle & ~0x42)  # P01 touch reset, P06 LCD reset
    sleep_ms(25)
    write(idle)
    sleep_ms(150)

    # P03 CS, P04 data, P05 clock. First bit selects command or data.
    base = idle & ~0x38
    for packet in _INIT:
        dc = 0
        for byte in unhexlify(packet):
            word = dc | byte
            write(idle & ~0x08)
            for shift in range(8, -1, -1):
                value = base | (((word >> shift) & 1) << 4)
                write(value)
                write(value | 0x20)
            write(idle)
            dc = 0x100
        if packet in ("11", "29"):
            sleep_ms(120)


def config(rotation=0, options=0, *, double_buffer=True, zero_copy=False,
           dirty_tracking=False, freq=None, bounce_buffer_lines=None):
    """Configure the T-RGB and return a display ready for init().

    Args:
        rotation: Initial orientation in quarter turns.
        options: Display drawing options.
        double_buffer: Swap between two panel framebuffers.
        zero_copy: Draw directly into the back buffer.
        dirty_tracking: Synchronize modified tiles after a swap.
        freq: Pixel clock in Hz. Defaults to 8 MHz with bounce buffers
            or 6 MHz without them.
        bounce_buffer_lines: Rows per internal buffer. Defaults to 10 on
            supported firmware. Use zero for direct PSRAM scanout.

    Returns:
        An uninitialized s3lcd display.
    """
    backlight = Pin(46, Pin.OUT, value=0)
    pins = (7, 6, 5, 3, 2, 14, 13, 12, 11, 10, 9, 21, 18, 17, 16, 15)
    args = dict(
        de=45, pclk=42, pclk_active_neg=True,
        hsync=(47, 1, 30, 50), vsync=(41, 1, 30, 20),
        double_buffer=double_buffer, zero_copy=zero_copy, dirty_tracking=dirty_tracking,
    )
    lines = 10 if bounce_buffer_lines is None else bounce_buffer_lines
    if lines:
        try:
            bus = s3lcd.RGB_BUS(pins, freq=8_000_000 if freq is None else freq,
                                bounce_buffer_lines=lines, **args)
        except TypeError:
            # Released v0.10.0 firmware lacks the new keyword.
            if bounce_buffer_lines is not None:
                raise
            lines = 0
    if not lines:
        bus = s3lcd.RGB_BUS(pins, freq=6_000_000 if freq is None else freq, **args)
    display = s3lcd.ESPLCD(bus, 480, 480, inversion_mode=False,
                            rotation=rotation, options=options)
    _init_panel()
    backlight(1)
    return display


def deinit(tft, display_off=False):
    """Turn off the backlight and stop RGB scanout."""
    Pin(46, Pin.OUT, value=0)
    tft.deinit()
