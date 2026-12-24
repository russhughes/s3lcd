"""Mini Mahjong with tilt navigation on the round Waveshare 240 x 240 LCD."""

import time
import vga1_8x16 as font
import compact
from game import NAMES
from screen import GROUND

GOLD = 0xFED0
IVORY = 0xFFDC
JADE = 0x0965
DWELL_MS = 180
REPEAT_DELAY = 700
REPEAT_MS = 380
MENU_DELAY_MS = 1000
MENU_REPEAT_MS = 650
LEVEL_MS = 2000
TAP_GUARD_MS = 450
DIRECTIONS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


def direction_for(roll, pitch, previous):
    """Favor the stronger tilt and keep diagonal movements on one axis."""
    horizontal = abs(roll)
    vertical = abs(pitch)
    if previous in ("left", "right") and horizontal > 7 and vertical < horizontal + 4:
        return "right" if roll > 0 else "left"
    if previous in ("up", "down") and vertical > 7 and horizontal < vertical + 4:
        return "up" if pitch > 0 else "down"
    if max(horizontal, vertical) < 12:
        return None
    if horizontal >= vertical:
        return "right" if roll > 0 else "left"
    return "up" if pitch > 0 else "down"


class RoundBoard(compact.Compact):
    """Reuse the compact cursor, rules and saves with a separate menu."""

    def focus(self, index=None):
        """Allow navigation across fully exposed tops, even with both sides blocked."""
        super().focus(index)
        g = self.game
        self.exposed = [i for i, above in enumerate(g.board.above)
                        if g.mask & (1 << i) and not g.mask & above]

    def neighbor(self, horizontal, vertical):
        """Find the nearest exposed tile in a 90-degree cone, then farther off axis."""
        positions = self.game.board.positions
        x, y = self.layout.origin(positions[self.cursor])
        best = None
        for index in self.exposed:
            tx, ty = self.layout.origin(positions[index])
            dx, dy = tx - x, ty - y
            forward = dx * horizontal + dy * vertical
            if forward <= 0:
                continue
            side = abs(dx * vertical - dy * horizontal)
            rank = (side > forward, dx*dx + dy*dy, side, index)
            if best is None or rank < best:
                best = rank
        return best[-1] if best else self.cursor

    def action(self, key):
        """Use spatial movement on the board and sequential movement in menus."""
        if (key == "select" and self.menu is None and self.cursor is not None
                and self.cursor not in self.free):
            # Reveal a blocked tile only when the player tries it.
            x, y = self.layout.origin(self.game.board.positions[self.cursor])
            for i in range(3):
                self.d.rect(x+i, y+i, self.layout.w-2*i, self.layout.h-2*i, 0xF800)
            self.d.show()
            time.sleep_ms(180)
            self.visible = True
            self.draw_tile(self.cursor)
            self.d.show()
            return
        if key not in DIRECTIONS:
            return super().action(key)
        horizontal, vertical = DIRECTIONS[key]
        if self.menu is not None:
            # Stop at either end instead of jumping to the opposite end.
            size = 2 if self.pending else len(compact.MENU)
            target = self.menu + (horizontal or vertical)
            if 0 <= target < size:
                self.menu = target
                self.paint()
            return
        if self.cursor is not None:
            target = self.neighbor(horizontal, vertical)
            if target != self.cursor:
                self.cursor = target
                self.paint()

    def draw_tile(self, i):
        """Subdue surrounding faces while keeping selections and hints bright."""
        super().draw_tile(i)
        if i != self.cursor and i != self.game.selected and i not in self.game.hint:
            x, y = self.layout.origin(self.game.board.positions[i])
            self.d.fill_rect(x, y, self.layout.w, self.layout.h, 0, 54)

    def draw_cursor(self, x, y):
        """Pulse a translucent cyan highlight over a freshly drawn tile face."""
        w, h = self.layout.w, self.layout.h
        marked = self.cursor == self.game.selected or self.cursor in self.game.hint
        alpha = 100 if self.visible else 40
        if not marked:
            self.d.fill_rect(x, y, w, h, 0x07FF, alpha)
        self.d.rect(x, y, w, h, 0x0126)
        self.d.rect(x+1, y+1, w-2, h-2, 0x07FF)
        self.d.rect(x+2, y+2, w-4, h-4, 0xFFFF if self.visible else 0x07FF)

    def line(self, y, text, color=IVORY, bg=GROUND):
        """Center a line on the circular face."""
        x = (self.d.width() - len(text) * font.WIDTH) // 2
        self.d.text(font, text, x, y, color, bg)

    def options(self):
        """Show only actions that can be chosen in the current menu."""
        if self.pending:
            self.line(62, self.pending + "?", GOLD)
            choices = ("Cancel", "Confirm")
            top = 104
        else:
            self.line(19, "MAHJONG", GOLD)
            choices = compact.MENU
            top = 47
        for index, name in enumerate(choices):
            y = top + 25 * index
            if name == "Shade":
                name += " ON" if self.shaded else " OFF"
            if self.menu == index:
                self.d.fill_rect(65, y - 3, 110, 22, GOLD)
                self.line(y, name, JADE, GOLD)
            else:
                self.line(y, name)
        self.line(201, "Tap to choose", GOLD)

    def paint(self):
        """Fit the full six-by-four base and raised tiles inside the rim."""
        g = self.game
        if self.saves:
            self.saves.save(g, self.shaded)
        self.d.fill(GROUND)
        self.visible = True
        if self.menu is not None:
            self.options()
        elif not g.mask:
            self.line(60, NAMES[g.index], GOLD)
            self.line(103, "BOARD CLEARED!", 0x07FF)
            self.line(151, "Tap for menu")
        else:
            self.line(21, NAMES[g.index], GOLD)
            for i in range(len(g.board.positions)):
                if g.mask & (1 << i):
                    self.draw_tile(i)
            status = g.status()
            if status == "pairs left":
                left = len(g.solution) - len(g.history)
                status = "%d pair%s left" % (left, "" if left == 1 else "s")
            self.line(201, status, GOLD)
        self.d.show()


