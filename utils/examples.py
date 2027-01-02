#!/usr/bin/env python3
"""Install and run s3lcd examples. Start with --list or --help."""
import argparse
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
import re
import runpy
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


@dataclass(frozen=True)
class Board:
    config: str
    size: str                 # landscape, as reported by tft_config.WIDE
    flash: int                # MiB
    octal: bool = False
    mahjong: bool = False
    image_override: str = ""  # path relative to firmware/
    buttons: bool = True      # profile can supply a button module
    touch: bool = False       # copy the board-specific tft_touch.py

    @property
    def roids_touch(self):
        """Check whether Roids uses the board's touchscreen.

        Returns:
            True for touch profiles with a supported Roids layout.
        """
        return self.touch and self.config in (
            "esp32-4848s040c_i",
            "esp32-s3-touch-lcd-1.54",
            "esp32-s3-touch-lcd-1.69",
            "wt32-sc01-plus", "esp32_s3_box", "t-display-s3-pro", "t-hmi", "t-rgb"
        )

    @property
    def image(self):
        """Return the dedicated or generic firmware path for this profile."""
        if self.image_override:
            return ROOT / "firmware" / self.image_override
        variant = "_SPIRAM_OCT" if self.octal else ""
        return ROOT / "firmware/ESP32_GENERIC_S3" / f"firmware{variant}_{self.flash}MiB.bin"


BOARDS = {
    "bpi-centi-s3": Board("bpi-centi-s3", "320x170", 8),
    "esp32-s3-box": Board("esp32_s3_box", "320x240", 16, octal=True, touch=True, mahjong=True),
    "esp32-s3-box-lite": Board("esp32_s3_box", "320x240", 16, octal=True),
    "esp32-s3-lcd-1.28": Board("gc9a01", "240x240", 16, mahjong=True),
    "esp32-s3-touch-lcd-1.54": Board("esp32-s3-touch-lcd-1.54", "240x240", 16,
                                      octal=True, touch=True, mahjong=True),
    "esp32-s3-touch-lcd-1.69": Board("esp32-s3-touch-lcd-1.69", "280x240", 16,
                                      octal=True, touch=True, mahjong=True, buttons=False),
    "esp32-4848s040c_i": Board("esp32-4848s040c_i", "480x480", 16, octal=True,
                              mahjong=True, touch=True, buttons=False,
                              image_override="ESP32_4848S040C_I/firmware.bin"),
    "m5stack-atom-s3": Board("m5stack-atom-s3", "128x128", 8),
    "m5stack-cores3": Board("m5stack-cores3", "320x240", 16),
    "t-display-s3": Board("t-display-s3", "320x170", 16, octal=True, mahjong=True),
    "t-display-s3-amoled": Board("t-display-s3-amoled", "536x240", 16, octal=True,
                                mahjong=True),
    "t-display-s3-pro": Board("t-display-s3-pro", "480x222", 16, octal=True,
                              mahjong=True, touch=True),
    "t-dongle-s3": Board("t-dongle-s3", "160x80", 16),
    "t-rgb": Board("t-rgb", "480x480", 16, octal=True, touch=True, mahjong=True),
    "t-embed": Board("t-embed", "320x170", 16, octal=True, mahjong=True),
    "t-hmi": Board("t-hmi", "320x240", 16, octal=True, touch=True, mahjong=True),
    "t-qt-pro": Board("t-qt-pro", "128x128", 4),
    "t-qt-pro-n8": Board("t-qt-pro", "128x128", 8),
    "t-touch-bar": Board("t-touch-bar", "320x40", 16, octal=True, touch=True),
    "t-track": Board("t-track", "294x126", 16, octal=True),
    "wt32-sc01-plus": Board("wt32-sc01-plus", "480x320", 16, touch=True, mahjong=True),
}

