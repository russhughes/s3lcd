"""Play Roids with an Xbox controller over Bluetooth Low Energy.

From the s3lcd checkout, run this command for a T-Display-S3.

    python3 utils/examples.py --board t-display-s3 --run roids --gamepad xbox

At the board REPL, import roids_xbox to play. After Ctrl-C, call
roids_xbox.main() to play again in the same session.

Hold Pair until the Xbox logo flashes rapidly on first use. On later
runs, power on with the logo button. Release all controls to start or
resume play. If the controller was paired elsewhere, wait for the retry
prompt on the T-Display-S3. Put the controller in pairing mode and hold the
board's RIGHT button for two seconds. Press Ctrl-C in the console to exit.
"""

import time
import s3pad
import roids_core
import tft_config
import vga1_8x8 as font


class Button:
    """Expose one gamepad action through the active-low pin API Roids uses."""

    def __init__(self, pad, bit, once=False):
        """Bind an s3pad button bit to a shared Gamepad instance.

        Set once=True to activate only on the frame that sees a press.
        Otherwise the action stays active while the button is held.
        """
        self.pad = pad
        self.bit = bit
        self.once = once

    def value(self):
        """Return 0 for an active action or 1 for an inactive action.

        Reading does not consume a press. A tap that starts and ends
        between polls still registers for one frame.
        """
        if self.pad.pressed(self.bit) or (not self.once and self.pad.held(self.bit)):
            return 0
        return 1


def message(display, title, hint):
    """Clear the display and show two centered lines clipped to its width."""
    display.fill(0)
    for text, y, color in ((title, -12, 0xFFFF), (hint, 4, 0x47F6)):
        text = text[:display.width() // font.WIDTH]
        x = (display.width() - len(text) * font.WIDTH) // 2
        display.text(font, text, x, display.height() // 2 + y, color)
    display.show()


class Controls:
    """Map Xbox input to the five actions expected by roids_core.main().

    Steer with the D-pad or left stick. Hold A to fire and B for thrust.
    Press X for one hyperspace jump. Actions can be combined.
    """

    def __init__(self, pad, pair_button=None):
        """Share one Gamepad across all actions. The caller owns the session."""
        self.pad = pad
        self.pair_button = pair_button
        self._wait_release = False
        self.left = Button(pad, s3pad.LEFT)
        self.right = Button(pad, s3pad.RIGHT)
        self.fire = Button(pad, s3pad.A)
        self.thrust = Button(pad, s3pad.B)
        self.hyper = Button(pad, s3pad.X, once=True)

    def _retry(self, display):
        """Wait three seconds, returning True for a continuous two-second hold.

        Finish timing a hold that started just before the retry deadline.
        Only sample the active-low board button while the prompt is visible.
        """
        if self.pair_button is None:
            message(display, "Retry in 3s", "Ctrl-C to exit")
            time.sleep_ms(3000)
            return False

        message(display, "Retry in 3s", "Hold board RIGHT 2s to re-pair")
        start = time.ticks_ms()
        held_since = None
        while True:
            now = time.ticks_ms()
            down = self.pair_button.value() == 0
            if not down:
                self._wait_release = False
            if down and not self._wait_release:
                if held_since is None:
                    held_since = now
                elif time.ticks_diff(now, held_since) >= 2000:
                    self._wait_release = True
                    return True
            else:
                held_since = None
                if time.ticks_diff(now, start) >= 3000:
                    return False
            time.sleep_ms(20)

    def poll(self, display):
        """Refresh all actions before Roids advances the next frame.

        When input is unavailable, pause gameplay and show instructions
        on the initialized display. Reconnect to the saved controller or
        pair if none is remembered. Retry connection failures after three
        seconds. A long press during the retry prompt requests one fresh
        pairing attempt. Wait for neutral input so held buttons
        cannot trigger actions when play resumes.
        """
        pad = self.pad
        state = None
        while not pad.poll():
            if state != pad.state:
                state = pad.state
                if state == "failed":
                    raise RuntimeError(pad.error)
                if state == "retry":
                    print("GamePad connection failed:", pad.error)
                    if self._retry(display):
                        pad.pair()
                    else:
                        pad.connect()
                elif state == "connecting":
                    message(display, "Roids paused", "Power on GamePad")
                elif state == "pairing":
                    hint = "Release RIGHT. Hold Pair" if self._wait_release else "Hold Pair button"
                    message(display, "Pair GamePad", hint)
                else:
                    message(display, "Connected", "Release controls")
            time.sleep_ms(10)
        self._wait_release = False
        if state is not None:
            display.fill(0)


def main(speed=None):
    """Run Roids and close the BLE session on exit, keeping the saved bond.

    Args:
        speed: Motion multiplier from 0.25 to 1.0, or None for the default.
    """
    pair_button = None
    if getattr(tft_config, "BOARD", None) == "t-display-s3":
        import tft_buttons
        pair_button = tft_buttons.Buttons().right
    pad = s3pad.Gamepad()
    try:
        roids_core.main(Controls(pad, pair_button), speed=speed)
    finally:
        pad.close()


# Finish the first import even when the player exits with Ctrl-C.
try:
    main()
except KeyboardInterrupt:
    pass
