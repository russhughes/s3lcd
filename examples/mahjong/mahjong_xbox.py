# Copyright (c) 2026 Russ Hughes
# SPDX-License-Identifier: MIT

"""Launch Mini Mahjong with Xbox controls. Call main() to replay after Ctrl-C."""

import sys

if "/mahjong" not in sys.path:
    sys.path.insert(0, "/mahjong")

import play


def main():
    """Open the saved deal and connect to the controller paired with s3pad."""
    play.run(xbox=True)


try:
    main()
except KeyboardInterrupt:
    pass
