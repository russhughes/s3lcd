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
        self.d = lcd
        self.w, self.h = lcd.width(), lcd.height()
        self.font = small if self.h < 120 else large if self.w >= 480 else regular
        self.scale = min(self.w * 100 // 320, self.h * 100 // 160)
        self.offset = (self.h - self.s(160)) // 2

    def s(self, n):
        return (n * self.scale + 50) // 100

    def y(self, n):
        return self.offset + self.s(n)

    def text(self, x, y, msg, color=TEXT, bg=BG, font=None):
        f = font or self.font
        self.d.text(f, msg, self.s(x) - len(msg)*f.WIDTH//2,
                    self.y(y) - f.HEIGHT//2, color, bg)

    def status(self, title, hint):
        self.d.fill(BG)
        self.text(160, 28, "XBOX BLE", MINT)
        limit = self.w // self.font.WIDTH
        self.text(160, 73, title[:limit])
        self.text(160, 112, hint[:limit], GOLD)
        self.d.show()
        print(title, hint)

    def stick(self, x, y, dx, dy, click):
        s, d = self.s, self.d
        x, y = s(x), self.y(y)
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
        d.fill_circle(s(x), self.y(y), s(radius), bg)
        d.circle(s(x), self.y(y), s(radius), color if not down else TEXT)
        self.text(x, y, name, BG if down else color, bg)

    def controls(self, p, rate):
        s, d = self.s, self.d
        d.fill(BG)
        for x, side, value, button in ((8, "L", p.lt, s3pad.LB), (210, "R", p.rt, s3pad.RB)):
            self.text(x+10, 11, side+"T", MUTED)
            d.fill_rect(s(x+24), self.y(7), s(78), s(8), RIM)
            fill = value*s(78)//1023
            if fill:
                d.fill_rect(s(x+24), self.y(7), fill, s(8), MINT)
            bg = MINT if p.held(button) else PANEL
            d.fill_rect(s(x), self.y(23), s(102), s(16), bg)
            self.text(x+51, 31, side+"B", BG if bg == MINT else TEXT, bg)
        self.text(160, 12, "XBOX", MINT)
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
        d.fill_rect(s(109), self.y(104), s(16), s(16), PANEL)
        for x, y, hats in ((109,86,(8,1,2)), (127,104,(2,3,4)),
                           (109,122,(4,5,6)), (91,104,(6,7,8))):
            d.fill_rect(s(x), self.y(y), s(16), s(16), MINT if p.hat in hats else RIM)
        self.text(160, 151, "VIEW data  %4d/s" % rate, MUTED)

    def diagnostics(self, p, rate):
        self.d.fill(BG)
        data = p.last_report
        if data is None:
            return
        lx, ly, rx, ry, lt, rt, hat, buttons, _ = struct.unpack("<6HBHB", data)
        for i, line in enumerate((
            " ".join(v for v in (p.model or "XBOX", p.firmware or "RAW INPUT") if v),
            "L  %5d  %5d" % (lx, ly),
            "R  %5d  %5d" % (rx, ry),
            "LT %4d  RT %4d" % (lt, rt),
            "%04X  PAD %s" % (buttons, HATS[hat]),
            "%d  %d/s" % (p.reports, rate),
            "DROP %d BAD %d" % (p.dropped, p.invalid),
            "VIEW  controls",
        )):
            self.text(160, 10 + 20*i, line[:self.w//self.font.WIDTH],
                      MINT if i == 0 else MUTED if i == 7 else TEXT)


def run(ui, pad):
    details = False
    while True:
        if pad.remembered:
            ui.status("Connecting", "Power on Xbox")
        else:
            ui.status("Pairing", "Hold Pair to flash")
        try:
            if pad.remembered:
                pad.connect()
            else:
                pad.pair()
        except (RuntimeError, OSError) as exc:
            ui.status(str(exc), "Retry in 3 seconds")
            time.sleep_ms(3000)
            continue
        ui.status("Connected", "Release controls")
        print("Model", pad.model or "unknown", "firmware", pad.firmware or "unknown")
        last = since = time.ticks_ms()
        count, rate = pad.reports, 0
        waiting = True
        while pad.connected:
            ready = pad.poll()
            now = time.ticks_ms()
            if pad.pressed(s3pad.VIEW):
                details = not details
            elapsed = time.ticks_diff(now, since)
            if elapsed >= 1000:
                rate = (pad.reports-count)*1000//elapsed
                count, since = pad.reports, now
            if not ready:
                if not waiting:
                    ui.status("Connected", "Release controls")
                waiting = True
            elif waiting or time.ticks_diff(now, last) >= 33:
                waiting, last = False, now
                if details:
                    ui.diagnostics(pad, rate)
                else:
                    ui.controls(pad, rate)
                ui.d.show()
            time.sleep_ms(4)
        ui.status("Disconnected", "Retry in 3 seconds")
        time.sleep_ms(3000)


def main():
    d = tft_config.config(tft_config.WIDE)
    pad = s3pad.Gamepad(persist=True, info=True)
    d.init()
    try:
        run(Screen(d), pad)
    finally:
        try:
            pad.close()
        finally:
            d.deinit()


if __name__ == "__main__":
    main()
