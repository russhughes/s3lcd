"""Time full-screen updates with CPU, sequential DMA and combined scrolling."""

import gc
from time import ticks_diff, ticks_us

import s3lcd
import tft_config


def main(frames=72, rotation=None):
    display = tft_config.config(0 if rotation is None else rotation)
    try:
        display.init()
        if rotation is None and display.width() < display.height():
            display.rotation(tft_config.WIDE)
        width, height = display.width(), display.height()
        print("Buffered RGB565", width, "x", height)
        display.fill(s3lcd.CYAN)
        display.show()
        gc.collect()
        start = ticks_us()
        for _ in range(frames):
            display.show()
        elapsed = ticks_diff(ticks_us(), start)
        print("Full-screen show()", frames * 1_000_000 / elapsed, "FPS")

        def pattern():
            display.fill(s3lcd.BLACK)
            for x in range(0, width, 32):
                display.fill_rect(x, 0, 12, height, s3lcd.CYAN)

        for name, shift in (("scroll", display.scroll), ("scroll_dma", display.scroll_dma)):
            pattern()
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

        # Each call shows the current frame and prepares the next one.
        # Warm up first, and present the last shifted frame outside the timer.
        pattern()
        combined = display.show_scroll_dma
        combined(-1, 0, s3lcd.BLACK)
        gc.collect()
        start = ticks_us()
        for _ in range(frames):
            combined(-1, 0, s3lcd.BLACK)
        elapsed = ticks_diff(ticks_us(), start)
        display.show()
        print("show_scroll_dma", frames * 1_000_000 / elapsed, "FPS including show()")
    finally:
        tft_config.deinit(display)


if __name__ == "__main__":
    main()
