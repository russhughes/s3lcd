"""Display geometry shared by the game and host artwork generator."""

BUTTONS = ("Undo", "Hint", "Restart", "New Deal")


class Layout:
    def __init__(self, archive, pitch, origin, face, *, button_menu=None, round_panel=False,
                 title=None, counter=None, toggle=None, touch_buttons=None, highlight=None):
        if (button_menu is None) == (touch_buttons is None):
            raise ValueError("Choose a physical button menu or touchscreen buttons")
        self.archive = archive
        self.dx, self.dy = pitch
        self.x, self.y = origin
        self.w, self.h = face
        # Button displays scale the menu from the 170-pixel design.
        self.button_menu = button_menu
        self.round_panel = round_panel
        # Touch displays use rectangles for both painting and hit testing.
        self.title = title
        self.counter = counter
        self.toggle = toggle
        self.touch_buttons = touch_buttons
        self.highlight = highlight

    def origin(self, position):
        """Tile coordinates use half steps for overlapping layers."""
        x, y, _ = position
        return self.x + x*self.dx//2, self.y + y*self.dy//2

    def button_rect(self, name):
        x, y, w, h, columns, step_x, step_y = self.touch_buttons
        row, col = divmod(BUTTONS.index(name), columns)
        return x + col*step_x, y + row*step_y, w, h


# Button grid: x, y, width, height, columns, horizontal and vertical pitch.
# The face excludes the tile shadow. Pitch includes the full sprite.
DISPLAYS = {
    (240, 240): Layout("ui240.bin", (30, 36), (30, 48), (28, 33),
                       button_menu=(0, 240), round_panel=True),
    (480, 480): Layout(
        "ui.bin", (76, 86), (12, 64), (70, 78),
        title=(12, 4, 164, 54), counter=(176, 4, 130, 54),
        toggle=(324, 6, 144, 50), touch_buttons=(11, 415, 110, 56, 4, 116, 0),
        highlight=(2, 6)),
    (480, 320): Layout(
        "ui480x320.bin", (60, 76), (120, 8), (55, 69),
        title=(3, 4, 114, 40), counter=(3, 44, 114, 26),
        toggle=(3, 70, 114, 42), touch_buttons=(5, 114, 110, 46, 1, 0, 52),
        highlight=(1, 4)),
    (480, 222): Layout(
        "ui480x222.bin", (56, 55), (144, 1), (52, 50),
        title=(4, 1, 136, 45), counter=(4, 46, 136, 23),
        toggle=(6, 69, 132, 44), touch_buttons=(4, 113, 66, 52, 2, 70, 55),
        highlight=(1, 4)),
    (320, 240): Layout(
        "ui320x240.bin", (52, 43), (4, 26), (48, 39),
        title=(4, 0, 110, 26), counter=(114, 0, 92, 26),
        toggle=(206, 0, 110, 26), touch_buttons=(4, 200, 75, 38, 4, 79, 0),
        highlight=(1, 4)),
    (320, 170): Layout("ui320.bin", (40, 42), (78, 1), (37, 38), button_menu=(0, 170)),
    (536, 240): Layout("ui536.bin", (60, 60), (160, 0), (57, 56), button_menu=(25, 240)),
}


# Keep the corners of the tile grid and both toolbars inside the H583 bezel.
T_RGB = Layout(
    "ui_h583.bin", (58, 62), (66, 112), (53, 56),
    title=(84, 78, 110, 28), counter=(194, 78, 92, 28),
    toggle=(286, 78, 110, 28), touch_buttons=(98, 366, 68, 38, 4, 72, 0),
    highlight=(1, 4))


WAVESHARE_TOUCH = Layout(
    "ui240_touch.bin", (40, 42), (0, 28), (37, 38),
    title=(0, 0, 88, 28), counter=(88, 0, 74, 28),
    toggle=(162, 0, 78, 28), touch_buttons=(1, 198, 58, 40, 4, 60, 0),
    highlight=(1, 3))


# Center the 240-pixel tile set with 20-pixel margins beyond the curved corners.
WAVESHARE_169 = Layout(
    "ui240_touch.bin", (40, 42), (20, 28), (37, 38),
    title=(20, 0, 88, 28), counter=(108, 0, 74, 28),
    toggle=(182, 0, 78, 28), touch_buttons=(21, 198, 58, 40, 4, 60, 0),
    highlight=(1, 3))


def for_size(size, board):
    """Select board-specific geometry for shared resolutions.

    Args:
        size: Display width and height in pixels.
        board: Installed board profile name.

    Returns:
        Layout for the display and input device.

    Raises:
        ValueError: If no layout supports this size.
    """
    if size == (280, 240) and board == "esp32-s3-touch-lcd-1.69":
        return WAVESHARE_169
    if size == (240, 240) and board == "esp32-s3-touch-lcd-1.54":
        return WAVESHARE_TOUCH
    if size == (480, 480) and board == "t-rgb":
        return T_RGB
    if size not in DISPLAYS:
        raise ValueError("Unsupported Mahjong display: %d x %d" % size)
    return DISPLAYS[size]


def for_display(display):
    """Select geometry using the installed board profile when available."""
    try:
        import tft_config
    except ImportError:
        board = ""
    else:
        board = getattr(tft_config, "BOARD", "")
    return for_size((display.width(), display.height()), board)
