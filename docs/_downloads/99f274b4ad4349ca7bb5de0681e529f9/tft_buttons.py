"""T-Track motion in landscape orientation and the active-low BOOT switch."""

from machine import Pin
from time import ticks_diff, ticks_ms


class _Direction:
    """Count both Hall sensor edges and present a short active-low pulse."""

    def __init__(self, gpio):
        self._last = None
        self._count = 0
        self._read = 0
        self._pin = Pin(gpio, Pin.IN, Pin.PULL_UP)
        self._pin.irq(handler=self._edge, trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING)

    def _edge(self, pin):
        self._count = (self._count + 1) & 0xffff
        self._last = ticks_ms()

    def value(self):
        last = self._last
        return 0 if last is not None and 0 <= ticks_diff(ticks_ms(), last) < 100 else 1

    def steps(self):
        current = self._count
        delta = (current - self._read) & 0xffff
        self._read = current
        return delta


class Buttons:
    def __init__(self):
        self.name = "t-track"
        self.button = Pin(0, Pin.IN, Pin.PULL_UP)
        # G_S1 through G_S4 follow the factory sketch's landscape axes.
        self.right = _Direction(1)
        self.up = _Direction(2)
        self.left = _Direction(3)
        self.down = _Direction(10)
        self.fire = self.button
        self.thrust = self.up
        self.hyper = self.down

    def read(self):
        """Return (dx, dy, pressed) since the previous read."""
        dx = self.right.steps() - self.left.steps()
        dy = self.down.steps() - self.up.steps()
        return dx, dy, not self.button.value()

    def deinit(self):
        for direction in (self.left, self.right, self.up, self.down):
            direction._pin.irq(handler=None)
