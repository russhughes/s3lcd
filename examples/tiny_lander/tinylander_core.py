# Copyright (c) 2026 Russ Hughes
# SPDX-License-Identifier: MIT

"""Flight physics, rendering and input loop shared by the TinyLander launchers."""

import math
import random
import s3lcd
import utime
import vga1_8x8 as font

HUD_HEIGHT = font.HEIGHT + 4
FRAME_MS = 60
BUTTON_POLL_MS = 20
DEMO_PAUSE_MS = 2000

# Reserve enough fuel for braking and descent on long approaches.
DEMO_MAX_CRUISE_TICKS = 200
DEMO_BRAKE_TICKS = 20
DEMO_PORTRAIT_BRAKE_TICKS = 14
DEMO_BRAKE_TILT = 6
DEMO_HOVER_DEPTH = 38  # Measured from the top in ticks of cruise travel.

# Fixed-point motion keeps ten fractional bits between pixels.
SCALE = 1024

# Launch position as fractions of screen width and height.
START_X = 0.13
START_Y = 0.24

# Acceleration in screen heights per tick squared.
GRAVITY = 0.0003
THRUST = 0.0008

# Speeds in screen heights per tick.
START_VX = 0.0074
MAX_SPEED = 0.0222
SAFE_VX = 1 / 300
SAFE_VY = 0.0052

HALF_TURN = 32
TURN = math.pi / HALF_TURN
SAFE_TILT = 2  # heading steps from upright
FUEL = 160
PAD_DROP = 4
PAD_BLEND = 10
PIXELS_PER_STAR = 720
FLAME_MIN = 11
FLAME_MAX = 14
SHIP_RADIUS = max(12, FLAME_MAX)
BURST_FRAMES = 20

AMBER = s3lcd.color565(255, 200, 0)
ORANGE = s3lcd.color565(255, 128, 0)
STAR = s3lcd.color565(64, 136, 144)
BURST_COLORS = (s3lcd.WHITE, s3lcd.YELLOW, ORANGE, s3lcd.RED)

# The first two paths are the footplates. All paths share the same pivot.
SHIP = (
    ((-9, 8), (-5, 8)),
    ((5, 8), (9, 8)),
    ((-7, 8), (-4, 2), (4, 2), (7, 8)),
    ((-5, 2), (-5, -4), (-2, -7), (2, -7), (5, -4), (5, 2), (-5, 2)),
    ((-2, 2), (-3, 5), (3, 5), (2, 2)),
    ((-2, -3), (2, -3)),
)