# One entry per runnable program. The key is also the --run argument.
PROGRAMS = {Path(path).stem: path for path in (
    "bitarray.py", "bitmap_fonts.py", "blit_tests/blit_bounce.py", "chango/chango.py",
    "color_test.py", "feathers.py", "hello.py", "hershey.py", "jpg_tests/jpg_bounce.py",
    "jpg_tests/jpg_logo.py", "jpg_tests/jpg_tests.py", "mono_fonts/mono_fonts.py",
    "nasa/nasa_clock.py", "nasa/nasa_images.py", "noto_fonts.py", "pinball/pinball.py",
    "png_tests/png_bounce.py", "png_tests/alien.py", "png_tests/png_write.py",
    "proverbs/proverbs.py", "roids/roids.py", "rotary.py", "scroll.py", "tiny_hello.py",
    "tiny_lander/tinylander.py", "tiny_toasters/tiny_toasters.py", "toasters/toasters.py",
    "toasters_jpg/toasters_jpg.py", "watch/watch.py",
)}
PROGRAMS["calibrate_touch"] = "configs/esp32-s3-touch-lcd-1.54/calibrate_touch.py"
PROGRAMS["gamepad_monitor"] = "gamepad/gamepad_monitor.py"
PROGRAMS["mahjong"] = "mahjong/play.py"
XBOX_PROGRAMS = {
    "mahjong": "mahjong/mahjong_xbox.py",
    "roids": "roids/roids_xbox.py",
    "tinylander": "tiny_lander/tinylander_xbox.py",
}

CLOCK_FONT = {"160x80": 45, "128x128": 45, "320x170": 100, "320x240": 100,
              "480x320": 150}


def unavailable(board, gamepad=None):
    """Exclude unsupported inputs and screen-specific demos without matching artwork."""
    if board.config == "t-touch-bar":
        # Only the color test is validated on the 40-pixel-high dual display.
        return {name: "no 320x40 layout" for name in PROGRAMS if name != "color_test"}
    skipped = {}
    if board.config not in ("esp32-s3-touch-lcd-1.54", "esp32-s3-touch-lcd-1.69"):
        skipped["calibrate_touch"] = "requires Waveshare Touch LCD 1.54 or 1.69"
    if board.config != "t-embed":
        skipped["rotary"] = "requires the T-Embed rotary encoder"
    width, height = map(int, board.size.split("x"))
    if board.config in ("gc9a01", "t-rgb"):
        width = min(width, height) * 88 // 100
    if width < 160 or height < 80:
        skipped["gamepad_monitor"] = "requires a visible 160x80 area"
    if not board.mahjong:
        skipped["mahjong"] = "no Mahjong layout or controls for this board"
    if not board.buttons or board.config == "esp32_s3_box":
        skipped["pinball"] = "no button mapping"
        if not board.roids_touch:
            skipped["roids"] = "no button mapping"
    if board.config in ("bpi-centi-s3", "t-display-s3-amoled"):
        skipped["roids"] = "incomplete roids button mapping"
    if board.config in ("gc9a01", "t-rgb"):
        skipped["pinball"] = "only one onboard button"
    if gamepad == "xbox":
        # Xbox supplies every gameplay action. The recovery button is optional.
        skipped.pop("roids", None)
    if not (EXAMPLES / f"jpg_tests/logo-{board.size}.jpg").is_file():
        skipped["jpg_logo"] = f"no bundled {board.size} artwork"
    if board.size not in CLOCK_FONT:
        for name in ("nasa_clock", "nasa_images", "watch"):
            skipped[name] = f"no bundled {board.size} artwork"
    return skipped


