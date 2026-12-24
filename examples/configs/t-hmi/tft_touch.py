"""Polled XPT2046 resistive touchscreen for the LilyGO T-HMI."""

from machine import Pin, SPI


# Raw ADC values at landscape x=24,295 and y=24,215 on the tested T-HMI.
# Override these for panels with different resistive touch calibration.
CALIBRATION = (530, 3294, 3275, 732)


class Touch:
    """Set rotation to match the LCD. The landscape game uses rotation 1."""

    def __init__(self, rotation=0, spi=None, calibration=CALIBRATION):
        self.rotation = rotation
        self.calibration = calibration
        self._cs = Pin(2, Pin.OUT, value=1)
        self._irq = Pin(9, Pin.IN, Pin.PULL_UP)
        if spi is None:
            spi = SPI(1, baudrate=1_000_000, polarity=0, phase=0,
                      sck=Pin(1), mosi=Pin(3), miso=Pin(4))
        self.spi = spi
        self._data = bytearray(3)

    def _adc(self, command):
        # 12-bit differential conversion. Power down between reads for PENIRQ.
        data = self._data
        self._cs(0)
        try:
            self.spi.write_readinto(command, data)
        finally:
            self._cs(1)
        return ((data[1] << 8) | data[2]) >> 3

    def read_raw(self):
        """Return a median sample from both ADC channels, or None on release."""
        if self._irq():
            return None
        xs, ys = [], []
        for _ in range(5):
            xs.append(self._adc(b"\xd0\x00\x00"))
            ys.append(self._adc(b"\x90\x00\x00"))
        if self._irq():
            return None
        xs.sort()
        ys.sort()
        # Reject unstable samples as the stylus lands or lifts.
        if xs[3] - xs[1] > 120 or ys[3] - ys[1] > 120:
            return None
        if not (0 < xs[2] < 4095 and 0 < ys[2] < 4095):
            return None
        return xs[2], ys[2]

    def read(self):
        """Return the pressed pixel in the current rotation, or None."""
        point = self.read_raw()
        if point is None:
            return None
        a, b = point
        # In landscape the Y channel runs left to right, X runs bottom to top.
        left, right, top, bottom = self.calibration
        x = _scale(b, left, right, 319)
        y = _scale(a, top, bottom, 239)
        r = self.rotation % 4
        if r == 1:
            return x, y
        if r == 2:
            return y, 319 - x
        if r == 3:
            return 319 - x, 239 - y
        return 239 - y, x


def _scale(value, start, end, last):
    """Map the two inset calibration targets to pixels and clamp at the bezel."""
    span = end - start
    pixel = 24 + ((value - start) * (last - 48) + span // 2) // span
    return min(last, max(0, pixel))
