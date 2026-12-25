"""Draw on the ESP32-S3-BOX. Tap Home to clear and rotate. Ctrl-C exits."""

from time import sleep_ms
import s3lcd
import tft_config
from tft_touch import Touch
import vga1_8x16 as font


def main():
    display = tft_config.config()
    display.init()
    try:
        touch = Touch()
        previous = None
        home = False
        redraw = True
        while True:
            point = touch.read()
            if touch.home and not home:
                touch.rotation = (touch.rotation + 1) % 4
                display.rotation(touch.rotation)
                redraw = True
                point = None
            home = touch.home
            if redraw:
                display.fill(s3lcd.BLACK)
                display.text(font, "Draw here  /  Home rotates", 8, 8, s3lcd.WHITE)
                display.text(font, "Rotation %d" % touch.rotation, 8, 28, s3lcd.YELLOW)
                display.show()
                previous = None
                redraw = False
            if point is not None and point != previous:
                x, y = point
                if previous is not None:
                    display.line(previous[0], previous[1], x, y, s3lcd.CYAN)
                display.fill_circle(x, y, 2, s3lcd.YELLOW)
                display.show()
            previous = point
            sleep_ms(5)
    finally:
        tft_config.deinit(display)


if __name__ == "__main__":
    main()
