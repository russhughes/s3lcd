"""Single-contact FT3267 touch input for the LilyGO T-RGB H583."""

from errno import ENODEV, ETIMEDOUT
from machine import I2C, Pin


class Touch:
    """Read touch coordinates in the display's logical rotation."""

    def __init__(self, rotation=0, i2c=None):
        self.rotation = rotation % 4
        self.i2c = i2c or I2C(0, sda=Pin(8), scl=Pin(48), freq=400000)
        self._point = None
        self.data = bytearray(5)

    def read(self):
        """Return the first (x, y) contact or None while idle."""
        data = self.data
        try:
            self.i2c.readfrom_mem_into(0x38, 2, data)
        except OSError as exc:
            if exc.errno in (ENODEV, ETIMEDOUT):
                # A missed sample during a drag is not a finger release.
                point = self._point
                self._point = None
                return point
            raise
        if not data[0] & 15 or data[1] >> 6 == 1:
            self._point = None
            return None
        x = ((data[1] & 15) << 8) | data[2]
        y = ((data[3] & 15) << 8) | data[4]
        if x >= 480 or y >= 480:
            return None
        for _ in range(self.rotation):
            x, y = y, 479 - x
        self._point = (x, y)
        return self._point
