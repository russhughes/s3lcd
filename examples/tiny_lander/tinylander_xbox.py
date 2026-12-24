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
    display.text(font, text, (display.width() - len(text)*8)//2,
                 display.height()//2 - 4, 0xFFFF)
    display.show()


class Xbox:
    """Keep one persistent BLE session through demo, retries and disconnects."""

    action = "A"

    def __init__(self):
        self.pad = s3pad.Gamepad(persist=True)

    def poll(self, display):
        """Pause until a connection and neutral input are available."""
        pad = self.pad
        if pad.poll():
            return
        while True:
            if not pad.connected:
                try:
                    if pad.remembered:
                        message(display, "Power on Xbox")
                        pad.connect()
                    else:
                        message(display, "Hold Xbox Pair")
                        pad.pair()
                except (OSError, RuntimeError, ValueError) as error:
                    print("Xbox connection failed:", error)
                    message(display, "Retry in 3s")
                    time.sleep_ms(3000)
                    continue
            message(display, "Release controls")
            while pad.connected:
                if pad.poll():
                    return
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
