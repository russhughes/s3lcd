"""Show primary colors, edge markers and a touch target on the T-RGB."""

import time
import s3lcd
import tft_config
import tft_touch
import vga1_bold_16x32 as font


def rings(t):
    """Draw fixed references for spotting horizontal shifts."""
    for radius in (200, 220, 235):
        t.circle(240, 240, radius, s3lcd.WHITE)


def main():
    """Drag a finger across the screen to check touch alignment."""
    t = tft_config.config(dirty_tracking=True)
    t.init()
    try:
        touch = tft_touch.Touch()
        t.fill(s3lcd.BLACK)
        rings(t)
        for y, label in ((52, "TOP"), (106, "H583"), (318, "TOUCH"), (378, "BOTTOM")):
            t.text(font, label, 240 - 8 * len(label), y, s3lcd.WHITE)
        for x, label, color in ((102, "RED", s3lcd.RED), (240, "GREEN", s3lcd.GREEN),
                                (378, "BLUE", s3lcd.BLUE)):
            t.fill_rect(x - 64, 175, 128, 120, color)
            t.text(font, label, x - 8 * len(label), 219, s3lcd.WHITE, s3lcd.BLACK)
        t.show()
        last = None
        while True:
            point = touch.read()
            if not point or point == last:
                time.sleep_ms(2)
                continue
            if last is None:
                # Switch to a black tracking surface after the color check.
                t.fill(s3lcd.BLACK)
                rings(t)
            else:
                x, y = last
                t.fill_circle(x, y, 9, s3lcd.BLACK)
                if (x - 240)**2 + (y - 240)**2 >= 190**2:
                    rings(t)
            t.fill_circle(point[0], point[1], 9, s3lcd.YELLOW)
            t.show()
            last = point
    finally:
        tft_config.deinit(t)


main()
