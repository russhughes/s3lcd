"""Polled FT6336 touchscreen for the WT32-SC01 Plus."""

from machine import I2C, Pin


class Touch:
    """Create after display.init(). GPIO4 resets both the LCD and touch panel."""

    def __init__(self, rotation=0, i2c=None):
        self.rotation = rotation
        self._data = bytearray(5)
        if i2c is None:
            i2c = I2C(0, sda=Pin(6), scl=Pin(5), freq=400_000)
        self.i2c = i2c
        if 0x38 not in i2c.scan():
            raise OSError("FT6336 not found at 0x38")

    def read(self):
        """Return the first active (x, y) in display pixels or None on release."""
        data = self._data
        self.i2c.readfrom_mem_into(0x38, 0x02, data)
        # TD_STATUS followed by XH, XL, YH, YL. Events 0 and 2 are down/contact.
        if (data[0] & 15) not in (1, 2) or data[1] & 0x40:
            return None
        x = ((data[1] & 15) << 8) | data[2]
        y = ((data[3] & 15) << 8) | data[4]
        if x >= 320 or y >= 480:
            return None
        r = self.rotation % 4
        if r == 1:
            return y, 319 - x
        if r == 2:
            return 319 - x, 479 - y
        if r == 3:
            return 479 - y, x
        return x, y
