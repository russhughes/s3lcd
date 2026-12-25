# SPDX-License-Identifier: MIT
"""Test the T-Embed wheel and center switch. Press Ctrl-C to stop."""

import time
import s3lcd as lcd
import tft_config
import tft_rotary
import vga1_8x16 as small
import vga1_16x32 as large


def draw(display, position, steps, pressed, clicks):
    """Show the last turn, cumulative position and debounced button state."""
    display.fill(lcd.BLACK)
    display.text(small, "T-EMBED  /  ROTARY", 12, 8, lcd.CYAN)
    direction = "CW" if steps > 0 else "CCW" if steps < 0 else "TURN"
    display.text(small, direction, 272, 8, lcd.WHITE)
    number = str(position)
    display.text(large, number, (320 - len(number) * 16) // 2, 38, lcd.WHITE)
    for i in range(24):
        color = lcd.CYAN if i == position % 24 else 0x3186
        display.fill_rect(17 + i * 12, 86, 9, 16, color)
    color = lcd.YELLOW if pressed else lcd.WHITE
    display.text(small, "DOWN" if pressed else "UP", 16, 128, color)
    display.text(small, "Presses: %d" % clicks, 152, 128, color)
    display.show()


def main():
    """Poll the wheel frequently and redraw only when input changes."""
    display = tft_config.config(tft_config.WIDE)
    display.init()
    try:
        wheel = tft_rotary.Rotary()
        try:
            position = clicks = direction = 0
            previous = False
            draw(display, 0, 0, False, 0)
            while True:
                steps, pressed = wheel.read()
                if steps or pressed != previous:
                    position += steps
                    if pressed and not previous:
                        clicks += 1
                    previous = pressed
                    direction = steps or direction
                    draw(display, position, direction, pressed, clicks)
                    print("Position", position, "delta", steps, "button", pressed)
                time.sleep_ms(5)
        finally:
            wheel.deinit()
    finally:
        tft_config.deinit(display)


try:
    main()
except KeyboardInterrupt:
    pass
