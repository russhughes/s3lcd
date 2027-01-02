"""Start Roids with board controls on import. Call roids.main() to replay."""

import roids_core
import tft_config


class _Action:
    """Present a sampled game action as an active-low button."""

    def __init__(self, pressed=False):
        self.pressed = pressed

    def value(self):
        return 0 if self.pressed else 1


class TwoButtonControls:
    """Turn with either button, thrust with both and fire automatically."""

    def __init__(self, pins):
        self.pins = pins
        self.left = _Action()
        self.right = _Action()
        self.thrust = _Action()
        self.fire = _Action(True)
        self.hyper = None

    def poll(self, display):
        """Sample each pin once so thrust and steering are mutually exclusive."""
        left = not self.pins.left.value()
        right = not self.pins.right.value()
        self.left.pressed = left and not right
        self.right.pressed = right and not left
        self.thrust.pressed = left and right


class SingleButtonControls:
    """Rotate slowly while coasting, thrust while held and fire automatically."""

    left = right = hyper = None

    def __init__(self, button):
        """Set up single-button play.

        Args:
            button: Active-low BOOT pin.
        """
        self.button = button
        self.thrust = _Action()
        self.fire = _Action(True)
        self.turn_steps = 0

    def poll(self, display):
        """Sample BOOT once per frame and stop turning immediately on press.

        Args:
            display: Active display, unused for button input.
        """
        self.thrust.pressed = not self.button.value()
        self.turn_steps = 0 if self.thrust.pressed else 0.5


class WheelControls:
    """Turn once per T-Embed detent, hold the switch to thrust and auto-fire."""

    left = right = hyper = None

    def __init__(self):
        from tft_rotary import Rotary
        self.thrust = _Action()
        self.fire = _Action(True)
        self.turn_steps = 0
        self.wheel = Rotary()

    def poll(self, display):
        self.turn_steps, self.thrust.pressed = self.wheel.read()

    def close(self):
        self.wheel.deinit()


def main(buttons=None, speed=None):
    """Start a game with board controls or an override.

    Args:
        buttons: Optional custom controls.
        speed: Motion multiplier from 0.25 to 1.0, or None for the default.
    """
    if buttons is not None:
        return roids_core.main(buttons, speed=speed)
    board = getattr(tft_config, "BOARD", None)
    if board in ("t-display-s3", "t-qt-pro", "t-dongle-s3"):
        import tft_buttons
        pins = tft_buttons.Buttons()
        if not (pins.fire or pins.thrust or pins.hyper):
            if board != "t-dongle-s3":
                return roids_core.main(TwoButtonControls(pins), speed=speed)
            if pins.left is pins.right and pins.left:
                return roids_core.main(SingleButtonControls(pins.left), speed=speed)
        return roids_core.main(pins, speed=speed)
    # Older Guition configurations predate BOARD.
    if board is None and hasattr(tft_config, "_init_panel"):
        board = "esp32-4848s040c_i"
    if board in ("esp32-s3-touch-lcd-1.54", "esp32-s3-touch-lcd-1.69", "wt32-sc01-plus", "esp32-s3-box", "t-display-s3-pro",
                 "t-hmi", "t-rgb", "esp32-4848s040c_i"):
        import roids_touch
        guition = board == "esp32-4848s040c_i"
        controls = roids_touch.Controls(0 if guition else tft_config.WIDE,
                                        guition=guition, round_panel=board == "t-rgb")
        return roids_core.main(controls, speed=speed)
    if board == "t-embed":
        controls = WheelControls()
        try:
            return roids_core.main(controls, speed=speed)
        finally:
            controls.close()
    if board != "esp32-s3-lcd-1.28":
        return roids_core.main(speed=speed)

    import tft_buttons
    import roids_tilt
    controls = roids_tilt.Controls(tft_buttons.Buttons().button)
    try:
        roids_core.main(controls, speed=speed)
    finally:
        controls.close()


# Let the first import finish when the player exits with Ctrl-C.
try:
    main()
except KeyboardInterrupt:
    pass
