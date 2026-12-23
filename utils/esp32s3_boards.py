"""List buildable ESP32-S3 targets as BOARD or BOARD:VARIANT."""

import json
import sys
from pathlib import Path


def targets(port):
    upstream = port / "boards"
    if not (port / "Makefile").is_file() or not upstream.is_dir():
        raise SystemExit(f"Missing MicroPython ESP32 port at {port}. Set MICROPY_DIR.")
    boards = {}
    for metadata in upstream.glob("*/board.json"):
        if json.loads(metadata.read_text()).get("mcu", "").lower() == "esp32s3":
            boards[metadata.parent.name] = metadata.parent

    # Project-specific ESP32-S3 definitions take precedence over upstream.
    local = Path(__file__).resolve().parents[1] / "boards"
    for config in local.glob("*/mpconfigboard.cmake"):
        boards[config.parent.name] = config.parent

    for name, board in sorted(boards.items()):
        if not (board / "mpconfigboard.cmake").is_file():
            continue
        yield name
        for path in sorted(board.glob("mpconfigvariant_*.cmake")):
            yield name + ":" + path.stem[len("mpconfigvariant_"):]


if __name__ == "__main__":
    print(*targets(Path(sys.argv[1])), sep="\n")
