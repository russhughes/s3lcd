"""Compare buffered scrolling with and without a second drawing surface."""

import gc
from time import ticks_diff, ticks_us

import s3lcd
import tft_config


def main(frames=72):
    display = tft_config.config()
    try:
        display.init()
        width, height = display.width(), display.height()
        print("Buffered RGB565", width, "x", height)
        for name, shift in (("scroll", display.scroll), ("scroll_dma", display.scroll_dma)):
            display.fill(s3lcd.BLACK)
            for x in range(0, width, 32):
                display.fill_rect(x, 0, 12, height, s3lcd.CYAN)
            display.show()
            gc.collect()
            before = gc.mem_free()
            # Exclude the first allocation and DMA setup from the timings.
            shift(-1, 0, s3lcd.BLACK)
            display.show()
            gc.collect()
            extra = before - gc.mem_free()
            shift_us = 0
            start = ticks_us()
            for _ in range(frames):
                t = ticks_us()
                shift(-1, 0, s3lcd.BLACK)
                shift_us += ticks_diff(ticks_us(), t)
                display.show()
            elapsed = ticks_diff(ticks_us(), start)
            print(name, shift_us // frames, "us/shift,", frames * 1_000_000 / elapsed,
                  "FPS including show(),", extra, "extra heap bytes")
    finally:
        tft_config.deinit(display)


if __name__ == "__main__":
    main()