def calibrate(screen, tilt):
    """Measure a comfortable resting position without changing the deal or menu."""
    screen.d.fill(GROUND)
    screen.line(108, "Hold still", GOLD)
    screen.d.show()
    time.sleep_ms(400)
    tilt.prepare(screen.d)
    screen.paint()


def boot_action(screen, tilt):
    """Choose the action on release so a long hold never opens the menu."""
    start = time.ticks_ms()
    prompt = None
    while not tilt.button.value():
        elapsed = time.ticks_diff(time.ticks_ms(), start)
        if elapsed >= LEVEL_MS and prompt != "level":
            prompt = "level"
            screen.d.fill(GROUND)
            screen.line(91, "Release BOOT", GOLD)
            screen.line(119, "to set level")
            screen.d.show()
        elif elapsed >= compact.HOLD_MS and prompt is None:
            prompt = "menu"
            screen.d.fill(GROUND)
            screen.line(91, "Release for menu", GOLD)
            screen.line(119, "Hold to set level")
            screen.d.show()
        time.sleep_ms(20)
    tilt.tap()  # Discard a jolt caused by pressing the switch.
    if prompt == "level":
        calibrate(screen, tilt)
        return None
    if prompt == "menu":
        return "menu"
    return "select" if time.ticks_diff(time.ticks_ms(), start) >= 20 else None


def actions(tilt, screen):
    """Use slower repeats for the vertical menu than for the tile grid."""
    direction = candidate = None
    now = time.ticks_ms()
    blink = repeat = since = now
    guard = time.ticks_add(now, TAP_GUARD_MS)
    while True:
        tapped = tilt.wait_tap(20)
        now = time.ticks_ms()
        key = None
        if not tilt.button.value():
            key = boot_action(screen, tilt)
            now = time.ticks_ms()
            guard = time.ticks_add(now, TAP_GUARD_MS)
            direction = candidate = None
        elif tapped and time.ticks_diff(now, guard) >= 0:
            key = "select"
            guard = time.ticks_add(now, TAP_GUARD_MS)
            direction = candidate = None
        elif time.ticks_diff(now, guard) >= 0:
            tilt.sample(None)
            # Vertical menus use the board's pitch direction and ignore roll.
            roll = 0 if screen.menu is not None else -tilt.roll
            step = direction_for(roll, -tilt.pitch, direction)
            # Stop immediately, but require a steady tilt to start or turn.
            if step != candidate:
                candidate, since = step, now
            if step and time.ticks_diff(now, since) < DWELL_MS:
                step = None
            in_menu = screen.menu is not None
            if step != direction:
                direction = step
                if step:
                    key = step
                    delay = MENU_DELAY_MS if in_menu else REPEAT_DELAY
                    repeat = time.ticks_add(now, delay)
            elif step and time.ticks_diff(now, repeat) >= 0:
                key = step
                interval = MENU_REPEAT_MS if in_menu else REPEAT_MS
                repeat = time.ticks_add(now, interval)
        if key is not None:
            blink = now
            yield key
        elif time.ticks_diff(now, blink) >= compact.BLINK_MS:
            blink = now
            yield "blink"


def run(display, assets, saves, autoplay, trace, buttons):
    """Calibrate at launch and restore the QMI8658 on exit."""
    screen = RoundBoard(display, assets, saves)
    if autoplay:
        screen.paint()
        return compact.demo(screen)
    from tft_buttons import Buttons
    from tft_tilt import HardwareTilt
    tilt = HardwareTilt((buttons or Buttons()).button)
    try:
        display.fill(GROUND)
        screen.line(46, "MINI MAHJONG", GOLD)
        screen.line(87, "Tilt in 4 directions")
        screen.line(108, "Tap to select")
        screen.line(129, "BOOT 0.7s: menu")
        screen.line(149, "BOOT 2s: level")
        screen.line(181, "Tap to start", GOLD)
        display.show()
        while not tilt.start(display):
            time.sleep_ms(1)
        while tilt.start(display):
            time.sleep_ms(15)
        calibrate(screen, tilt)
        for key in actions(tilt, screen):
            if trace and key != "blink":
                print("Tilt", key)
            screen.action(key)
    finally:
        tilt.close()
