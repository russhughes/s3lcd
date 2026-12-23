"""Polled CST226SE touchscreen for the LilyGO T-Display-S3 Pro."""

from machine import I2C, Pin
from time import sleep_ms


class Touch:
    """Read the first contact. Set rotation to match the display (0 to 3)."""

    def __init__(self, rotation=0, i2c=None, reset=True):
        self.rotation = rotation
        self._data = bytearray(7)
        if reset:
            rst = Pin(13, Pin.OUT, value=0)
            sleep_ms(100)
            rst.value(1)
            sleep_ms(100)
        if i2c is None:
            i2c = I2C(0, sda=Pin(5), scl=Pin(6), freq=400_000)
        self.i2c = i2c
        if 0x5A not in i2c.scan():
            raise OSError("CST226SE not found at 0x5A")

    def read(self):
        """Return (x, y) in display pixels or None for release or no contact."""
        # LilyGO SensorLib, TouchClassCST226::getPoint. The first contact
        # and count fit in the seven-byte header even for multi-touch.
        data = self._data
        self.i2c.readfrom_mem_into(0x5A, 0, data)
        if data[6] != 0xAB or data[0] == 0xAB or data[5] == 0x80:
            return None
        if not 1 <= (data[5] & 0x7F) <= 5:
            self.i2c.writeto_mem(0x5A, 0, b"\xab")
            return None

        x = (data[1] << 4) | (data[3] >> 4)
        y = (data[2] << 4) | (data[3] & 15)
        if x >= 222 or y >= 480:
            return None
        r = self.rotation % 4
        if r == 1:
            return y, 221 - x
        if r == 2:
            return 221 - x, 479 - y
        if r == 3:
            return 479 - y, x
        return x, y
