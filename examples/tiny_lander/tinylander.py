# Copyright (c) 2026 Russ Hughes
# SPDX-License-Identifier: MIT

"""TinyLander for s3lcd displays of at least 128 by 80 pixels.

Install tinylander_core.py with the board's tft_config.py and optional tft_buttons.py.
At the REPL, import tinylander to start. After Ctrl-C, call tinylander.main().
On the original T-Embed, install tft_rotary.py, turn to steer and hold to thrust.
Press any button to start. Steer left or right and press both to thrust,
or use a dedicated thrust button. One button controls vertical descent. On the round
Waveshare, install tft_tilt.py to tap to start and tilt to steer and thrust.
"""

from tinylander_core import main


# Let the first import finish when the player exits with Ctrl-C.
try:
    main()
except KeyboardInterrupt:
    pass
