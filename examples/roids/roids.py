"""Start Roids with board controls on import. Call roids.main() to replay."""

import roids_core
import tft_config


def main(buttons=None):
    """Use tilt on the Waveshare unless the caller supplied other controls."""
    if buttons is not None or getattr(tft_config, "BOARD", None) != "esp32-s3-lcd-1.28":
        return roids_core.main(buttons)

    import tft_buttons
    import roids_tilt
    controls = roids_tilt.Controls(tft_buttons.Buttons().button)
    try:
        roids_core.main(controls)
    finally:
        controls.close()


# Let the first import finish when the player exits with Ctrl-C.
try:
    main()
except KeyboardInterrupt:
    pass
