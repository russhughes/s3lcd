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
# Guition wires 16 RGB565 data lines to the panel's 18-bit input layout.
# Keep the vendor COLMOD value (0x60). Selecting 0x50 distorts gradients
# even though the ESP32 framebuffer and RGB bus both use RGB565.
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
    "ff7701000000", "3600", "3a60", "20", "11",  # Guition COLMOD, inversion off, sleep out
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


def config(rotation=0, options=0, *, double_buffer=True, zero_copy=False,
           dirty_tracking=False, freq=None, bounce_buffer_lines=None):
    """Configure the Guition panel and return a display ready for init().

    Args:
        rotation: Initial orientation in quarter turns.
        options: Display drawing options.
        double_buffer: Swap between two panel framebuffers.
        zero_copy: Draw directly into the back buffer.
        dirty_tracking: Synchronize modified tiles after each swap.
        freq: Pixel clock in Hz. Defaults to 12 MHz with bounce buffers
            and 8 MHz without them.
        bounce_buffer_lines: Rows per internal buffer. Defaults to 10 on
            supported firmware. Set to zero for direct PSRAM scanout.

    Returns:
        An uninitialized s3lcd display.

    Raises:
        TypeError: A positive buffer size was requested on older firmware.
        ValueError: The requested bus settings are invalid.
    """
    backlight = Pin(38, Pin.OUT, value=0)
    # D0..D15 in blue, green, red order, least significant bit first.
    pins = (4, 5, 6, 7, 15, 8, 20, 3, 46, 9, 10, 11, 12, 13, 14, 0)
    args = dict(
        double_buffer=double_buffer, zero_copy=zero_copy, dirty_tracking=dirty_tracking,
        de=18, pclk=21,
        hsync=(16, 8, 20, 10),  # GPIO, pulse, back porch, front porch
        vsync=(17, 8, 10, 10),
    )
    # Stage scanout in internal RAM so PSRAM traffic cannot starve the LCD DMA
    # as easily during redraws. Older drivers need a slower direct pixel clock.
    lines = 10 if bounce_buffer_lines is None else bounce_buffer_lines
    if lines:
        try:
            bus = s3lcd.RGB_BUS(pins, freq=12_000_000 if freq is None else freq,
                                bounce_buffer_lines=lines, **args)
        except TypeError:
            if bounce_buffer_lines is not None:
                raise
            lines = 0
    if not lines:
        bus = s3lcd.RGB_BUS(pins, freq=8_000_000 if freq is None else freq, **args)
    display = s3lcd.ESPLCD(bus, 480, 480, inversion_mode=False,
                            rotation=rotation, options=options)
    _init_panel()
    backlight(1)
    return display


def deinit(tft, display_off=False):
    """Stop RGB scanout and turn off the backlight."""
    Pin(38, Pin.OUT, value=0)
    tft.deinit()
