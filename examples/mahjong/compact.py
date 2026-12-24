"""Mini Mahjong for landscape displays with two buttons or a rotary encoder."""
import time
from game import Game, LAYOUTS
from layouts import for_display
from screen import GROUND, CONFIRM_ACTIONS

MENU = ("Resume", "Undo", "Hint", "Shade", "Restart", "New Deal")
HOLD_MS = 700
BLINK_MS = 450
KEYS = ("", "left", "right", "select")


def actions(buttons):
    """Debounce the two pins together. Consume both releases after a chord."""
    last = stable = gesture = 0
    changed = both_since = phase_start = time.ticks_ms()
    held = False
    while True:
        now = time.ticks_ms()
        raw = (not buttons.left.value()) | ((not buttons.right.value()) << 1)
        if raw != last:
            last, changed = raw, now
        elif raw != stable and time.ticks_diff(now, changed) >= 25:
            stable = raw
            if not stable:
                if not held:
                    yield KEYS[gesture]
                    phase_start = time.ticks_ms()
                gesture, held = 0, False
            elif stable == 3:
                both_since = now
                gesture = 3
            elif gesture != 3:
                # Switching directions without a simultaneous press isn't a chord.
                if gesture:
                    yield KEYS[gesture]
                    phase_start = time.ticks_ms()
                gesture = stable
        if raw == stable == 3 and not held and time.ticks_diff(now, both_since) >= HOLD_MS:
            held = True
            yield "menu"
            phase_start = time.ticks_ms()
        elif not (raw or stable) and time.ticks_diff(time.ticks_ms(), phase_start) >= BLINK_MS:
            yield "blink"
            phase_start = time.ticks_ms()
        time.sleep_ms(8)


def rotary_actions(wheel):
    """Yield signed movement, select on release, or toggle the menu on hold.

    Ignore turns while pressing the switch to avoid moving off the intended
    tile. A hold consumes the release, including on confirmation screens.
    """
    start = None
    held = False
    phase_start = time.ticks_ms()
    while True:
        steps, pressed = wheel.read()
        now = time.ticks_ms()
        if pressed:
            if start is None:
                start = now
            elif not held and time.ticks_diff(now, start) >= HOLD_MS:
                held = True
                yield "menu"
        elif start is not None:
            if not held:
                yield "select"
            start, held = None, False
            phase_start = time.ticks_ms()
        elif steps:
            yield steps
            phase_start = time.ticks_ms()
        elif time.ticks_diff(now, phase_start) >= BLINK_MS:
            yield "blink"
            phase_start = time.ticks_ms()
        time.sleep_ms(5)


class CursorBoard:
    """Shared tile focus, selection, menu commands and save state."""

    def __init__(self, display, assets, saves=None):
        self.layout = for_display(display)
        self.d, self.assets, self.saves = display, assets, saves
        saved = saves.load() if saves else None
        self.game, self.shaded = saved or (Game(), False)
        self.menu = self.pending = None
        self.cursor = None
        self.visible = True
        self.focus()

    def focus(self, index=None):
        g = self.game
        # Visit playable tiles in visual order, including the raised layers.
        self.free = sorted(g.board.available(g.mask),
                           key=lambda i: (g.board.positions[i][1], g.board.positions[i][0]))
        if index in self.free:
            self.cursor = index
        else:
            self.cursor = self.free[0] if self.free else None

    def neighbor(self, indices, horizontal, vertical):
        """Find the nearest candidate in a 90-degree cone, then farther off axis."""
        positions = self.game.board.positions
        x, y = self.layout.origin(positions[self.cursor])
        best = None
        for index in indices:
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
        g = self.game
        if key == "blink":
            if self.menu is None and self.cursor is not None:
                # No higher tile covers the focused tile.
                self.visible = not self.visible
                self.draw_tile(self.cursor)
                self.d.show()
            return
        if key == "menu":
            self.menu = 0 if self.menu is None else None
            self.pending = None
        elif isinstance(key, int) or key in ("left", "right"):
            # Apply a fast turn in one redraw, even when several clicks arrived.
            step = key if isinstance(key, int) else (1 if key == "right" else -1)
            if self.menu is not None:
                size = 2 if self.pending else len(MENU)
                self.menu = (self.menu + step) % size
            elif self.free:
                self.cursor = self.free[(self.free.index(self.cursor) + step) % len(self.free)]
        elif key == "select":
            if self.menu is not None:
                self.choose()
            elif self.cursor is None:
                self.menu = MENU.index("New Deal")
            else:
                g.tap(self.cursor)
                if not g.mask or not g.board.free(g.mask, self.cursor):
                    self.focus()
        self.paint()

    def choose(self):
        if self.pending:
            name = self.pending if self.menu else "Resume"
            self.pending = None
        else:
            name = MENU[self.menu]
            if name in CONFIRM_ACTIONS:
                self.pending, self.menu = name, 0
                return
        self.menu = None
        if name == "Shade":
            self.shaded = not self.shaded
        elif name != "Resume":
            self.game.control(name)
            self.focus(self.game.hint[0] if self.game.hint else None)

    def blit(self, name, x, y):
        pixels, w, h = self.assets[name]
        self.d.blit_buffer(pixels, x, y, w, h)


