"""Single-contact Roids controls in a strip below the playfield."""

import vga1_8x16 as font


class _Action:
    """Expose a sampled action as an active-low input."""

    pressed = False

    def value(self):
        """Read the input.

        Returns:
            Zero when pressed, otherwise one.
        """
        return 0 if self.pressed else 1


class Controls:
    """Steer, thrust or fire with one finger."""

    def __init__(self, rotation, *, guition=False, round_panel=False):
        """Create controls without touching the shared LCD reset line.

        Args:
            rotation: Display rotation for the board touch driver.
            guition: Use native RGB rotation and tracked updates on the Guition.
            round_panel: Fit the controls inside the T-RGB bezel.
        """
        self.guition = guition
        self.round_panel = round_panel
        self.rotation = rotation
        self.left = _Action()
        self.right = _Action()
        self.thrust = _Action()
        self.hyper = None
        self.fire = _Action()

    def setup_playfield(self, display):
        """Initialize touch after LCD reset and reserve the button strip.

        Args:
            display: Initialized landscape display.

        Returns:
            Height available to the game in pixels.
        """
        from tft_touch import Touch

        self.touch = Touch(rotation=self.rotation)
        self.width = display.width()
        self.height = display.height()
        if self.round_panel:
            # Keep all four corners inside the 480-pixel circular bezel.
            self.top = 368
            self.bar = 56
            margin = 104
        else:
            self.bar = self.height // 5
            self.top = self.height - self.bar
            margin = 0
        span = self.width - 2 * margin
        self.active = None
        self.redraw = True
        self.zones = []
        for i, label in enumerate(("LEFT", "RIGHT", "THRUST", "FIRE")):
            start = margin + i * span // 4 + 3
            end = margin + (i + 1) * span // 4 - 3
            self.zones.append((start, end, label))
        return self.top

    def poll(self, display):
        """Activate the control under the finger until it moves or lifts.

        Args:
            display: Active display, already measured at setup.
        """
        point = self.touch.read()
        active = None
        if point is not None:
            x, y = point
            if self.top <= y < self.top + self.bar:
                # On the 240-pixel square, include the three-pixel borders
                # in each control so edge touches and slides stay active.
                pad = 3 if self.width == self.height == 240 else 0
                for start, end, label in self.zones:
                    if start - pad <= x < end + pad:
                        active = label
                        break
        self.left.pressed = active == "LEFT"
        self.right.pressed = active == "RIGHT"
        self.thrust.pressed = active == "THRUST"
        self.fire.pressed = active == "FIRE"
        self.redraw = self.redraw or active != self.active
        self.active = active

    def draw_controls(self, display):
        """Cover sprites crossing the bottom edge and highlight the held control.

        Args:
            display: Active display before the frame is shown.
        """
        # The circular playfield never overlaps the buttons. Dirty tracking
        # preserves them across RGB buffer swaps until the selection changes.
        if self.round_panel and not self.redraw:
            return
        self.redraw = False
        if not self.round_panel:
            display.fill_rect(0, self.top, self.width, self.bar, 0)
        for start, end, label in self.zones:
            color = 0xFDC0 if label == "FIRE" else 0x07FF
            held = self.active == label
            bg = color if held else 0x1083
            display.fill_rect(start, self.top + 3, end - start, self.bar - 6, bg)
            display.rect(start, self.top + 3, end - start, self.bar - 6, color)
            display.text(font, label, (start + end - len(label) * 8) // 2,
                         self.top + self.bar // 2 - 8, 0 if held else 0xFFFF, bg)
