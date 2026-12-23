"""Check all JD9613 rotations, then move the cursor and click to finish."""

from time import sleep_ms
import s3lcd
import tft_config
from tft_buttons import Buttons
import vga1_8x8 as font


def main():
    display = tft_config.config(tft_config.WIDE)
    display.init()
    buttons = Buttons()
    try:
        for rotation in (0, 1, 2, 3):
            display.rotation(rotation)
            w, h = display.width(), display.height()
            print("Rotation", rotation, w, h)
            display.fill(s3lcd.BLACK)
            for i, color in enumerate((s3lcd.RED, s3lcd.GREEN, s3lcd.BLUE, s3lcd.WHITE)):
                x = i * w // 4
                display.fill_rect(x, 20, (i + 1) * w // 4 - x, h - 40, color)
            display.rect(0, 0, w, h, s3lcd.WHITE)
            label = "TOP  ROT %d" % rotation
            display.text(font, label, (w - len(label) * 8) // 2, 6, s3lcd.WHITE)
            display.show()
            sleep_ms(1500)

        display.rotation(tft_config.WIDE)
        w, h = display.width(), display.height()
        x, y = w // 2, h // 2
        buttons.read()
        while True:
            display.fill(s3lcd.BLACK)
            display.text(font, "Roll the ball. Click to finish.", 22, 6, s3lcd.WHITE)
            display.fill_circle(x, y, 5, s3lcd.YELLOW)
            display.show()
            sleep_ms(15)
            dx, dy, pressed = buttons.read()
            if pressed:
                break
            x = max(5, min(w - 6, x + 3 * dx))
            y = max(22, min(h - 6, y + 3 * dy))
    finally:
        buttons.deinit()
        tft_config.deinit(display)


if __name__ == "__main__":
    main()
