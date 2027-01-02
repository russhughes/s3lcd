"""Calibrate the Waveshare 1.54 and 1.69 touch panels in native orientation."""

import os
import time
import vga1_8x16 as font
import tft_config
import tft_touch

TALL_PANEL = tft_config.BOARD == "esp32-s3-touch-lcd-1.69"
FILE = "/ws169_calibration.py" if TALL_PANEL else "/ws154_calibration.py"
HEIGHT = 280 if TALL_PANEL else 240
MID = HEIGHT // 2
BOTTOM = HEIGHT - 30
TARGETS = ((120, MID), (30, 30), (120, 30), (210, 30), (210, MID),
           (210, BOTTOM), (120, BOTTOM), (30, BOTTOM), (30, MID))
CHECKS = ((60, 60), (180, 60), (180, HEIGHT - 60), (60, HEIGHT - 60))
HOLD_MS = 1000
BG = 0x0864
CYAN = 0x3EFF
GOLD = 0xFE45
GREEN = 0x572F


def fit(samples, axis):
    """Fit one axis by least squares, rounding to the driver's integer format.

    Args:
        samples: Pairs of raw and target points.
        axis: Zero for X or one for Y.

    Returns:
        Percentage scale and pixel offset, or None for inconsistent input.
    """
    count = len(samples)
    raw_sum = sum(raw[axis] for raw, target in samples)
    target_sum = sum(target[axis] for raw, target in samples)
    variance = sum(raw[axis] ** 2 for raw, target in samples) - raw_sum ** 2 / count
    if variance <= 0:
        return None
    covariance = sum(raw[axis] * target[axis] for raw, target in samples)
    scale = round(100 * (covariance - raw_sum * target_sum / count) / variance)
    if not 50 <= scale <= 150:
        return None
    return scale, round((target_sum - scale * raw_sum / 100) / count)


def errors(samples, settings):
    """Measure position errors after applying a calibration.

    Args:
        samples: Pairs of raw and target points.
        settings: X scale, X offset, Y scale and Y offset.

    Returns:
        Euclidean distances in pixels.
    """
    distances = []
    for raw, target in samples:
        x, y = tft_touch.calibrate(raw[0], raw[1], settings)
        distances.append(((x - target[0]) ** 2 + (y - target[1]) ** 2) ** 0.5)
    return distances


def save(settings):
    """Replace the calibration only after writing the complete new file.

    Args:
        settings: X scale, X offset, Y scale and Y offset.

    Raises:
        OSError: If writing or renaming the file fails.
    """
    with open(FILE + ".tmp", "w") as output:
        output.write("X_SCALE = %d\nX_OFFSET = %d\nY_SCALE = %d\nY_OFFSET = %d\n" % settings)
    os.rename(FILE + ".tmp", FILE)


def label(display, y, text, color=0xFFFF, background=BG):
    """Center one line of text.

    Args:
        display: Initialized display.
        y: Top row in pixels.
        text: Label to show.
        color: RGB565 text color.
        background: RGB565 background color.
    """
    display.text(font, text, 120 - len(text) * 4, y, color, background)


