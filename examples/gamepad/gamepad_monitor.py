"""Xbox BLE monitor. View switches pages. Ctrl-C releases BLE and LCD."""
import time
import struct
import s3pad
import tft_config
import vga1_8x8 as small
import vga1_8x16 as regular
import vga1_16x16 as large

BG = 0x0863
PANEL = 0x1126
RIM = 0x336E
TEXT = 0xEF9E
MUTED = 0x9494
MINT = 0x47F6
GOLD = 0xFDC6
PINK = 0xFB8F
BLUE = 0x559F
HATS = ("CENTER", "N", "NE", "E", "SE", "S", "SW", "W", "NW")


class Screen:
    def __init__(self, lcd):
        """Fit the monitor to an initialized display.

        Args:
            lcd: Display configured in its wide orientation.

        Raises:
            ValueError: The visible area cannot fit the smallest layout.
        """
        self.d = lcd
        self.w, self.h = lcd.width(), lcd.height()
        # Fit a 2:1 controller inside the visible panel, including round bezels.
        circular = (getattr(tft_config, "ROUND", False) or
                    getattr(tft_config, "BOARD", None) == "esp32-s3-lcd-1.28")
        diameter = min(self.w, self.h)
        self.width = diameter * 88 // 100 if circular else min(self.w, 2 * self.h)
        if self.width < 160:
            raise ValueError("GamePad monitor needs a visible 160x80 area")
        self.left = (self.w - self.width) // 2
        self.top = (self.h - self.s(160)) // 2
        self.font = small if self.width < 320 else large if self.width >= 480 else regular
        # Text pages use extra height on square panels.
        self.rows = max(self.s(160), diameter * 70 // 100) if circular else self.h
        self.columns = diameter * 70 // 100 if circular else self.w
        if circular and self.columns < 160:
            self.columns, self.rows = self.width, self.s(160)
        self.page_font = (small if self.rows < 144 else
                          large if self.columns >= 480 else regular)

    def s(self, n):
        """Scale a length from the 320 by 160 controller layout.

        Args:
            n: Length in layout pixels.

        Returns:
            Length rounded to the nearest display pixel.
        """
        return (n * self.width + 160) // 320

    def x(self, n):
        """Map a layout coordinate to a display column.

        Args:
            n: Horizontal layout position.

        Returns:
            Column relative to the display's left edge.
        """
        return self.left + self.s(n)

    def y(self, n):
        """Map a layout coordinate to a display row.

        Args:
            n: Vertical layout position.

        Returns:
            Row relative to the display's top edge.
        """
        return self.top + self.s(n)

    def text(self, x, y, msg, color=TEXT, bg=BG, font=None):
        f = font or self.font
        self.d.text(f, msg, self.x(x) - len(msg)*f.WIDTH//2,
                    self.y(y) - f.HEIGHT//2, color, bg)

    def line(self, row, msg, color=TEXT):
        """Center one line of the status or diagnostics page.

        Args:
            row: Line number from zero through seven.
            msg: Text to fit inside the visible area.
            color: Foreground RGB565 color.
        """
        f = self.page_font
        if len(msg) * f.WIDTH > self.columns and f is large:
            f = regular
        msg = msg[:self.columns // f.WIDTH]
        y = (self.h - self.rows) // 2 + (2 * row + 1) * self.rows // 16
        self.d.text(f, msg, (self.w - len(msg)*f.WIDTH)//2,
                    y - f.HEIGHT//2, color, BG)

    def status(self, title, hint):
        self.d.fill(BG)
        self.line(1, "BLE GamePad", MINT)
        self.line(3, title)
        self.line(5, hint, GOLD)
        self.d.show()
        print(title, hint)

    def stick(self, x, y, dx, dy, click):
        s, d = self.s, self.d
        x, y = self.x(x), self.y(y)
        r = s(27)
        d.fill_circle(x, y, r, PANEL)
        d.circle(x, y, r, MINT if click else RIM)
        d.hline(x-r+1, y, 2*r-1, RIM)
        d.vline(x, y-r+1, 2*r-1, RIM)
        # Limit corner travel to the drawn gate.
        travel = s(19)
        span = max(32768, int((dx*dx + dy*dy)**0.5))
        cx = x + dx*travel//span
        cy = y + dy*travel//span
        d.fill_circle(cx, cy, s(7), GOLD if click else MINT)
        if click:
            d.circle(x, y, r-2, GOLD)

    def key(self, x, y, name, down, color=MINT, radius=12):
        d, s = self.d, self.s
        bg = color if down else PANEL
        d.fill_circle(self.x(x), self.y(y), s(radius), bg)
        d.circle(self.x(x), self.y(y), s(radius), color if not down else TEXT)
        self.text(x, y, name, BG if down else color, bg)

    def controls(self, p, rate):
        s, d = self.s, self.d
        d.fill(BG)
        for x, side, value, button in ((8, "L", p.lt, s3pad.LB), (210, "R", p.rt, s3pad.RB)):
            self.text(x+10, 11, side+"T", MUTED)
            start = max(self.x(x+24), self.x(x+10) + self.font.WIDTH + 1)
            length = self.x(x+102) - start
            d.fill_rect(start, self.y(7), length, s(8), RIM)
            fill = value*length//1023
            if fill:
                d.fill_rect(start, self.y(7), fill, s(8), MINT)
            bg = MINT if p.held(button) else PANEL
            d.fill_rect(self.x(x), self.y(23), s(102), s(16), bg)
            self.text(x+51, 31, side+"B", BG if bg == MINT else TEXT, bg)
        self.text(160, 12, "BLE", MINT)
        self.key(160, 38, "X", p.held(s3pad.XBOX), TEXT)
        self.key(131, 65, "V", p.held(s3pad.VIEW), BLUE)
        self.key(189, 65, "M", p.held(s3pad.MENU), BLUE)
        self.stick(46, 85, p.lx, p.ly, p.held(s3pad.LS))
        self.stick(202, 111, p.rx, p.ry, p.held(s3pad.RS))
        for x, y, name, bit, color in (
            (273, 58, "Y", s3pad.Y, GOLD), (245, 86, "X", s3pad.X, BLUE),
            (301, 86, "B", s3pad.B, PINK), (273, 114, "A", s3pad.A, MINT),
        ):
            self.key(x, y, name, p.held(bit), color)
        # The hat stays independent of the left stick's digital directions.
        d.fill_rect(self.x(109), self.y(104), s(16), s(16), PANEL)
        for x, y, hats in ((109,86,(8,1,2)), (127,104,(2,3,4)),
                           (109,122,(4,5,6)), (91,104,(6,7,8))):
            d.fill_rect(self.x(x), self.y(y), s(16), s(16), MINT if p.hat in hats else RIM)
        self.text(160, 151, "VIEW data  %4d/s" % rate, MUTED)

    def diagnostics(self, p, rate):
        self.d.fill(BG)
        data = p.last_report
        if data is None:
            return
        lx, ly, rx, ry, lt, rt, hat, buttons, _ = struct.unpack("<6HBHB", data)
        for i, line in enumerate((
            " ".join(v for v in (p.model or "GamePad", p.firmware or "RAW INPUT") if v),
            "L  %5d  %5d" % (lx, ly),
            "R  %5d  %5d" % (rx, ry),
            "LT %4d  RT %4d" % (lt, rt),
            "%04X  PAD %s" % (buttons, HATS[hat]),
            "%d  %d/s" % (p.reports, rate),
            "DROP %d BAD %d" % (p.dropped, p.invalid),
            "VIEW  controls",
        )):
            self.line(i, line, MINT if i == 0 else MUTED if i == 7 else TEXT)


def run(ui, pad):
    """Update the monitor as the driver connects and recovers.

    Args:
        ui: Screen for the board's display.
        pad: Gamepad owned by the caller.
    """
    details = False
    state = None
    last = since = time.ticks_ms()
    count, rate = pad.reports, 0
    while True:
        ready = pad.poll()
        now = time.ticks_ms()
        changed = state != pad.state
        if changed:
            previous, state = state, pad.state
            if state == "connecting":
                ui.status("Connecting", "Power on GamePad")
            elif state == "pairing":
                ui.status("Pairing", "Hold Pair button")
            elif state == "retry":
                ui.status(pad.error, "Retry in 3 seconds")
            elif state == "failed":
                ui.status(pad.error, "Ctrl-C to exit")
            elif state == "neutral":
                ui.status("Connected", "Release controls")
            if pad.connected and previous not in ("ready", "neutral"):
                print("Model", pad.model or "unknown", "firmware", pad.firmware or "unknown")
        if pad.pressed(s3pad.VIEW):
            details = not details
        elapsed = time.ticks_diff(now, since)
        if elapsed >= 1000:
            rate = (pad.reports-count)*1000//elapsed
            count, since = pad.reports, now
        if ready and (changed or time.ticks_diff(now, last) >= 33):
            last = now
            if details:
                ui.diagnostics(pad, rate)
            else:
                ui.controls(pad, rate)
            ui.d.show()
        time.sleep_ms(4)


def main():
    """Run the monitor and release the radio and display on exit."""
    d = tft_config.config(tft_config.WIDE)
    d.init()
    try:
        with s3pad.Gamepad(info=True) as pad:
            run(Screen(d), pad)
    finally:
        d.deinit()


if __name__ == "__main__":
    main()
