"""Run with mpremote run test_display.py. Touch to draw, Ctrl-C to stop."""

from time import sleep_ms
import s3lcd
import tft_config
from gt911 import GT911


def main(rotation=0):
    tft = tft_config.config(rotation)
    try:
        tft.init()
        for index, color in enumerate((s3lcd.RED, s3lcd.GREEN, s3lcd.BLUE)):
            tft.fill_rect(160 * index, 0, 160, 480, color)
        tft.rect(0, 0, 480, 480, s3lcd.WHITE)
        tft.fill_circle(24, 24, 12, s3lcd.WHITE)
        tft.show()
        print("Red, green, blue from left to right. White dot at top left.")
        touch = GT911(rotation)
        print("Touch to draw. Press Ctrl-C to stop.")
        last = None
        while True:
            point = touch.read()
            if point and point != last:
                x, y = point
                tft.fill_circle(x, y, 6, s3lcd.WHITE)
                tft.show()
                print(x, y)
            last = point
            sleep_ms(20)
    finally:
        tft_config.deinit(tft)


if __name__ == "__main__":
    main()
