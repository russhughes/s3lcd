# SPDX-License-Identifier: MIT
"""Read the original LilyGO T-Embed wheel and its active-low BOOT switch."""

from machine import Encoder, Pin
from time import ticks_diff, ticks_ms


class Rotary:
    """Count wheel detents with a hardware encoder and debounce the center button.

    Use one instance per wheel. The counter continues running between reads.
    Poll read() every 5 to 10 ms to catch short button presses.
    """

    def __init__(self, unit=0, reverse=False, edges=2):
        """Use a free PCNT unit. Set edges per click or reverse the direction."""
        if edges not in (1, 2, 4):
            raise ValueError("edges must be 1, 2 or 4 per detent")
        self._edges = edges
        self._sign = 1 if reverse else -1
        self._button = Pin(0, Pin.IN, Pin.PULL_UP)
        self._sample = self._pressed = False
        self._since = ticks_ms()
        self._a = Pin(1, Pin.IN, Pin.PULL_UP)
        self._b = Pin(2, Pin.IN, Pin.PULL_UP)
        self._encoder = Encoder(unit, self._a, self._b, phases=4, filter_ns=10000)
        self._last = self._encoder.value()
        level = self._a.value()
        self._detent = level if level == self._b.value() else None

    def read(self):
        """Return (signed steps since last read, center button held).

        Clockwise steps are positive by default. Keep partial detents until
        completed or reversed. Button changes must stay stable for 20 ms.
        """
        steps = self._steps()
        now = ticks_ms()
        down = not self._button.value()
        if down != self._sample:
            self._sample = down
            self._since = now
        elif ticks_diff(now, self._since) >= 20:
            self._pressed = down
        return steps * self._sign, self._pressed

    def _steps(self):
        """Resolve movement against the last completed detent."""
        count = self._encoder.value()
        delta = count - self._last
        if self._edges == 2:
            # The T-Embed rests at 00 or 11. Ignore half-steps, including
            # contact bounce, until the wheel reaches a detent.
            level = self._a.value()
            if level != self._b.value() or count != self._encoder.value():
                return 0
            previous = self._detent
            self._detent = level
            self._last = count
            if previous is None:
                return 0
            # Each click toggles the resting level. If PCNT missed one
            # edge, choose the adjacent even count with the right parity.
            # Rebase here so the error cannot carry into a reversal.
            if delta & 1:
                delta -= 1
                if (delta // 2) & 1 != (level ^ previous):
                    delta += 2
            return delta // 2

        steps = abs(delta) // self._edges
        if delta < 0:
            steps = -steps
        self._last += steps * self._edges
        return steps

    def deinit(self):
        """Stop counting and release the PCNT unit."""
        self._encoder.deinit()
