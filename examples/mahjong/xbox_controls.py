# Copyright (c) 2026 Russ Hughes
# SPDX-License-Identifier: MIT

"""Xbox navigation and rendering for every Mini Mahjong display profile."""

import time
import s3pad
import vga1_8x16 as font
from compact import CursorBoard, MENU
from game import NAMES
from screen import GROUND

GOLD = 0xFED0
IVORY = 0xFFDC
JADE = 0x0965
CYAN = 0x07FF
DIRECTIONS = ((s3pad.LEFT, "left"), (s3pad.RIGHT, "right"),
              (s3pad.UP, "up"), (s3pad.DOWN, "down"))
MOVES = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}
ACTIONS = ((s3pad.B, "back"), (s3pad.MENU, "menu"), (s3pad.A, "select"),
           (s3pad.X, "Hint"), (s3pad.Y, "Undo"))


def label(display, x, y, text, color=IVORY, background=GROUND):
    """Center firmware text around x, with y at the top of the line."""
    display.text(font, text, x - len(text)*font.WIDTH//2, y, color, background)


class XboxBoard(CursorBoard):
    """Navigate free tiles spatially and use the same menu on all panels."""

    def action(self, key):
        """Apply one controller event. Confirm destructive choices explicitly."""
        g = self.game
        if key == "back":
            if self.pending:
                self.menu = MENU.index(self.pending)
                self.pending = None
            elif self.menu is not None:
                self.menu = None
            else:
                g.selected, g.hint = None, ()
        elif key in MOVES:
            dx, dy = MOVES[key]
            if self.menu is not None:
                size = 2 if self.pending else len(MENU)
                self.menu = max(0, min(size-1, self.menu + (dx or dy)))
            elif self.cursor is not None:
                self.cursor = self.neighbor(self.free, dx, dy)
        elif key in ("Hint", "Undo"):
            if self.menu is not None:
                return
            g.control(key)
            self.focus(g.hint[0] if g.hint else self.cursor)
        else:
            return super().action(key)
        self.paint()

    def options(self):
        """Draw the menu or a Cancel-first confirmation in the safe center."""
        cx = self.d.width()//2
        cy = self.d.height()//2
        choices = ("Cancel", "Confirm") if self.pending else MENU
        top = cy - 11*len(choices) + 3
        if self.pending:
            label(self.d, cx, top-30, self.pending+"?", GOLD)
        for i, name in enumerate(choices):
            if name == "Shade":
                name += " ON" if self.shaded else " OFF"
            y = top + i*22
            if i == self.menu:
                self.d.fill_rect(cx-60, y-2, 120, 20, GOLD)
                label(self.d, cx, y, name, JADE, GOLD)
            else:
                label(self.d, cx, y, name)
        label(self.d, cx, cy+66, "A Choose  B Back", GOLD)

    def status(self):
        """Use the available sidebar or the space above and below the tiles."""
        g, layout = self.game, self.layout
        name, count = NAMES[g.index], g.status()
        if count == "pairs left":
            count = "%d pairs" % (len(g.solution)-len(g.history))
        if layout.round_panel:
            label(self.d, 120, 21, name, GOLD)
            label(self.d, 120, 201, count, GOLD)
        elif layout.x >= 78:
            cx = layout.x//2
            if layout.button_menu:
                self.blit("name%d" % g.index, layout.button_menu[0], 0)
            else:
                self.blit("name%d" % g.index, *layout.title[:2])
            y = self.d.height()//2 - 25
            label(self.d, cx, y, count, GOLD)
            for i, text in enumerate(("A Pick", "B Clear", "X Hint", "Y Undo")):
                label(self.d, cx, y+26+i*19, text)
        else:
            cx = self.d.width()//2
            label(self.d, cx, (layout.y-16)//2, name+"   "+count, GOLD)
            bottom = layout.y + 4*layout.dy
            label(self.d, cx, (bottom+self.d.height()-16)//2,
                  "A Pick   B Clear   X Hint   Y Undo")

    def draw_tile(self, i):
        """Use the four common tile styles and distinguish focus from selection."""
        g, layout = self.game, self.layout
        pos = g.board.positions[i]
        x, y = layout.origin(pos)
        style = 3 if self.shaded and pos[2] == 0 else pos[2]
        self.blit("tile%d%d" % (style, g.faces[i]), x, y)
        w, h = layout.w, layout.h
        if i == g.selected or i in g.hint:
            color = 0xFC20 if i == g.selected else 0xC37F
            self.d.fill_rect(x, y, w, h, color, 108)
            for n in (2, 3):
                self.d.rect(x+n, y+n, w-2*n, h-2*n, color)
        if i == self.cursor:
            self.d.rect(x, y, w, h, JADE)
            self.d.rect(x+1, y+1, w-2, h-2, CYAN)
            if i != g.selected and i not in g.hint:
                self.d.fill_rect(x+2, y+2, w-4, h-4, CYAN, 85)

    def paint(self):
        """Redraw on changes and after reconnecting, including modal dialogs."""
        g = self.game
        if self.saves:
            self.saves.save(g, self.shaded)
        self.d.fill(GROUND)
        if self.menu is not None:
            self.options()
        elif not g.mask:
            cx, cy = self.d.width()//2, self.d.height()//2
            label(self.d, cx, cy-36, NAMES[g.index], GOLD)
            label(self.d, cx, cy-8, "BOARD CLEARED!", CYAN)
            label(self.d, cx, cy+22, "A Menu   Y Undo")
        else:
            self.status()
            for i in range(len(g.faces)):
                if g.mask & (1 << i):
                    self.draw_tile(i)
        self.d.show()


class Keys:
    """Repeat held directions only. Button taps always trigger once."""

    def __init__(self):
        self.direction = None

    def read(self, pad, now):
        for bit, action in ACTIONS:
            if pad.pressed(bit):
                self.direction = None
                return action
        for bit, key in DIRECTIONS:
            if pad.pressed(bit) or pad.held(bit):
                if self.direction != key or pad.pressed(bit):
                    self.direction = key
                    self.repeat = time.ticks_add(now, 450)
                    return key
                if time.ticks_diff(now, self.repeat) >= 0:
                    self.repeat = time.ticks_add(now, 180)
                    return key
                return None
        self.direction = None
        return None


def message(d, text):
    d.fill(GROUND)
    label(d, d.width()//2, d.height()//2-8, text, GOLD)
    d.show()


def connect(pad, display):
    """Wait for a neutral report without modifying the deal or pending action."""
    while True:
        if not pad.connected:
            try:
                if pad.remembered:
                    message(display, "Power on Xbox")
                    pad.connect()
                else:
                    message(display, "Hold Xbox Pair")
                    pad.pair()
            except (OSError, RuntimeError, ValueError) as error:
                print("Xbox connection failed:", error)
                message(display, "Retry in 3s")
                time.sleep_ms(3000)
                continue
        message(display, "Release controls")
        while pad.connected:
            if pad.poll() and not pad.buttons:
                return
            time.sleep_ms(10)


def run(display, assets, saves, trace=False):
    """Pair or reconnect, resume the saved game and release BLE on Ctrl-C."""
    board = XboxBoard(display, assets, saves)
    pad = s3pad.Gamepad(persist=True)
    try:
        while True:
            connect(pad, display)
            keys = Keys()
            board.paint()
            while pad.poll():
                key = keys.read(pad, time.ticks_ms())
                if key:
                    if trace:
                        print("Xbox", key)
                    board.action(key)
                time.sleep_ms(15)
    finally:
        pad.close()
