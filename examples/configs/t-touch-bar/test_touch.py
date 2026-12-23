"""Draw on both T-Touch Bar LCDs for 30 seconds. Tap to start a new stroke."""

from time import sleep_ms, ticks_diff, ticks_ms
import s3lcd
import tft_config
from tft_touch import Touch
import vga1_8x8 as font


def main():
    rotation = tft_config.WIDE
    touch = Touch(rotation)
    display = tft_config.config(rotation)
    display.init()
    try:
        display.fill(s3lcd.BLACK)
        display.text(font, "Draw on both", 32, 16, s3lcd.WHITE)
        display.text(font, "screens", 212, 16, s3lcd.WHITE)
        display.show()
        start = ticks_ms()
        previous = None
        first = True
        while ticks_diff(ticks_ms(), start) < 30000:
            point = touch.read()
            if point is not None and point != previous:
                x, y = point
                if first:
                    display.fill(s3lcd.BLACK)
                    first = False
                if previous and previous[0] // 160 == x // 160:
                    display.line(previous[0], previous[1], x, y, s3lcd.CYAN)
                display.fill_circle(x, y, 2, s3lcd.YELLOW)
                display.show()
            previous = point
            sleep_ms(10)
    finally:
        tft_config.deinit(display)


if __name__ == "__main__":
    main()
