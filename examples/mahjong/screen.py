"""Touch board, drawn back to front and hit-tested front to back."""
from game import Game
from layouts import BUTTONS, for_display

GROUND = 0x11E7
CONFIRM_ACTIONS = BUTTONS[2:]


def inside(rect, x, y):
    left, top, w, h = rect
    return left <= x < left + w and top <= y < top + h


class Screen:
    def __init__(self, display, assets, index=0, saves=None):
        self.layout = for_display(display)
        if self.layout.touch_buttons is None:
            raise ValueError("This layout requires button controls")
        self.d = display
        self.assets = assets
        self.saves = saves
        saved = saves.load() if saves else None
        self.game, self.shaded = saved or (Game(index), False)
        self.pending = None
        self.previous = None

    def blit(self, name, x, y):
        pixels, w, h = self.assets[name]
        self.d.blit_buffer(pixels, x, y, w, h)

    def hit(self, x, y):
        """Blocked tiles intercept touches too. Game.tap checks legality."""
        g = self.game
        for i in range(len(g.faces) - 1, -1, -1):
            if g.mask & (1 << i):
                u, v = self.layout.origin(g.board.positions[i])
                if u <= x < u + self.layout.w and v <= y < v + self.layout.h:
                    return i
        return None

    def tap(self, x, y):
        button = None
        for name in BUTTONS:
            if inside(self.layout.button_rect(name), x, y):
                button = name
                break
        if self.pending:
            # Confirm on the opposite button so a double tap only cancels.
            if button in CONFIRM_ACTIONS and button != self.pending:
                self.game.control(self.pending)
            self.pending = None
        elif button in CONFIRM_ACTIONS:
            self.pending = button
        elif button:
            self.game.control(button)
        elif inside(self.layout.toggle, x, y):
            self.shaded = not self.shaded
        else:
            i = self.hit(x, y)
            if i is None:
                return False
            self.game.tap(i)
        return self.paint()

    def tile(self, i):
        g = self.game
        pos = g.board.positions[i]
        x, y = self.layout.origin(pos)
        style = 3 if self.shaded and not pos[2] else pos[2]
        self.blit("tile%d%d" % (style, g.faces[i]), x, y)
        if i == g.selected or i in g.hint:
            # Leave the symbol visible. Gold marks selection, aqua marks hints.
            color = 0xFC20 if i == g.selected else 0x05F8
            for inset in range(*self.layout.highlight):
                self.d.rect(x + inset, y + inset, self.layout.w - 2*inset, self.layout.h - 2*inset, color)

    def paint(self):
        """Present a single frame per change. A selection only affects free tiles."""
        g = self.game
        layout = self.layout
        highlight = (g.selected,) if g.selected is not None else g.hint
        board = (g.board, g.mask, self.shaded)
        state = (board, highlight, self.pending)
        old = self.previous
        if state == old:
            return False
        if not old:
            self.d.fill(GROUND)
        if not old or old[0] != board:
            if self.saves:
                self.saves.save(g, self.shaded)
            self.blit("name%d" % g.index, *layout.title[:2])
            status = g.status()
            counter = str(len(g.solution) - len(g.history)) if status == "pairs left" else status
            self.blit(counter, *layout.counter[:2])
            self.blit("shade%d" % self.shaded, *layout.toggle[:2])
            self.d.fill_rect(layout.x, layout.y, 6*layout.dx, 4*layout.dy, GROUND)
            if g.mask:
                for i in range(len(g.faces)):
                    if g.mask & (1 << i):
                        self.tile(i)
            else:
                self.blit("win", layout.x, layout.y)
        elif old[1] != highlight:
            for i in set(old[1] + highlight):
                self.tile(i)

        if not old or old[2] != self.pending:
            for name in BUTTONS:
                key = name
                if self.pending and name in CONFIRM_ACTIONS:
                    key = "Cancel" if name == self.pending else "Confirm " + self.pending
                x, y, _, _ = self.layout.button_rect(name)
                self.blit(key, x, y)
        self.d.show()
        self.previous = state
        return True
