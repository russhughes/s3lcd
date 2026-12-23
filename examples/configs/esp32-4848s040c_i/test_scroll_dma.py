"""Scroll a live graph from the displayed RGB frame and report updates per second."""

from math import sin
from time import ticks_diff, ticks_us

import s3lcd
import tft_config


def main(frames=720):
    display = tft_config.config(zero_copy=True)
    try:
        display.init()
        width, height = display.width(), display.height()
        middle = height // 2
        amplitude = height * 3 // 8
        background = 0x0864
        grid = 0x21EA
        display.fill(background)
        display.show()  # Establish the first source frame.

        step = 2
        x = width - step
        previous = middle
        start = ticks_us()
        for i in range(frames):
            # Start with the previous frame, then draw only the new right edge.
            display.scroll_dma(-step, 0, background)
            if i % 32 == 0:
                display.vline(x, 0, height, grid)
            for row in range(middle % 64, height, 64):
                display.hline(x, row, step, grid)
            y = middle + int(amplitude * sin(i * 0.053) * sin(i * 0.013))
            for offset in (-1, 0, 1):
                display.line(x - 1, previous + offset, width - 1, y + offset, s3lcd.CYAN)
            previous = y
            display.show()
        elapsed = ticks_diff(ticks_us(), start)
        print("scroll_dma FPS", frames * 1_000_000 / elapsed)
    finally:
        tft_config.deinit(display)


if __name__ == "__main__":
    main()
