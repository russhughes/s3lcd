# Copyright (c) 2026 Russ Hughes
# SPDX-License-Identifier: MIT

"""Tilt controls for Roids on the round Waveshare ESP32-S3-LCD-1.28."""

import utime
import vga1_8x8 as font
from tft_tilt import Tilt


class Action:
    """Expose a sampled action as an active-low input."""

    def __init__(self, active=False):
        self.active = active

    def value(self):
        return 0 if self.active else 1


class Controls:
    """Use TinyLander's tilt directions, automatic fire and BOOT hyperspace."""

    def __init__(self, button):
        self.left = Action()
        self.right = Action()
        self.fire = Action(True)
        self.thrust = Action()
        self.hyper = Action()
        self.power = 0
        self.ready = False
        self.held = self.raw = False
        self.changed = utime.ticks_ms()
        self.tilt = Tilt(button)

    def launch(self, display):
        """Wait for a tap or BOOT, then measure the player's neutral pose."""
        display.fill(0)
        for y, text, color in (
            (52, "R O I D S", 0x07FF),
            (88, "Tilt to steer", 0xFFFF),
            (102, "Lift near edge to burn", 0xFFFF),
            (116, "Auto fire", 0xFFFF),
            (130, "BOOT for hyperspace", 0xFFFF),
            (166, "TAP TO START", 0xFFE0),
        ):
            display.text(font, text, 120 - len(text) * 4, y, color)
        display.show()
        while not self.tilt.start(display):
            utime.sleep_ms(15)
        while self.tilt.start(display):
            utime.sleep_ms(15)
        display.fill(0)
        self.tilt.prepare(display)
        import vga1_bold_16x32 as digits
        for number in "321":
            display.fill(0)
            display.text(digits, number, 112, 104, 0x07FF)
            display.show()
            utime.sleep_ms(1000)
        display.fill(0)
        self.ready = True

    def poll(self, display):
        """Sample both axes once per frame and jump once per debounced press."""
        if not self.ready:
            self.launch(display)
        self.left.active, self.right.active, self.power = self.tilt.sample(display)
        self.thrust.active = self.power > 0
        self.hyper.active = False
        down = not self.tilt.button.value()
        now = utime.ticks_ms()
        if down != self.raw:
            self.raw = down
            self.changed = now
        elif down != self.held and utime.ticks_diff(now, self.changed) >= 25:
            self.held = down
            self.hyper.active = down
            self.changed = now

    def close(self):
        """Release the tap timer and restore the accelerometer."""
        self.tilt.close()