def upload_plan(board, names, gamepad=None):
    """Map device paths to local files. Never copy entire game or config folders."""
    files = {}

    def add(source, dest=None):
        files[dest or Path(source).name] = EXAMPLES / source

    xbox = gamepad == "xbox"
    config = f"configs/{board.config}"
    add(f"{config}/tft_config.py")
    if board.config == "m5stack-cores3":
        add(f"{config}/m5cores3.py")
    if board.touch and not xbox:
        add(f"{config}/tft_touch.py")
    if xbox and "roids" in names and board.config == "t-display-s3":
        add(f"{config}/tft_buttons.py")
    elif board.buttons and not xbox:
        flight_game = "tinylander" in names or (
            "roids" in names and not board.roids_touch)
        if board.config == "t-embed" and flight_game:
            add(f"{config}/tft_rotary.py")
        if ("pinball" in names or board.config == "t-track" or
                (board.config == "t-hmi" and "roids" in names) or
                (flight_game and board.config != "t-embed")):
            add(f"{config}/tft_buttons.py")

    for name in names:
        if name == "rotary":
            add(f"{config}/tft_rotary.py")
        if name == "roids":
            add("roids/roids_core.py")
            if not xbox and board.config == "gc9a01":
                add("roids/roids_tilt.py")
            if not xbox and board.roids_touch:
                add("roids/roids_touch.py")
        if name == "tinylander":
            add("tiny_lander/tinylander_core.py")
        if name in ("tinylander", "roids") and not xbox and board.config == "gc9a01":
            add(f"{config}/tft_tilt.py")
        if xbox and name in XBOX_PROGRAMS:
            add(XBOX_PROGRAMS[name])
        if name == "gamepad_monitor" or (xbox and name in XBOX_PROGRAMS):
            files["s3pad.py"] = ROOT.parent / "s3pad/s3pad.py"
        if name == "mahjong":
            # Load just the portable display table, without importing the device game.
            layouts = runpy.run_path(str(EXAMPLES / "mahjong/layouts.py"))
            layout = layouts["for_size"](tuple(map(int, board.size.split("x"))), board.config)
            for file in ("game.py", "layouts.py", "saves.py", "screen.py", "play.py", layout.archive):
                add(f"mahjong/{file}", f"mahjong/{file}")
            if xbox:
                add("mahjong/compact.py", "mahjong/compact.py")
                add("mahjong/xbox_controls.py", "mahjong/xbox_controls.py")
            elif layout.button_menu is not None:
                controls = "tft_rotary" if board.config == "t-embed" else "tft_buttons"
                add(f"{config}/{controls}.py")
                add("mahjong/compact.py", "mahjong/compact.py")
                if layout.round_panel:
                    add(f"{config}/tft_tilt.py")
                    add("mahjong/round_board.py", "mahjong/round_board.py")
            continue
        add(PROGRAMS[name])
        if name in ("blit_bounce", "jpg_bounce", "jpg_tests"):
            add("jpg_tests/logo-64x64.jpg")
        elif name == "jpg_logo":
            add(f"jpg_tests/logo-{board.size}.jpg")
        elif name == "watch":
            add(f"watch/face_{board.size}.jpg")
        elif name in ("alien", "png_bounce"):
            add("png_tests/alien.png")
        elif name in ("mono_fonts", "chango"):
            font = "inconsolata" if name == "mono_fonts" else "chango"
            for size in (16, 32, 64):
                add(f"{name}/{font}_{size}.mpy")
        elif name in ("nasa_clock", "nasa_images"):
            for i in range(1, 26):
                image = f"nasa_{board.size}/nasa{i:02}.jpg"
                add("nasa/" + image, image)
            if name == "nasa_clock":
                size = 80 if board.config == "esp32_s3_box" else CLOCK_FONT[board.size]
                add(f"nasa/pacifico{size}.mpy", "pacifico.mpy")
        elif name == "proverbs":
            size = 20 if board.size in ("128x128", "160x80", "240x240", "280x240", "294x126") else 45
            add(f"proverbs/notosanssc{size}.mpy", "notosanssc.mpy")
        elif name == "tiny_toasters":
            add("tiny_toasters/ttoast_bitmaps.mpy")
        elif name == "toasters":
            add("toasters/toast_bitmaps.mpy")
        elif name == "toasters_jpg":
            add("toasters_jpg/toaster.jpg")
    return files


def check_files(board, files, flash, rebuild):
    for source in files.values():
        path = source.with_suffix(".py") if rebuild and source.suffix == ".mpy" else source
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Missing or empty file: {path}")
    if flash:
        data = board.image.read_bytes()
        # Combined ESP32-S3 images have bootloader and application headers.
        for offset in (0, 0x10000):
            header = data[offset:offset + 24]
            if (len(header) != 24 or header[0] != 0xE9 or header[12:14] != b"\x09\x00"
                    or 1 << (header[3] >> 4) != board.flash):
                raise ValueError(f"Unexpected firmware header or flash size: {board.image}")
        if board.config == "t-touch-bar" and b"dual_cs" not in data:
            raise ValueError(f"T-Touch Bar requires dual_cs firmware: {board.image}")
        if board.config == "t-track" and b"software_rotation" not in data:
            raise ValueError(f"T-Track requires firmware with software rotation: {board.image}")
        if b"s3lcd" not in data or (board.size == "536x240" and b"quad_pins" not in data):
            raise ValueError(f"Missing display driver support: {board.image}")


