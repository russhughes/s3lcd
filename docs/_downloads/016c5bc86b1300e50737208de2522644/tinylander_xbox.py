# Copyright (c) 2026 Russ Hughes
# SPDX-License-Identifier: MIT

"""Start TinyLander with Xbox controls. Press A to launch and B to burn."""

import time
import s3pad
import tinylander_core
import vga1_8x8 as font


def message(display, text):
    """Show pairing instructions centered on rectangular or round panels."""
    display.fill(0)
    display.text(font, text, (display.width() - len(text)*font.WIDTH)//2,
                 display.height()//2 - 4, 0xFFFF)
    display.show()


class Xbox:
    """Keep one persistent BLE session through demo, retries and disconnects."""

    action = "A"

    def __init__(self):
        self.pad = s3pad.Gamepad()

    def poll(self, display):
        """Pause until a connection and neutral input are available."""
        pad = self.pad
        state = None
        while not pad.poll():
            if state != pad.state:
                state = pad.state
                if state == "failed":
                    raise RuntimeError(pad.error)
                if state == "retry":
                    print("GamePad connection failed:", pad.error)
                    message(display, "Retry in 3s")
                elif state == "connecting":
                    message(display, "Power on GamePad")
                elif state == "pairing":
                    message(display, "Hold Pair button")
                else:
                    message(display, "Release controls")
            time.sleep_ms(10)

    def active(self, bit):
        """Include taps that ended between two polls."""
        return self.pad.held(bit) or self.pad.pressed(bit)

    def start(self, display):
        """Use only A to start or retry, including short taps."""
        self.poll(display)
        return self.active(s3pad.A)

    def prepare(self, display):
        """The gamepad has already passed its neutral check."""

    def wait_animation(self, ms):
        """Service BLE during countdown and crash frames without advancing play.

        Args:
            ms: Animation delay in milliseconds.
        """
        start = time.ticks_ms()
        remaining = ms
        while remaining > 0:
            time.sleep_ms(min(20, remaining))
            self.pad.poll()
            remaining = ms - time.ticks_diff(time.ticks_ms(), start)

    def sample(self, display):
        """Read both steering directions and thrust from the same frame."""
        self.poll(display)
        return self.active(s3pad.LEFT), self.active(s3pad.RIGHT), self.active(s3pad.B)

    def close(self):
        """Release BLE while retaining the saved controller."""
        self.pad.close()


def main():
    """Run the Xbox game without initializing local controls."""
    tinylander_core.main(controller=Xbox())


try:
    main()
except KeyboardInterrupt:
    pass
