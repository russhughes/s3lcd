# Copyright (c) 2026 Russ Hughes
# SPDX-License-Identifier: MIT

"""Waveshare ESP32-S3-LCD-1.28 steering in the default display orientation."""

import math
import struct
import time
from machine import I2C, Pin, Timer

ADDRESS = 0x6B
TURN_ON = 10
TURN_OFF = 7
FAST_TURN = 22
IDLE_PITCH = 6
FULL_PITCH = 26
TAP_DELTA = 1638  # Approximately 0.10 g on the axis normal to the glass.


class Tilt:
    """Steer with roll, throttle with pitch and launch with a tap or BOOT."""

    action = "TAP"

    def __init__(self, button):
        """Save the original configuration and enable 500 Hz, +/-2 g samples."""
        self.button = button
        self.bus = I2C(0, sda=Pin(6), scl=Pin(7), freq=400000)
        if self._read(0) != 5:
            raise ValueError("QMI8658 not found")
        self.saved = self._read(2), self._read(3), self._read(8)
        self.down = False
        self.failed = False
        self.timer = None
        self.tapped = False
        self.last_z = None
        try:
            self._write(8, 0)
            self._write(2, self.saved[0] | 0x40)  # Increment register on burst reads.
            self._write(3, 4)
            self._write(8, 1)
            time.sleep_ms(100)
        except BaseException:
            self.close()
            raise

    def _read(self, register):
        return self.bus.readfrom_mem(ADDRESS, register, 1)[0]

    def _write(self, register, value):
        self.bus.writeto_mem(ADDRESS, register, bytes([value]))

    def _angles(self):
        """Return roll and pitch in degrees. Face up gives negative Z."""
        try:
            data = self.bus.readfrom_mem(ADDRESS, 0x35, 6)
        except OSError:
            self.failed = True
            raise
        x, y, z = struct.unpack("<hhh", data)
        roll = math.degrees(math.atan2(x, math.sqrt(y*y + z*z)))
        return roll, math.degrees(math.atan2(y, -z))

    def _watch(self, timer):
        """Latch brief Z impulses between demo frames in a soft callback."""
        if self.timer is None or self.failed or self.tapped:
            return
        try:
            z = struct.unpack("<h", self.bus.readfrom_mem(ADDRESS, 0x39, 2))[0]
        except OSError:
            self.failed = True
            return
        if self.last_z is not None and abs(z - self.last_z) >= TAP_DELTA:
            self.tapped = True
        self.last_z = z

    def _stop(self):
        """Stop sampling before calibration, flight or sensor shutdown."""
        if self.timer is not None:
            self.timer.deinit()
            self.timer = None
        self.last_z = None
        self.tapped = False

    def start(self, display):
        """Accept a single tap or BOOT while waiting for launch or retry."""
        if self.failed:
            raise OSError("Tap sensor read failed")
        if self.timer is None:
            self.timer = Timer(0)
            self.timer.init(period=4, mode=Timer.PERIODIC, callback=self._watch)
        if self.tapped:
            self.tapped = False
            self.last_z = None
            return True
        down = not self.button.value()
        if down != self.down:
            time.sleep_ms(25)
            self.down = not self.button.value()
        return self.down

    def prepare(self, display):
        """Zero both axes after BOOT release, before each flight."""
        self._stop()
        import vga1_8x8 as font
        display.text(font, "HOLD LEVEL", 80, 213, 0xFFFF)
        display.show()
        time.sleep_ms(150)
        roll_sum = pitch_sum = 0
        for _ in range(10):
            roll, pitch = self._angles()
            roll_sum += roll
            pitch_sum += pitch
            time.sleep_ms(15)
        self.zero_roll = roll_sum / 10
        self.zero_pitch = pitch_sum / 10
        self.roll = self.pitch = 0
        self.turn = self.wait = 0

    def sample(self, display):
        """Rate-limit steering independently of the proportional throttle."""
        roll, pitch = self._angles()
        self.roll += (roll - self.zero_roll - self.roll) * 0.4375
        self.pitch += (self.zero_pitch - pitch - self.pitch) * 0.5

        # Turn immediately on entry or reversal, then every 2 or 3 frames.
        previous = self.turn
        if abs(self.roll) >= TURN_ON:
            self.turn = 1 if self.roll > 0 else -1
        elif self.roll * self.turn <= TURN_OFF:
            self.turn = 0
        step = 0
        if self.turn and (self.turn != previous or not self.wait):
            step = self.turn
            self.wait = 1 if abs(self.roll) >= FAST_TURN else 2
        elif self.wait:
            self.wait -= 1

        # Quantize to 32 equal steps so fuel accounting stays exact.
        fraction = (self.pitch - IDLE_PITCH) / (FULL_PITCH - IDLE_PITCH)
        throttle = max(0, min(32, round(32 * fraction))) / 32
        return step > 0, step < 0, throttle

    def close(self):
        """Restore sensor settings, including after Ctrl-C."""
        self._stop()
        ctrl1, ctrl2, ctrl7 = self.saved
        self._write(8, 0)
        self._write(3, ctrl2)
        self._write(2, ctrl1)
        self._write(8, ctrl7)
