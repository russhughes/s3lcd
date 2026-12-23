"""Check both GC9D01N panels and leave a labeled landscape pattern on screen."""

import s3lcd
import tft_config
import vga1_8x8 as small
import vga1_bold_16x32 as large
from time import sleep_ms


def pattern(d, rotation):
    d.rotation(rotation)
    w, h = d.width(), d.height()
    print("Rotation", rotation, w, h)
    d.fill(s3lcd.BLACK)
    for i, color in enumerate((s3lcd.RED, s3lcd.GREEN, s3lcd.BLUE, s3lcd.WHITE)):
        x = i*w//4
        d.fill_rect(x, 0, (i+1)*w//4-x, h, color)
    font = large if w > h else small
    for i in range(2):
        if w > h:
            x, y, pw, ph = i*160, 0, 160, 40
        else:
            x, y, pw, ph = 0, i*160, 40, 160
        d.rect(x+2, y+2, pw-4, ph-4, s3lcd.YELLOW)
        label = "%s R%d" % ("AB"[i], rotation)
        d.text(font, label, x+(pw-len(label)*font.WIDTH)//2, y+(ph-font.HEIGHT)//2,
               s3lcd.WHITE, s3lcd.BLACK)
    d.show()


def main():
    display = tft_config.config(tft_config.WIDE)
    try:
        display.init()
        for r in (0, 1, 2, 3, 1):
            pattern(display, r)
            sleep_ms(2000)
    finally:
        tft_config.deinit(display)


if __name__ == "__main__":
    main()
