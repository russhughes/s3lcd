"""Mini Mahjong for s3lcd touchscreens, buttons, rotary and tilt controls."""
import sys
import time
import deflate
import tft_config

ROOT = "/mahjong"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from game import LAYOUTS
from saves import Saves
from layouts import for_display
from screen import Screen


def load_assets(filename='ui.bin'):
    """Decode the artwork once into PSRAM. Each sprite is little-endian RGB565."""
    assets = {}
    with open(ROOT + "/" + filename, "rb") as source:
        with deflate.DeflateIO(source, deflate.ZLIB) as data:
            if data.read(4) != b"MJ01":
                raise ValueError("Expected the s3lcd Mahjong ui.bin")
            while True:
                length = data.read(1)
                if not length:
                    break
                name = data.read(length[0]).decode()
                w = int.from_bytes(data.read(2), "little")
                h = int.from_bytes(data.read(2), "little")
                if not (0 < w <= 480 and 0 < h <= 480):
                    raise ValueError("Invalid sprite dimensions")
                pixels = data.read(w*h*2)
                if len(pixels) != w*h*2:
                    raise ValueError("Incomplete sprite: " + name)
                assets[name] = pixels, w, h
    return assets


def taps(touch, home_target=None, on_press=False):
    """Produce one action per contact.

    Args:
        touch: Touch input in display coordinates.
        home_target: Optional rectangle activated by the BOX home button.
        on_press: Use the first sample immediately instead of filtering drags.

    Yields:
        A pair of display coordinates for each action.
    """
    start = None
    home = False
    while True:
        point = touch.read()
        if home_target and touch.home and not home:
            x, y, w, h = home_target
            yield x + w//2, y + h//2
        home = home_target and touch.home
        if point is None:
            if start and not moved and not on_press:
                yield start
            start = None
        elif start is None:
            start = point
            moved = False
            if on_press:
                yield point
        elif abs(point[0] - start[0]) > 20 or abs(point[1] - start[1]) > 20:
            moved = True
        time.sleep_ms(5 if on_press else 15)


def demo(screen):
    """Solve every layout through the normal hit tests without writing saves."""
    def press(rect):
        x, y, w, h = rect
        screen.tap(x + w//2, y + h//2)

    def tile(i):
        x, y = layout.origin(g.board.positions[i])
        screen.tap(x + layout.w//2, y + layout.h//2)

    g = screen.game
    layout = screen.layout
    restart = layout.button_rect("Restart")
    new_deal = layout.button_rect("New Deal")
    for index in range(len(LAYOUTS)):
        if index:
            press(new_deal)
            press(restart)
        assert g.index == index
        press(layout.toggle)
        press(layout.toggle)
        for step, pair in enumerate(g.solution):
            for i in pair:
                tile(i)
            if step == 0:
                press(layout.button_rect("Undo"))
                assert not g.history
                press(layout.button_rect("Hint"))
                assert g.hint
                press(restart)
                press(new_deal)
                assert not g.hint
                for i in pair:
                    tile(i)
        assert not g.mask
        print("Layout", index + 1, "cleared")
        time.sleep_ms(500)


def run(autoplay=False, trace=False, buttons=None, xbox=False):
    """Play with board controls, an optional button override or an Xbox pad."""
    board = getattr(tft_config, "BOARD", "")
    # Older Guition configs lack BOARD. Both RGB panels use native rotation.
    guition = board in ("", "esp32-4848s040c_i") and buttons is None
    if not guition and board != "t-rgb":
        rotation = tft_config.WIDE
        d = tft_config.config(rotation=rotation)
    else:
        rotation = 0
        d = tft_config.config(rotation=rotation, dirty_tracking=True)
    try:
        d.init()
        layout = for_display(d)
        assets = load_assets(layout.archive)
        saves = None if autoplay else Saves(ROOT)
        if xbox and not autoplay:
            import xbox_controls
            return xbox_controls.run(d, assets, saves, trace)
        if layout.button_menu is not None:
            import compact
            if layout.round_panel:
                import round_board
                return round_board.run(d, assets, saves, autoplay, trace, buttons)
            rotary = board == "t-embed" and buttons is None
            screen = compact.Compact(d, assets, saves, rotary=rotary)
            screen.paint()
            if autoplay:
                return compact.demo(screen)
            wheel = None
            try:
                if rotary:
                    from tft_rotary import Rotary
                    wheel = Rotary()
                    events = compact.rotary_actions(wheel)
                else:
                    if buttons is None:
                        from tft_buttons import Buttons
                        buttons = Buttons()
                    events = compact.actions(buttons)
                for key in events:
                    if trace and key != "blink":
                        print("Wheel" if rotary else "Button", key)
                    screen.action(key)
            finally:
                if wheel is not None:
                    wheel.deinit()
        else:
            screen = Screen(d, assets, saves=saves)
            screen.paint()
            if autoplay:
                return demo(screen)
            from tft_touch import Touch
            home_target = layout.toggle if board == "esp32-s3-box" else None
            # Small tiles make finger drift during release especially noticeable.
            on_press = board in ("esp32-s3-touch-lcd-1.54", "esp32-s3-touch-lcd-1.69")
            for x, y in taps(Touch(rotation=rotation), home_target, on_press):
                start = time.ticks_ms()
                changed = screen.tap(x, y)
                if trace:
                    print("Tap", x, y, "changed", changed,
                          "ms", time.ticks_diff(time.ticks_ms(), start))
    finally:
        tft_config.deinit(d)


if __name__ == "__main__":
    run()
