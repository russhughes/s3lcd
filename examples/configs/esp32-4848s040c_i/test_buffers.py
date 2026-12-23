"""Watch the moving bar for tearing. Compare buffered, direct and tracked drawing."""

from time import ticks_ms, ticks_diff
import s3lcd
import tft_config


def main(double_buffer=True, rotation=0, frames=360, zero_copy=False, dirty_tracking=False):
    display = tft_config.config(
        rotation, double_buffer=double_buffer, zero_copy=zero_copy, dirty_tracking=dirty_tracking
    )
    try:
        display.init()
        # Only untracked direct mode needs separate positions for each buffer.
        previous = [0, 0] if zero_copy and not dirty_tracking else [0]
        for _ in previous:
            display.fill(s3lcd.BLACK)
            display.show()
        travel = display.width() - 64
        start = ticks_ms()
        for i in range(frames):
            x = abs((i * 8) % (2 * travel) - travel)
            index = i % len(previous)
            display.fill_rect(previous[index], 0, 64, display.height(), s3lcd.BLACK)
            display.fill_rect(x, 0, 64, display.height(), s3lcd.CYAN)
            display.show()
            previous[index] = x
        elapsed = ticks_diff(ticks_ms(), start)
        print("double_buffer", double_buffer or zero_copy or dirty_tracking,
              "zero_copy", zero_copy or dirty_tracking, "dirty_tracking", dirty_tracking,
              "FPS", frames * 1000 / elapsed)
    finally:
        tft_config.deinit(display)


if __name__ == "__main__":
    main()