def compile_modules(files, compiler, folder):
    for dest, source in files.items():
        if source.suffix == ".mpy":
            output = Path(folder) / source.name
            subprocess.run([compiler, "-o", str(output), str(source.with_suffix(".py"))],
                           check=True)
            if not output.stat().st_size:
                raise ValueError(f"Empty compiler output: {output}")
            files[dest] = output


def choose_port():
    result = subprocess.run(["mpremote", "connect", "list"], check=True,
                            text=True, stdout=subprocess.PIPE)
    ports = []
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) >= 3 and fields[2] != "0000:0000":
            ports.append(fields[0])
    if len(ports) != 1:
        raise ValueError(f"Specify --port. USB serial ports found: {', '.join(ports) or 'none'}")
    return ports[0]


def flash_board(board, port, erase):
    tool = shutil.which("esptool") or shutil.which("esptool.py")
    if not tool:
        raise ValueError("Install esptool to use --flash")
    version = subprocess.run([tool, "version"], text=True, stdout=subprocess.PIPE, check=True)
    match = re.search(r"\b[vV]?([0-9]+)\.", version.stdout)
    if not match or int(match[1]) < 4:
        raise ValueError("Use esptool 4 or later")
    write = "write_flash" if match[1] == "4" else "write-flash"
    command = [tool, "--chip", "esp32s3", "--port", port, write]
    if erase:
        command.append("--erase-all")
        print("WARNING: This erases all files and settings on the board.")
    print(f"Writing {board.image.name} at offset 0 on {port}. Back up important files first.")
    if input("Type FLASH to continue: ").strip() != "FLASH":
        raise ValueError("Flash cancelled. No files uploaded.")
    subprocess.run(command + ["0x0", str(board.image)], check=True)


def upload(remote, files):
    """Copy selected files, checking for existing configuration before replacement.

    Args:
        remote: mpremote command with its selected port.
        files: Mapping of device paths to local source files.
    """
    configs = [name for name in files if name.startswith("tft_")]
    preflight = (
        "import s3lcd, os\n"
        f"for name in {configs!r}:\n"
        "    if name in os.listdir('/'): print('Replacing /' + name)"
    )
    commands = ["exec", preflight]
    directories = {PurePosixPath(dest).parent.name for dest in files if "/" in dest}
    for directory in sorted(directories):
        commands += ["+", "exec", f"if '{directory}' not in os.listdir('/'): os.mkdir('/{directory}')"]
    root = [str(src) for dest, src in files.items() if dest == src.name]
    if root:
        commands += ["+", "fs", "cp", *root, ":"]
    for dest, src in files.items():
        if dest != src.name:
            commands += ["+", "fs", "cp", str(src), ":" + dest]
    # Check the uploaded files in the fresh REPL before starting an example.
    verify = "import tft_config"
    if "tft_touch.py" in files:
        verify += "\nfrom tft_touch import Touch"
    commands += ["+", "exec", verify]
    subprocess.run(remote + commands, check=True)


def run_example(remote, name, gamepad=None):
    print(f"Running {name}. Press Ctrl-C to stop.", flush=True)
    try:
        entry = XBOX_PROGRAMS[name] if gamepad == "xbox" else PROGRAMS[name]
        subprocess.run(remote + ["run", str(EXAMPLES / entry)], check=True)
    except KeyboardInterrupt:
        # Interrupting the host's serial reader can leave the program running.
        subprocess.run(remote + ["exec", "pass"], check=True)


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--board", type=str.lower, choices=BOARDS, metavar="BOARD",
                        help="Board name from --list")
    parser.add_argument("--port", help="Serial device or COM port (auto if exactly one USB port)")
    parser.add_argument("--list", action="store_true", help="Show boards or examples for --board")
    parser.add_argument("--flash", action="store_true", help="Write the board firmware after confirmation")
    parser.add_argument("--erase-all", action="store_true", help="Erase all device data with --flash")
    parser.add_argument("--dry-run", action="store_true", help="Check paths and print the plan offline")
    parser.add_argument("--mpy-cross", metavar="PATH", help="Rebuild .mpy assets using this compiler")
    parser.add_argument("--gamepad", choices=("xbox",), help="Use Xbox controls with --run mahjong, roids or tinylander")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--upload", action="store_true", help="Install all compatible examples")
    action.add_argument("--run", choices=PROGRAMS, metavar="NAME", help="Install and run a single example")
    action.add_argument("--test", action="store_true", help="Install and step through compatible examples")
    args = parser.parse_args(argv)
    if args.gamepad and args.run not in XBOX_PROGRAMS:
        parser.error("--gamepad xbox requires --run mahjong, roids or tinylander")
    if args.erase_all and not args.flash:
        parser.error("--erase-all requires --flash")
    if args.port in ("auto", "list", "") or (args.port and args.port.startswith(("id:", "-"))):
        parser.error("Use a serial device path or COM port for --port")
    if args.list and (args.flash or args.upload or args.run or args.test):
        parser.error("--list cannot be combined with actions")
    return args