# Juan Gallostra's 2016 article inspired the terrain generator.
# This version uses recursive midpoint displacement and adds a landing pad.
# https://bitesofcode.wordpress.com/2016/12/23/landscape-generation-using-midpoint-displacement/
# https://github.com/juangallostra/Landscape-generator
def make_terrain(width, height, pad_width):
    """Return the ground height at each column and the pad's left edge."""
    # A portrait display may have more rows than a byte can hold.
    ground = bytearray(width + 1) if height <= 256 else [0] * (width + 1)
    # Leave room below the HUD for a full rotation, including the flame.
    first_ground_row = hud_height(width) + 2 * SHIP_RADIUS + 1
    ridge_top = max(50, first_ground_row, round(height * 0.47))
    ground[0] = ground[width] = round(height * 0.74)

    def displace(left, right, spread):
        """Split each span at a random height, reducing the spread each time."""
        if right - left <= 1:
            return
        mid = (left + right) // 2
        y = (ground[left] + ground[right]) // 2
        y += random.randint(-spread, spread)
        ground[mid] = max(ridge_top, min(height - 4, y))
        displace(left, mid, max(1, spread * 3 // 5))
        displace(mid, right, max(1, spread * 3 // 5))

    displace(0, width, round(height * 0.29))
    pad = random.randint(round(width * 0.27), width - pad_width - PAD_BLEND)
    # Slope away from both ends so level ground cannot extend the pad.
    level = min(ground[pad + pad_width // 2], height - 1 - PAD_DROP)
    for edge, direction in ((pad, -1), (pad + pad_width - 1, 1)):
        for i in range(1, PAD_DROP + 1):
            ground[edge + direction * i] = level + i

        # Blend the foot of the slope back into the original terrain.
        foot = edge + direction * PAD_DROP
        span = PAD_BLEND - PAD_DROP
        rise = ground[foot + direction * span] - ground[foot]
        for i in range(1, span):
            ground[foot + direction * i] = ground[foot] + rise * i // span
    for x in range(pad, pad + pad_width):
        ground[x] = level
    return ground, pad


def pixel(value):
    """Round a fixed-point distance to the nearest display pixel."""
    return (value + SCALE // 2) // SCALE


# Each pair represents a unit vector scaled to fixed-point coordinates.
DIRECTIONS = [(round(math.cos(i * TURN) * SCALE),
               round(math.sin(i * TURN) * SCALE))
              for i in range(2 * HALF_TURN)]


def rotate(path, heading):
    """Rotate pixel coordinates using a precomputed direction."""
    cosine, sine = DIRECTIONS[heading % len(DIRECTIONS)]
    return [(pixel(x * cosine - y * sine), pixel(x * sine + y * cosine))
            for x, y in path]


def outline(tft, x, y, path, color):
    """Connect the points of a path relative to the screen position (x, y)."""
    points = iter(path)
    a, b = next(points)
    for c, d in points:
        tft.line(x + a, y + b, x + c, y + d, color)
        a, b = c, d


def hull_profile(shape):
    """Return the lowest pixel in each ship column for collision checks."""
    bottom = {}
    for path in shape:
        for (x, y), (end_x, end_y) in zip(path, path[1:]):
            # Step along the longer axis, just as s3lcd line drawing does.
            steep = abs(end_y - y) > abs(end_x - x)
            if steep:
                x, y, end_x, end_y = y, x, end_y, end_x
            if x > end_x:
                x, y, end_x, end_y = end_x, end_y, x, y

            width = end_x - x
            rise = abs(end_y - y)
            step = 1 if y < end_y else -1
            error = width // 2
            for column in range(x, end_x + 1):
                dx, dy = (y, column) if steep else (column, y)
                bottom[dx] = max(bottom.get(dx, dy), dy)
                error -= rise
                if error < 0:
                    y += step
                    error += width
    return list(bottom.items())


def ship_views():
    """Build each outline and collision profile once for all flights."""
    # Many rotations share the same pixel coordinates. Keep one tuple per
    # point so the lookup table fits comfortably in the microcontroller heap.
    points = {}
    views = []
    for heading in range(len(DIRECTIONS)):
        shape = [rotate(path, heading) for path in SHIP]
        profile = hull_profile(shape)
        for path in shape + [profile]:
            for i, point in enumerate(path):
                path[i] = points.setdefault(point, point)
        views.append((shape, profile))
    return views


VIEWS = ship_views()


class Flight:
    """Track the terrain, ship motion and outcome of one landing attempt."""

    def __init__(self, width=240, height=135):
        """Convert the flight settings to screen pixels once per game."""
        if width < 128 or height < 80:
            raise ValueError("TinyLander needs at least 128 columns and 80 rows")
        self.width = width
        self.height = height
        # Leave room for both feet and a little drift on narrow displays.
        self.pad_width = max(30, width // 6)

        self.wrap = width * SCALE
        self.ceiling = (hud_height(width) + SHIP_RADIUS) * SCALE
        self.start_x = round(width * START_X) * SCALE
        self.start_y = max(self.ceiling, round(height * START_Y) * SCALE)

        # Scale both axes by height so thrust stays aligned with the nose.
        units = height * SCALE
        self.gravity = round(units * GRAVITY)
        self.start_vx = round(units * START_VX)
        self.max_speed = round(units * MAX_SPEED)
        self.safe_vx = round(units * SAFE_VX)
        self.safe_vy = round(units * SAFE_VY)
        self.safe_tilt = SAFE_TILT
        thrust = height * THRUST
        self.burns = [(round(sine * thrust), -round(cosine * thrust))
                      for cosine, sine in DIRECTIONS]
        self.reset()

    def ease_round_flights(self):
        """Apply the round panel settings once, before the first player reset."""
        self.pad_width = max(42, self.pad_width)
        self.start_vx = round(self.start_vx * 0.75)
        self.safe_vx = round(self.safe_vx * 1.3)
        self.safe_vy = round(self.safe_vy * 1.3)
        self.safe_tilt = 3

    def reset(self):
        """Launch with full fuel over fresh terrain using the same settings."""
        self.ground, self.pad = make_terrain(
            self.width, self.height, self.pad_width)
        self.x = self.start_x
        self.y = self.start_y
        self.vx = self.start_vx
        self.vy = 0
        self.set_heading(0)
        self.fuel = FUEL
        self.burning = False
        self.throttle = 0
        self.state = 'flying'
        self.burst = 0
        self.altitude = self.clearance()

    def prepare_descent(self):
        """Start directly above the pad on a one-button board."""
        self.x = (self.pad + self.pad_width // 2) * SCALE
        self.vx = 0
        self.altitude = self.clearance()

    def prepare_demo(self):
        """Start closer to distant pads so the pilot can finish on one tank."""
        target = (self.pad + self.pad_width // 2) * SCALE
        reach = DEMO_MAX_CRUISE_TICKS * self.start_vx
        self.x = max(self.start_x, target - reach)
        self.altitude = self.clearance()

    def set_heading(self, heading):
        """Rotate the ship and its collision profile in steps from upright."""
        # Count turns as integers so returning upright is exact.
        self.heading = (heading + HALF_TURN) % (2 * HALF_TURN) - HALF_TURN
        self.shape, self.profile = VIEWS[self.heading]
        self.ax, self.ay = self.burns[self.heading]
        self.nozzle = rotate(((-2, 6), (2, 6)), self.heading)

    def clearance(self):
        """Return the smallest vertical gap in pixels, with zero at contact."""
        x = pixel(self.x)
        y = pixel(self.y)
        gap = self.height
        for dx, dy in self.profile:
            gap = min(gap, self.ground[(x + dx) % self.width] - y - dy)
        # Adjacent pixels touch. Count only empty rows between them.
        return gap - 1

    def safe_horizontal_speed(self):
        """Limit drift in either direction at touchdown."""
        return abs(self.vx) <= self.safe_vx

    def safe_vertical_speed(self):
        """A touchdown must be level or descending at a safe speed."""
        return 0 <= self.vy <= self.safe_vy

    def safe_landing(self):
        """Check speed, tilt and the position of both feet at touchdown."""
        if not self.safe_horizontal_speed() or not self.safe_vertical_speed():
            return False
        if abs(self.heading) > self.safe_tilt:
            return False

        pad_end = self.pad + self.pad_width
        lowest = 0
        for foot in self.shape[:2]:
            for dx, dy in foot:
                if not self.pad <= pixel(self.x) + dx < pad_end:
                    return False
                lowest = max(lowest, dy)
        return pixel(self.y) + lowest >= self.ground[self.pad] - 1

    def step(self, left, right, thrust=None):
        """Advance one tick with boolean or fractional thrust. None uses both buttons."""
        if self.state != 'flying':
            return

        self.update_velocity(left, right, thrust)
        self.move()
        if self.altitude <= 0:
            self.touchdown()

    def update_velocity(self, left, right, thrust):
        """Turn first so a simultaneous burn uses the new heading."""
        turn = int(right) - int(left)
        if turn:
            self.set_heading(self.heading + turn)

        if thrust is None:
            thrust = left and right
        self.throttle = min(self.fuel, thrust)
        self.burning = self.throttle > 0
        self.vy += self.gravity
        if self.burning:
            self.fuel -= self.throttle
            self.vx += round(self.ax * self.throttle)
            self.vy += round(self.ay * self.throttle)
        self.vx = max(-self.max_speed, min(self.max_speed, self.vx))
        self.vy = max(-self.max_speed, min(self.max_speed, self.vy))

    def move(self):
        """Advance to the first ground contact or the end of this tick."""
        # Sample at most one pixel apart. Measuring from the start keeps
        # integer division from losing part of the last step.
        speed = max(abs(self.vx), abs(self.vy))
        steps = max(1, (speed + SCALE - 1) // SCALE)
        x, y, dy = self.x, self.y, self.vy
        for i in range(1, steps + 1):
            self.x = (x + self.vx * i // steps) % self.wrap
            self.y = y + dy * i // steps
            if self.y < self.ceiling:
                self.y = self.ceiling
                self.vy = 0
            self.altitude = self.clearance()
            if self.altitude <= 0:
                return

    def touchdown(self):
        """Stop the engine and settle the feet after a safe landing."""
        self.burning = False
        self.throttle = 0
        if not self.safe_landing():
            self.state = 'crashed'
            return

        self.state = 'landed'
        self.set_heading(0)
        self.y = (pixel(self.y) + self.clearance()) * SCALE
        self.altitude = 0


def draw_ship(tft, x, y, flight):
    """Draw the lander and its exhaust or the current explosion frame."""
    if flight.state == 'crashed':
        age = flight.burst
        color = BURST_COLORS[age * len(BURST_COLORS) // BURST_FRAMES]
        top = hud_height(flight.width)
        for i in range(8):
            heading = i * len(DIRECTIONS) // 8
            cosine, sine = DIRECTIONS[heading]
            dx = pixel(cosine * (age + 1))
            dy = pixel(sine * (age + 1))
            spin = (heading + age * 4) % len(DIRECTIONS)
            cosine, sine = DIRECTIONS[spin]
            sx, sy = pixel(2 * cosine), pixel(2 * sine)
            if y + dy - abs(sy) >= top:
                tft.line(x + dx - sx, y + dy - sy, x + dx + sx, y + dy + sy,
                         color)
        return

    if flight.burning:
        length = FLAME_MIN + int(flight.fuel) % (FLAME_MAX - FLAME_MIN + 1)
        length = 7 + round((length - 7) * flight.throttle)
        cosine, sine = DIRECTIONS[flight.heading]
        tip_x = x + pixel(-length * sine)
        tip_y = y + pixel(length * cosine)
        color = ORANGE if length % 2 else s3lcd.YELLOW
        for dx, dy in flight.nozzle:
            tft.line(x + dx, y + dy, tip_x, tip_y, color)
    for path in flight.shape:
        outline(tft, x, y, path, s3lcd.WHITE)


def hud_height(width):
    """Use two rows when the four instruments cannot fit side by side."""
    return HUD_HEIGHT if width >= 20 * font.WIDTH else 2 * HUD_HEIGHT


class Display:
    """Compose each complete frame before sending it to the display."""

    def __init__(self, tft, demo_only=False, round_panel=False):
        self.demo_only = demo_only
        self.action = "PRESS"
        self.tft = tft
        # Inscribe the complete flight area in the round panel.
        self.round_panel = round_panel
        self.offset = tft.width() * 37 // 240 if round_panel else 0
        self.width = tft.width() - 2 * self.offset
        self.height = tft.height() - 2 * self.offset

        self.demo = False
        self.hud_height = hud_height(self.width)
        self.compact = self.hud_height == HUD_HEIGHT and self.width < 22 * font.WIDTH

        if self.hud_height == HUD_HEIGHT:
            altitude_width = (3 if self.compact and self.height <= 100 else 4) * font.WIDTH
            speed_width = 6 * font.WIDTH - (4 if self.compact else 0)
            used = 4 * font.WIDTH + altitude_width + 2 * speed_width
            gap = (self.width - used) // 4
            fuel = gap // 2
            altitude = fuel + 4 * font.WIDTH + gap
            vx = altitude + altitude_width + gap
            vy = vx + speed_width + gap
            self.positions = ((fuel, 2), (altitude, 2), (vx, 2), (vy, 2))
        else:
            gap = (self.width - 12 * font.WIDTH) // 3
            right = 2 * gap + 6 * font.WIDTH
            self.positions = ((gap, 2), (right, 2),
                              (gap, HUD_HEIGHT + 2), (right, HUD_HEIGHT + 2))

    def start(self, flight, demo=False):
        """Generate a star field and draw the first frame of a new flight."""
        self.demo = demo
        self.demo_frame = 0
        self.stars = []
        for i in range(self.width * self.height // PIXELS_PER_STAR):
            x = random.randrange(self.width)
            y = random.randint(self.hud_height, flight.ground[x] - 5)
            self.stars.append((x, y, s3lcd.WHITE if i % 6 == 0 else STAR))
        self.update(flight)

    def countdown(self, flight, wait=utime.sleep_ms):
        """Draw the three countdown digits before the first player flight.

        Args:
            flight: Flight to draw behind the digits.
            wait: Delay function accepting milliseconds.
        """
        size = min(self.width, self.height) // 10
        x = self.width // 2 - size // 2
        y = (self.height + self.hud_height) // 2 - size
        # Trace each digit on a grid one unit wide and two units tall.
        digits = (
            ((0, 0), (1, 0), (1, 1), (0, 1), (1, 1), (1, 2), (0, 2)),
            ((0, 0), (1, 0), (1, 1), (0, 1), (0, 2), (1, 2)),
            ((0, 1), (1, 0), (1, 2)),
        )
        x += self.offset
        y += self.offset
        for digit in digits:
            self.draw(flight)
            self.tft.fill_rect(x, y, size + 1, 2 * size + 1, s3lcd.BLACK)
            for (a, b), (c, d) in zip(digit, digit[1:]):
                self.tft.line(x + a * size, y + b * size,
                              x + c * size, y + d * size, AMBER)
            self.tft.show()
            wait(1000)

    def background(self, flight):
        """Draw the sky, terrain and landing pad into the current buffer."""
        self.tft.fill(s3lcd.BLACK)
        o = self.offset
        for x, y, color in self.stars:
            self.tft.pixel(x + o, y + o, color)

        ground = flight.ground
        pad = flight.pad
        for x in range(self.width):
            if not pad <= x < pad + flight.pad_width:
                y = ground[x]
                end = max(ground[(x - 1) % self.width], ground[x + 1], y)
                self.tft.vline(x + o, y + o, end - y + 1, s3lcd.CYAN)

        level = ground[pad]
        self.tft.hline(pad + o, level + o, flight.pad_width, s3lcd.GREEN)
        for x in (pad, pad + flight.pad_width - 1):
            self.tft.vline(x + o, level + o, PAD_DROP, s3lcd.GREEN)

    def text(self, position, message, color):
        x, y = position
        self.tft.text(font, message, x + self.offset, y + self.offset, color, s3lcd.BLACK)

    def speed(self, position, label, speed, limit, safe):
        """Fit the signed speed into six characters at either precision."""
        sign = '-' if speed < 0 else '+'
        hundredths = pixel(abs(speed) * 100)
        if abs(speed) > limit:
            # Keep the first overspeed reading distinct from the safe limit.
            hundredths = max(hundredths, pixel(limit * 100) + 1)
        elif not safe:
            hundredths = max(1, hundredths)

        if hundredths < 1000:
            number = '%d.%02d' % (hundredths // 100, hundredths % 100)
        else:
            tenths = pixel(abs(speed) * 10)
            number = '%d.%d' % (tenths // 10, tenths % 10)
        color = s3lcd.GREEN if safe else s3lcd.RED
        if self.compact:
            # Give the decimal point four pixels and use the rest for field spacing.
            whole, fraction = number.split('.')
            x, y = position
            self.text(position, label + sign + whole, color)
            x += (2 + len(whole)) * font.WIDTH
            self.tft.fill_rect(x + self.offset + 1, y + self.offset + font.HEIGHT - 3, 2, 2, color)
            self.text((x + 4, y), fraction, color)
        else:
            self.text(position, label + sign + number, color)

    def banner(self, message, color):
        """Replace the instrument strip with a centered message."""
        self.tft.fill_rect(self.offset, self.offset, self.width, self.hud_height, s3lcd.BLACK)
        if message:
            x = (self.width - len(message) * font.WIDTH) // 2
            self.text((x, 2), message, color)

    def instruments(self, flight):
        """Show the start prompt, flight instruments or touchdown result."""
        if flight.state == 'flying':
            if self.demo:
                # Show the prompt for two seconds out of every five.
                phase = self.demo_frame
                self.demo_frame = (phase + 1) % (5000 // FRAME_MS)
                if phase < 2000 // FRAME_MS:
                    if self.demo_only:
                        prompt = 'DEMO'
                    elif self.width >= 19 * font.WIDTH:
                        prompt = 'DEMO ' + self.action + ' TO START'
                    else:
                        prompt = self.action + ' TO START'
                    self.banner(prompt, AMBER)
                    return

            fuel, altitude, vx, vy = self.positions
            percent = int(flight.fuel * 100 // FUEL)
            if flight.fuel and not percent:
                percent = 1
            self.text(fuel, 'F%d' % percent, AMBER)
            self.text(altitude, 'A%d' % flight.altitude, AMBER)
            self.speed(vx, 'X', flight.vx, flight.safe_vx,
                       flight.safe_horizontal_speed())
            self.speed(vy, 'Y', flight.vy, flight.safe_vy,
                       flight.safe_vertical_speed())
        elif flight.state == 'landed':
            prompt = self.action + (' TO START' if self.demo else ' TO RETRY')
            self.banner('DEMO' if self.demo_only else prompt, s3lcd.GREEN)
            message = 'LANDED'
            x = (self.width - len(message) * font.WIDTH) // 2
            y = HUD_HEIGHT + 2
            self.text((x, y), message, s3lcd.GREEN)
        else:
            message = 'CRASH'
            if flight.burst == BURST_FRAMES - 1 and not self.demo_only:
                action = 'START' if self.demo else 'RETRY'
                prompt = '  ' + self.action + ' TO ' + action
                if (len(message) + len(prompt)) * font.WIDTH > self.width:
                    prompt = '  ' + action
                message += prompt
            self.banner(message, s3lcd.RED)

    def update(self, flight):
        self.draw(flight)
        self.tft.show()

    def draw(self, flight):
        """Redraw both sides of the seam when the ship crosses an edge."""
        self.background(flight)
        x, y = pixel(flight.x), pixel(flight.y)
        radius = flight.burst + 3 if flight.state == 'crashed' else SHIP_RADIUS
        o = self.offset
        draw_ship(self.tft, x + o, y + o, flight)
        if x < radius:
            draw_ship(self.tft, x + o + self.width, y + o, flight)
        elif x + radius >= self.width:
            draw_ship(self.tft, x + o - self.width, y + o, flight)
        if o:
            # Hide the overflow of both copies at the wrap seam.
            cx = self.tft.width() // 2
            top = o // 2 - 1
            bottom = self.tft.height() - o // 2 - 5
            self.tft.fill_rect(0, 0, o, self.tft.height(), s3lcd.BLACK)
            self.tft.fill_rect(o + self.width, 0, o, self.tft.height(), s3lcd.BLACK)
            if self.demo or flight.state != 'flying':
                self.tft.text(font, "TinyLander", cx - 40, top, STAR)
            else:
                self.tft.text(font, "THR", cx - 40, top, AMBER)
                self.tft.rect(cx - 10, top, 50, 8, STAR)
                power = round(48 * flight.throttle)
                if power:
                    self.tft.fill_rect(cx - 9, top + 1, power, 6, ORANGE)
                self.tft.hline(cx - 30, bottom, 61, STAR)
                self.tft.vline(cx, bottom - 5, 11, s3lcd.WHITE)
                turn = flight.heading
                self.tft.fill_circle(cx + max(-30, min(30, turn * 3)), bottom, 3,
                                     s3lcd.GREEN if abs(turn) <= flight.safe_tilt else AMBER)
        self.instruments(flight)


def demo_step(flight):
    """Fly toward the pad using the same two inputs as a player."""
    target = (flight.pad + flight.pad_width // 2) * SCALE
    distance = target - flight.x
    drop = flight.ground[flight.pad] * SCALE - flight.y
    cruise = flight.start_vx
    portrait = flight.height > flight.width

    # On a short portrait approach there is less time to drift after braking.
    brake = DEMO_BRAKE_TICKS * cruise
    if portrait:
        brake = DEMO_PORTRAIT_BRAKE_TICKS * cruise + drop // 13
    if distance > brake and flight.vx == cruise:
        burn = flight.y > DEMO_HOVER_DEPTH * cruise and flight.vy > 0
        flight.step(burn, burn)
    elif flight.vx > cruise // 20:
        # Tilt left, then hold both buttons to brake.
        flight.step(True, flight.heading <= -DEMO_BRAKE_TILT)
    elif flight.heading < 0:
        # Correct excess drift just before leveling off.
        ticks = 2 * drop // cruise + 12
        trim = (portrait and flight.heading == -1
                and flight.vx * ticks > distance + cruise)
        flight.step(trim, True)
    else:
        burn = flight.vy > cruise // 2
        flight.step(burn, burn)


def play(display, buttons, controller=None):
    """Show demo flights until a button starts the first player flight."""
    animation_wait = getattr(controller, "wait_animation", utime.sleep_ms)

    def pressed():
        if controller:
            return controller.start(display.tft)
        for button in buttons:
            if not button.value():
                return True
        return False

    def wait_for_tap(ms):
        """Use idle time between demo frames to catch brief hardware events."""
        if controller and hasattr(controller, "wait_tap"):
            return controller.wait_tap(ms)
        utime.sleep_ms(ms)
        return False

    def fly(demo):
        """Run one flight and return early on a demo start request."""
        while flight.state == 'flying':
            start = utime.ticks_ms()
            if demo:
                if pressed():
                    return True
                demo_step(flight)
            elif controller:
                flight.step(*controller.sample(display.tft))
            elif len(buttons) == 1:
                flight.step(False, False, not buttons[0].value())
            else:
                burn = not buttons[2].value() if len(buttons) == 3 else None
                flight.step(not buttons[0].value(), not buttons[1].value(), burn)
            display.update(flight)
            elapsed = utime.ticks_diff(utime.ticks_ms(), start)
            delay = max(0, FRAME_MS - elapsed)
            if demo:
                if wait_for_tap(delay):
                    return True
            elif isinstance(controller, WheelControls):
                controller.wait(delay)
            else:
                utime.sleep_ms(delay)

        if flight.state == 'crashed':
            for age in range(1, BURST_FRAMES):
                if demo and pressed():
                    return True
                flight.burst = age
                display.update(flight)
                if demo:
                    if wait_for_tap(FRAME_MS):
                        return True
                else:
                    animation_wait(FRAME_MS)

        if demo:
            for _ in range(DEMO_PAUSE_MS // BUTTON_POLL_MS):
                if pressed() or wait_for_tap(BUTTON_POLL_MS):
                    return True
        return False

    flight = Flight(display.width, display.height)
    while not pressed():
        flight.prepare_demo()
        display.start(flight, demo=True)
        if fly(True):
            break
        flight.reset()

    if display.round_panel:
        flight.ease_round_flights()
    first_game = True
    while True:
        flight.reset()
        if not controller and len(buttons) == 1:
            flight.prepare_descent()
        display.start(flight)
        # Consume the start or retry press before accepting flight controls.
        while pressed():
            utime.sleep_ms(BUTTON_POLL_MS)
        if controller:
            controller.prepare(display.tft)
        if first_game:
            display.countdown(flight, animation_wait)
            if isinstance(controller, WheelControls):
                controller.prepare(display.tft)
            first_game = False
        fly(False)

        # Thrust at impact must not skip the result screen.
        while pressed():
            utime.sleep_ms(BUTTON_POLL_MS)
        while not pressed():
            if wait_for_tap(BUTTON_POLL_MS):
                break


class WheelControls:
    """Use the T-Embed wheel for heading and its switch for launch and thrust."""

    action = "PRESS"

    def __init__(self):
        from tft_rotary import Rotary
        self.wheel = Rotary()
        self.steps = 0
        self.burn = False

    def start(self, display):
        """Discard turns outside flight and report the debounced switch."""
        return self.wheel.read()[1]

    def wait_tap(self, ms):
        """Poll the switch between demo frames to catch a brief press."""
        return self.wait(ms, True)

    def wait(self, ms, demo=False):
        """Accumulate turns and short burns between physics ticks."""
        start = utime.ticks_ms()
        remaining = ms
        while remaining > 0:
            steps, down = self.wheel.read()
            if demo:
                if down:
                    return True
            else:
                self.steps += steps
                self.burn = self.burn or down
            utime.sleep_ms(min(5, remaining))
            remaining = ms - utime.ticks_diff(utime.ticks_ms(), start)
        return False

    def prepare(self, display):
        """Discard wheel motion from the countdown or the previous flight."""
        self.wheel.read()
        self.steps = 0
        self.burn = False

    def sample(self, display):
        """Apply every detent, including turns made while holding thrust."""
        steps, down = self.wheel.read()
        steps += self.steps
        burn = down or self.burn
        self.steps = 0
        self.burn = False
        return max(0, -steps), max(0, steps), burn

    def close(self):
        self.wheel.deinit()


def controls():
    """Read s3lcd board pins, ignoring unused inputs represented by zero."""
    try:
        import tft_buttons
    except ImportError:
        return ()

    board = tft_buttons.Buttons()
    left = getattr(board, 'left', None)
    right = getattr(board, 'right', None)
    if left and right and left != right:
        thrust = getattr(board, 'thrust', None)
        return (left, right, thrust) if thrust else (left, right)
    button = getattr(board, 'button', None) or left or right
    if button and getattr(board, 'boot', None):
        return board.boot, button
    return (button,) if button else ()


def main(rotation=None, buttons=None, controller=None):
    """Use board controls, one to three active-low pins, () for demo or a controller."""
    import tft_config

    waveshare = getattr(tft_config, "BOARD", None) == "esp32-s3-lcd-1.28"
    round_panel = waveshare or getattr(tft_config, "ROUND", False)
    if rotation is None:
        rotation = tft_config.WIDE
    use_tilt = waveshare and buttons is None and controller is None and rotation == 0
    use_wheel = (getattr(tft_config, "BOARD", None) == "t-embed" and
                 buttons is None and controller is None)
    if controller is not None or use_wheel:
        buttons = ()
    elif buttons is None:
        buttons = controls()
    if len(buttons) > 3:
        raise ValueError("Supply up to three active-low buttons")
    for i, pin in enumerate(buttons):
        if not callable(getattr(pin, 'value', None)) or pin in buttons[:i]:
            raise ValueError("Use distinct active-low button inputs")

    if getattr(tft_config, "BOARD", None) == "t-rgb" and rotation == 0:
        # Every frame is redrawn, so draw directly into the idle RGB buffer.
        tft = tft_config.config(rotation=rotation, zero_copy=True)
    else:
        tft = tft_config.config(rotation=rotation)
    tft.init()
    try:
        if use_wheel:
            controller = WheelControls()
        elif use_tilt and len(buttons) == 1:
            try:
                from tft_tilt import FlightTilt
                controller = FlightTilt(buttons[0])
            except (ImportError, OSError, ValueError) as error:
                print("Tilt unavailable, using one-button descent:", error)
        display = Display(tft, not buttons and not controller, round_panel)
        if controller:
            display.action = controller.action
        try:
            play(display, buttons, controller)
        except OSError as error:
            if not use_tilt or not controller or not controller.failed:
                raise
            print("Tilt failed, restarting in one-button mode:", error)
            display.action = "BOOT"
            play(display, buttons)
    finally:
        try:
            if controller:
                controller.close()
        finally:
            tft_config.deinit(tft)
