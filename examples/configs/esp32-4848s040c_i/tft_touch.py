"""Polled GT911 touch input for the Guition ESP32-4848S040C_I."""

from machine import I2C, Pin


class Touch:
    """Read the Guition GT911 in display coordinates."""

    def __init__(self, rotation=0):
        """Initialize I2C and locate the touch controller.

        Args:
            rotation: Rotation index used by the display.

        Raises:
            OSError: Neither GT911 address responded.
        """
        self.rotation = rotation
        self.i2c = I2C(0, sda=Pin(19), scl=Pin(45), freq=400_000)
        self._point = None
        devices = self.i2c.scan()
        for address in (0x5D, 0x14):
            if address in devices:
                self.address = address
                return
        raise OSError("GT911 not found")

    def read(self):
        """Return the first contact in display coordinates, or None on release."""
        status = self.i2c.readfrom_mem(self.address, 0x814E, 1, addrsize=16)[0]
        if status & 0x80:
            point = None
            if 1 <= (status & 15) <= 5:
                data = self.i2c.readfrom_mem(self.address, 0x8150, 4, addrsize=16)
                x = data[0] | (data[1] << 8)
                y = data[2] | (data[3] << 8)
                if x < 480 and y < 480:
                    point = (x, y)
            self.i2c.writeto_mem(self.address, 0x814E, b"\x00", addrsize=16)
            self._point = point
        if self._point is None:
            return None
        x, y = self._point
        for _ in range(self.rotation % 4):
            x, y = y, 479 - x
        return x, y
