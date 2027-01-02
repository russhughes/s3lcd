"""Polled CST816 input for the Waveshare ESP32-S3-Touch-LCD-1.69."""

from machine import I2C, Pin
from time import sleep_ms

# Keep calibration on the device so reinstalling the profile preserves it.
try:
    from ws169_calibration import X_SCALE, X_OFFSET, Y_SCALE, Y_OFFSET
except ImportError:
    X_SCALE = Y_SCALE = 100
    X_OFFSET = Y_OFFSET = 0

CALIBRATION = (X_SCALE, X_OFFSET, Y_SCALE, Y_OFFSET)
_ADDRESS = 0x15
_WIDTH, _HEIGHT = 240, 280


def calibrate(x, y, settings):
    """Apply native calibration before display rotation.

    Args:
        x: Raw horizontal coordinate.
        y: Raw vertical coordinate.
        settings: X scale, X offset, Y scale and Y offset.

    Returns:
        A point clipped to the 240 by 280 panel.
    """
    sx, ox, sy, oy = settings
    x = max(0, min(_WIDTH - 1, (x * sx + 50) // 100 + ox))
    y = max(0, min(_HEIGHT - 1, (y * sy + 50) // 100 + oy))
    return x, y


class Touch:
    """Read the first contact in display coordinates."""

    def __init__(self, rotation=0, i2c=None, reset=True):
        """Start polling on the bus shared with the IMU and RTC.

        Args:
            rotation: Rotation index matching tft_config.config().
            i2c: Existing bus, or None to configure I2C0.
            reset: Pulse the touch reset line before setup.

        Raises:
            OSError: If the controller does not acknowledge setup.
        """
        self.rotation = rotation
        self._data = bytearray(5)
        if i2c is None:
            i2c = I2C(0, scl=Pin(10), sda=Pin(11), freq=400_000)
        self.i2c = i2c
        if reset:
            rst = Pin(13, Pin.OUT, value=0)
            sleep_ms(20)
            rst.value(1)
            sleep_ms(300)
        # Disable automatic sleep so polling works without a GPIO14 interrupt.
        i2c.writeto_mem(_ADDRESS, 0xFE, b"\x01")

    def read_raw(self):
        """Poll the contact count and both coordinates in a single transfer.

        Returns:
            An uncalibrated (x, y) pair or None for idle, release or invalid samples.

        Raises:
            OSError: If the I2C transfer fails.
        """
        data = self._data
        self.i2c.readfrom_mem_into(_ADDRESS, 0x02, data)
        # The high two bits of X encode down (0), up (1) or contact (2).
        if data[0] != 1 or data[1] & 0x40:
            return None
        x = ((data[1] & 15) << 8) | data[2]
        y = ((data[3] & 15) << 8) | data[4]
        if x >= _WIDTH or y >= _HEIGHT:
            return None
        return x, y

    def read(self):
        """Read a calibrated contact in display coordinates.

        Returns:
            A rotated point or None when there is no valid contact.

        Raises:
            OSError: If the I2C transfer fails.
        """
        point = self.read_raw()
        if point is None:
            return None
        x, y = calibrate(point[0], point[1], CALIBRATION)
        width, height = _WIDTH, _HEIGHT
        for _ in range(self.rotation % 4):
            x, y = y, width - 1 - x
            width, height = height, width
        return x, y
