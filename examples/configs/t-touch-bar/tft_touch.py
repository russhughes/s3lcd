"""Polled FT6336U input for the dual-LCD LilyGO T-Touch Bar."""

from machine import I2C, Pin
from time import sleep_ms


class Touch:
    """Set rotation to match the display. Use read_raw() for continuous swipes."""

    def __init__(self, rotation=0, i2c=None, reset=True):
        self.rotation = rotation
        self._data = bytearray(5)
        Pin(39, Pin.OUT, value=1)  # Touch enable
        sleep_ms(20)
        if reset:
            rst = Pin(9, Pin.OUT, value=0)
            sleep_ms(20)
            rst.value(1)
            sleep_ms(300)
        if i2c is None:
            i2c = I2C(0, sda=Pin(10), scl=Pin(11), freq=400_000)
        self.i2c = i2c
        if 0x38 not in i2c.scan():
            raise OSError("FT6336U not found at 0x38")

    def read_raw(self):
        """First contact in native 40 x 360 strip coordinates, or None."""
        data = self._data
        self.i2c.readfrom_mem_into(0x38, 0x02, data)
        # TD_STATUS, P1_XH, P1_XL, P1_YH, P1_YL. Events 0 and 2 are down/contact.
        if (data[0] & 15) not in (1, 2) or data[1] & 0x40:
            return None
        x = ((data[1] & 15) << 8) | data[2]
        y = ((data[3] & 15) << 8) | data[4]
        if x >= 40 or y >= 360:
            return None
        return x, y

    def read(self):
        """Return display (x, y), or None on release or over the center gap."""
        point = self.read_raw()
        if point is None:
            return None
        x, y = point
        # The continuous sensor spans 160 pixels, a 40-unit gap, then 160 more.
        if 160 <= y < 200:
            return None
        if y >= 200:
            y -= 40
        r = self.rotation % 4
        if r == 1:
            return y, 39 - x
        if r == 2:
            return 39 - x, 319 - y
        if r == 3:
            return 319 - y, x
        return x, y