class Compact(CursorBoard):
    """Keep physical buttons separate from cursor movement and game rules."""
    def __init__(self, display, assets, saves=None, rotary=False):
        self.rotary = rotary
        super().__init__(display, assets, saves)
        if self.layout.button_menu is None:
            raise ValueError("This layout requires touch controls")
        self.side, self.height = self.layout.button_menu

    def scale(self, n):
        return (n*self.height + 85)//170

    def sidebar(self):
        g = self.game
        if self.pending:
            self.blit("ask" + self.pending, self.side, 0)
            self.d.rect(self.side + self.scale(3), self.scale(82 + 34*self.menu),
                        self.scale(71), self.scale(30), 0xFF08)
        elif self.menu is not None:
            self.blit("menu", self.side, 0)
            self.d.rect(self.side + self.scale(3), self.scale(5 + 27*self.menu),
                        self.scale(71), self.scale(25), 0xFF08)
        else:
            self.blit("name%d" % g.index, self.side, 0)
            status = g.status()
            count = str(len(g.solution) - len(g.history)) if status == "pairs left" else status
            self.blit(count, self.side, self.scale(47))
            if self.rotary:
                import vga1_8x16 as font
                for row, label in enumerate(("Turn:move", "Tap:pick", "Hold:menu")):
                    x = (self.layout.x - len(label) * font.WIDTH) // 2
                    self.d.text(font, label, x, 110 + row * 19, 0xFFFF, GROUND)
            else:
                self.blit("help", self.side, self.scale(106))

    def paint(self):
        g, d = self.game, self.d
        if self.saves:
            self.saves.save(g, self.shaded)
        d.fill(GROUND)
        self.sidebar()
        if not g.mask:
            self.blit("win", self.layout.x, self.layout.y)
            if self.rotary:
                self.blit("rotaryPrompt", self.layout.x + 5, self.layout.y + 136)
        self.visible = True
        for i in range(len(g.board.positions)):
            if g.mask & (1 << i):
                self.draw_tile(i)
        d.show()

    def draw_tile(self, i):
        g, d = self.game, self.d
        pos = g.board.positions[i]
        layer = pos[2]
        x, y = self.layout.origin(pos)
        style = 3 if self.shaded and not layer else layer
        if i == g.selected:
            style = 5
        elif i in g.hint:
            style = 6
        self.blit("tile%d%d" % (style, g.faces[i]), x, y)
        if self.menu is None and i == self.cursor:
            self.draw_cursor(x, y)

    def draw_cursor(self, x, y):
        """Blink a black outline without obscuring the symbol."""
        if self.visible:
            w, h = self.layout.w, self.layout.h
            for inset in range(self.layout.dx // 12):
                self.d.rect(x + inset, y + inset, w - 2*inset, h - 2*inset, 0x0000)


def demo(screen):
    """Play all six deals using the same actions as the buttons."""
    def select_tile(i):
        assert i in screen.free
        # Integer steps scan the free list even on spatial cursor layouts.
        while screen.cursor != i:
            screen.action(1)
        screen.action("select")

    def command(name):
        screen.action("menu")
        for _ in range(MENU.index(name)):
            screen.action("right")
        screen.action("select")
        if name in CONFIRM_ACTIONS:
            screen.action("right")
            screen.action("select")

    g = screen.game
    for index in range(len(LAYOUTS)):
        if index:
            command("New Deal")
        assert g.index == index
        command("Shade")
        command("Hint")
        assert g.hint and screen.cursor == g.hint[0]
        command("Restart")
        for step, (a, b) in enumerate(g.solution):
            select_tile(a)
            select_tile(b)
            if not step:
                command("Undo")
                assert not g.history
                select_tile(a)
                select_tile(b)
        assert not g.mask
        print("Layout", index+1, "cleared")
        time.sleep_ms(500)