def tap(display, touch):
    """Wait for a tap or a hold, then require a stable release.

    Args:
        display: Display for the hold progress bar.
        touch: Native touch driver.

    Returns:
        The first raw point for a tap, or None for one step back.
    """
    point = None
    while point is None:
        time.sleep_ms(5)
        point = touch.read_raw()
    start = time.ticks_ms()
    released = 0
    progress = 0
    while released < 4:
        time.sleep_ms(10)
        if touch.read_raw() is None:
            released += 1
            continue
        released = 0
        elapsed = time.ticks_diff(time.ticks_ms(), start)
        # Keep ordinary taps free of extra display transfers.
        if elapsed >= 250 and progress < 240:
            width = min(240, (elapsed - 200) * 240 // (HOLD_MS - 200))
            if width >= progress + 12 or width == 240:
                progress = width
                display.fill_rect(0, HEIGHT - 6, progress, 6, GREEN if progress == 240 else GOLD)
                display.show()
    return None if progress == 240 else point


def collect(display, touch, samples, targets, title, index):
    """Record one point or undo the preceding point across stage boundaries.

    Args:
        display: Initialized display.
        touch: Native touch driver.
        samples: Shared list of raw and target pairs in acquisition order.
        targets: Current stage's target coordinates.
        title: Stage name.
        index: Zero-based target number within the stage.
    """
    x, y = targets[index]
    display.fill(BG)
    top = 30 if y >= MID else MID + 8
    label(display, top, "%s  %d / %d" % (title, index + 1, len(targets)), CYAN)
    label(display, top + 23, "Tap the dot and lift")
    label(display, top + 46, "Hold 1s to go back", GOLD)
    display.circle(x, y, 19, CYAN)
    display.fill_circle(x, y, 5, GOLD)
    display.show()
    point = tap(display, touch)
    if point is None:
        if samples:
            samples.pop()
        return
    samples.append((point, (x, y)))
    display.fill_circle(x, y, 12, GREEN)
    display.show()
    time.sleep_ms(150)


def review(display, touch, current, candidate):
    """Offer large choices that work even without calibration.

    Args:
        display: Initialized display.
        touch: Native touch driver.
        current: Current validation error in pixels.
        candidate: Proposed error or None for an invalid fit.

    Returns:
        Save, Retry, Cancel or Back.
    """
    display.fill(BG)
    if candidate is None:
        label(display, 24, "Inconsistent taps", GOLD)
        label(display, 44, "Try the targets again")
    else:
        label(display, 8, "Mean error in pixels", CYAN)
        label(display, 28, "Current  %.1f" % current)
        label(display, 48, "New      %.1f" % candidate, GREEN if candidate <= current else GOLD)
    label(display, 68, "Hold 1s to go back", CYAN)
    for y, name, color in ((86, "Save", 0x034A), (137, "Retry", 0x1251), (188, "Cancel", 0x4148)):
        if name == "Save" and candidate is None:
            continue
        display.fill_rect(8, y, 224, 46, color)
        label(display, y + 15, name, background=color)
    display.show()
    while True:
        point = tap(display, touch)
        if point is None:
            return "Back"
        _, y = point
        if 86 <= y < 132 and candidate is not None:
            return "Save"
        if 137 <= y < 183:
            return "Retry"
        if y >= 188:
            return "Cancel"


def main():
    """Run calibration in rotation zero and keep the previous file until Save.

    Raises:
        OSError: If the controller or filesystem fails.
    """
    display = tft_config.config(rotation=0)
    try:
        display.init()
        touch = tft_touch.Touch()
        samples = []
        while True:
            if len(samples) < len(TARGETS):
                collect(display, touch, samples, TARGETS, "Calibrate", len(samples))
                continue
            training = samples[:len(TARGETS)]
            horizontal, vertical = fit(training, 0), fit(training, 1)
            current = candidate = None
            if horizontal and vertical:
                settings = horizontal + vertical
                # Reject gross misses before asking for independent check taps.
                if max(errors(training, settings)) <= 32:
                    checks = samples[len(TARGETS):]
                    if len(checks) < len(CHECKS):
                        collect(display, touch, samples, CHECKS, "Verify", len(checks))
                        continue
                    proposed = errors(checks, settings)
                    if max(proposed) <= 32:
                        current = sum(errors(checks, tft_touch.CALIBRATION)) / len(checks)
                        candidate = sum(proposed) / len(checks)
            action = review(display, touch, current, candidate)
            if action == "Back":
                samples.pop()
                continue
            if action == "Retry":
                samples.clear()
                continue
            display.fill(BG)
            if action == "Save":
                save(settings)
                tft_touch.CALIBRATION = settings
                print("Saved", FILE, settings)
                label(display, 108, "Calibration saved", GREEN)
            else:
                label(display, 108, "Settings unchanged")
            display.show()
            return
    finally:
        tft_config.deinit(display)


if __name__ == "__main__":
    main()
