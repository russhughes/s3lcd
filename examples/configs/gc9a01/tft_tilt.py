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

    def __init__(self, button, tap_delta=TAP_DELTA):
        """Save the original configuration and enable 500 Hz, +/-2 g samples."""
        self.button = button
        self.tap_delta = tap_delta
        self.bus = I2C(0, sda=Pin(6), scl=Pin(7), freq=400000)
        if self._read(0) != 5:
            raise ValueError("QMI8658 not found")
        self.saved = self._read(2), self._read(3), self._read(8)
        self.down = False
        self.failed = False
        self.interrupted = False
        self.timer = None
        self.tapped = False
        self.last_z = None
        try:
            self._write(8, 0)
            self._write(2, self.saved[0] | 0x40)  # Increment register on burst reads.
            self._write(3, 4)
            self._enable()
        except BaseException:
            self.close()
            raise

    def _enable(self):
        """Start accelerometer sampling and allow it to settle."""
        self._write(8, 1)
        time.sleep_ms(100)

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

    def _tap_sample(self):
        """Check the latest sample. Games can override this for stricter detection."""
        z = struct.unpack("<h", self.bus.readfrom_mem(ADDRESS, 0x39, 2))[0]
        hit = self.last_z is not None and abs(z - self.last_z) >= self.tap_delta
        self.last_z = z
        return hit

    def _watch(self, timer):
        """Latch brief Z impulses between demo frames in a soft callback."""
        try:
            if self.timer is None or self.failed or self.tapped:
                return
            try:
                self.tapped = self._tap_sample()
            except OSError:
                self.failed = True
                return
        except KeyboardInterrupt:
            # Deliver Ctrl-C in the foreground so the caller can clean up.
            self.interrupted = True

    def _stop(self):
        """Stop sampling before calibration, flight or sensor shutdown."""
        if self.timer is not None:
            self.timer.deinit()
            self.timer = None
        self.last_z = None
        self.tapped = False

    def tap(self):
        """Start monitoring on first use and consume one latched impulse."""
        if self.interrupted:
            raise KeyboardInterrupt
        if self.failed:
            raise OSError("Tap sensor read failed")
        if self.timer is None:
            self.timer = Timer(0)
            self.timer.init(period=4, mode=Timer.PERIODIC, callback=self._watch)
        if self.tapped:
            self.tapped = False
            self.last_z = None
            return True
        return False

    def start(self, display):
        """Accept a single tap or BOOT while waiting for launch or retry."""
        if self.tap():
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


class HardwareTilt(Tilt):
    """Use the QMI8658 FIRM tap preset and accept only screen-normal impacts."""

    _saved_tap = None

    def _command(self, block):
        """Load one tap parameter block using the CTRL9 command handshake."""
        for offset, value in enumerate(block):
            self._write(0x0B + offset, value)
        for command, expected in ((0x0C, 0x80), (0, 0)):
            self._write(0x0A, command)
            start = time.ticks_ms()
            while (self._read(0x2D) & 0x80) != expected:
                if time.ticks_diff(time.ticks_ms(), start) > 500:
                    raise OSError("QMI8658 tap configuration timed out")
                time.sleep_ms(1)

    def _enable(self):
        """Configure the hardware detector while both motion sensors are off."""
        if self.saved[2] or self._read(9) or self._read(10):
            raise OSError("QMI8658 already in use")
        self._saved_tap = [self._read(reg) for reg in range(0x0B, 0x13)]
        self._write(9, 0x80)
        time.sleep_ms(10)
        # QST QMI8658C section 10. At 500 Hz the windows are 40, 80 and 300 ms.
        self._command(struct.pack("<BBHHBB", 20, 0, 40, 150, 0, 1))
        # Alpha 1/16, gamma 1/4, peak 0.8 g squared, quiet 0.4 g squared.
        self._command(struct.pack("<BBHHBB", 8, 32, 800, 400, 0, 2))
        super()._enable()
        self._write(9, 0x81)
        time.sleep_ms(350)
        self._read(0x2F)
        self._read(0x59)
        if self._read(9) != 0x81 or self._read(8) != 1:
            raise OSError("QMI8658 tap detector did not start")

    def tap(self):
        """Consume a hardware single or double Z tap as one action, either polarity."""
        try:
            if not (self._read(0x2F) & 2):
                return False
            event = self._read(0x59)
        except OSError:
            self.failed = True
            raise
        return (event & 0x30) == 0x30 and (event & 3) in (1, 2)

    def wait_tap(self, timeout_ms):
        """Watch the status flag between tilt samples without a timer callback."""
        start = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
            if self.tap():
                return True
            time.sleep_ms(1)
        return False

    def close(self):
        """Disable hardware tap detection and restore the shared registers."""
        try:
            if self._saved_tap is not None:
                self._write(8, 0)
                self._write(9, 0)
                self._write(10, 0)
                for offset, value in enumerate(self._saved_tap):
                    self._write(0x0B + offset, value)
                self._saved_tap = None
        finally:
            super().close()


class FlightTilt(HardwareTilt):
    """Use FIRM Z taps only at the launch and retry prompts."""

    paused = False

    def prepare(self, display):
        """Keep steering active but stop detecting impacts during flight."""
        self._write(9, 0x80)
        self.paused = True
        super().prepare(display)

    def start(self, display):
        """Rearm at touchdown and discard any pending event before retry."""
        if self.paused:
            self._read(0x2F)
            self._read(0x59)
            self._write(9, 0x81)
            self.paused = False
        return super().start(display)
