"""Polled TT21100 touchscreen for the original Espressif ESP32-S3-BOX."""

from machine import I2C, Pin


class Touch:
    """Read the first active finger. Set rotation to match the display."""

    def __init__(self, rotation=0, i2c=None):
        self.rotation = rotation
        self._irq = Pin(3, Pin.IN)
        if i2c is None:
            i2c = I2C(0, sda=Pin(8), scl=Pin(18), freq=400_000)
        self.i2c = i2c
        self._length = bytearray(2)
        self._point = None
        self.home = False
        # GPIO48 resets both the LCD and touch. Leave it to display.init().
        try:
            i2c.readfrom_into(0x24, self._length)
        except OSError:
            raise OSError("TT21100 not found at 0x24")

    def read(self):
        """Return (x, y) in display pixels while pressed, otherwise None."""
        # Active-low IRQ signals a new report, not the finger's current state.
        if not self._irq.value():
            self._update()
        if self._point is None:
            return None
        x, y = self._point
        r = self.rotation % 4
        if r == 1:
            return y, 319 - x
        if r == 2:
            return 319 - x, 239 - y
        if r == 3:
            return 239 - y, x
        return x, y

    def _update(self):
        # Espressif esp-bsp, esp_lcd_touch_tt21100. Reading the length alone
        # leaves the complete report available for the next I2C transaction.
        self.i2c.readfrom_into(0x24, self._length)
        size = self._length[0] | (self._length[1] << 8)
        if size <= 2 or size > 255:
            if size == 0:  # Controller reset
                self._point = None
                self.home = False
            return
        data = self.i2c.readfrom(0x24, size)
        if size == 14 and data[2] == 3:
            self.home = bool(data[5] & 1)
            return
        if size < 7 or data[2] != 1:  # Ignore non-touch reports.
            return
        self._point = None
        count = data[5] & 31
        if size != 7 + count * 10:
            return
        for offset in range(7, size, 10):
            # A lift-off record still carries the last coordinates.
            if data[offset] & 7 or not data[offset + 1] & 0x80:
                continue
            x = data[offset + 2] | (data[offset + 3] << 8)
            y = data[offset + 4] | (data[offset + 5] << 8)
            if x < 320 and y < 240:
                self._point = 319 - x, y
                return