def main(argv=None):
    args = arguments(argv)
    if not args.board:
        for key, item in BOARDS.items():
            print(f"{key:24} {item.size:9} {item.image.relative_to(ROOT)}")
        if args.list:
            return
        if not sys.stdin.isatty():
            raise ValueError("Specify --board")
        args.board = input("Board name: ").strip().lower()
        if args.board not in BOARDS:
            raise ValueError("Unknown board")
    board = BOARDS[args.board]
    print(f"{args.board} ({board.size})   {board.image.relative_to(ROOT)}")
    skipped = unavailable(board, args.gamepad)
    supported = [name for name in PROGRAMS if name not in skipped]
    interactive = not (args.run or args.upload or args.test or args.flash)
    if interactive or args.upload or args.test:
        print("Available:", ", ".join(supported))
        for name, reason in skipped.items():
            print(f"Skipping {name}: {reason}")
    if args.list:
        return
    if interactive:
        if args.dry_run:
            args.upload = True
        else:
            choice = input("Example name, 'upload' or 'test' (Enter to cancel): ").strip()
            if not choice:
                return
            if choice in ("upload", "test"):
                args.upload = choice == "upload"
                args.test = choice == "test"
            elif choice in PROGRAMS:
                args.run = choice
            else:
                raise ValueError("No valid action selected")
    if args.run in skipped:
        raise ValueError(f"{args.run}: {skipped[args.run]}")
    # Controller support is opt-in, including for interactive uploads.
    names = [n for n in supported if n != "gamepad_monitor"] if args.upload or args.test else []
    if args.run:
        names = [args.run]
    files = upload_plan(board, names, args.gamepad) if names else {}
    check_files(board, files, args.flash, args.mpy_cross)
    if args.flash and not files:
        print("Firmware only. Install board files with --run color_test or --upload.")
    if args.dry_run:
        print("Port:", args.port or "auto (one USB serial port required)")
        if args.flash:
            print("Erase and flash" if args.erase_all else "Flash", board.image.relative_to(ROOT))
        for dest, src in files.items():
            if args.mpy_cross and src.suffix == ".mpy":
                print(f"Compile {src.with_suffix('.py').relative_to(ROOT)} -> /{dest}")
            else:
                path = src.relative_to(ROOT) if ROOT in src.parents else src
                print(f"{path} -> /{dest}")
        if args.run or args.test:
            print("Run:", XBOX_PROGRAMS[args.run] if args.gamepad else ", ".join(names))
        return

    if (files or not args.port) and not shutil.which("mpremote"):
        raise ValueError("Install mpremote to upload, run or detect ports")
    port = args.port or choose_port()
    print("Port:", port)
    remote = ["mpremote", "connect", port]
    if args.mpy_cross and any(p.suffix == ".mpy" for p in files.values()):
        folder = ROOT / "NOTES"
        folder.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=folder) as tmp:
            compile_modules(files, args.mpy_cross, tmp)
            install(args, board, port, remote, files)
    else:
        install(args, board, port, remote, files)

    if args.run:
        run_example(remote, args.run, args.gamepad)
    if args.test:
        for name in names:
            response = input(f"Enter to run {name}, s to skip, q to quit: ").strip().lower()
            if response == "q":
                break
            if not response:
                run_example(remote, name)


def install(args, board, port, remote, files):
    if args.flash:
        flash_board(board, port, args.erase_all)
        if files:
            input(f"Wait for MicroPython on {port}, then press Enter to upload. Ctrl-C cancels. ")
    if files:
        print(f"Uploading {len(files)} files to {port}", flush=True)
        upload(remote, files)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, EOFError, subprocess.CalledProcessError) as error:
        sys.exit(f"Error: {error}")
    except KeyboardInterrupt:
        sys.exit(130)
