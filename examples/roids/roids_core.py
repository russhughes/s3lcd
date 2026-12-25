"""Shared Roids game loop for buttons, tilt and Xbox controls."""

import math
import random
import utime
import s3lcd
import tft_config


def disk_point(center, radius, avoid=None, clearance=40):
    """Choose a visible location, optionally outside the ship's launch zone."""
    while True:
        dx = random.randint(-radius, radius)
        dy = random.randint(-radius, radius)
        if dx * dx + dy * dy <= radius * radius:
            x, y = center + dx, center + dy
            if avoid is None or (x - avoid.x)**2 + (y - avoid.y)**2 >= clearance**2:
                return x, y


def wrap_disk(x, y, center, radius):
    """Cross the circular rim to the opposite side, retaining inward travel."""
    dx, dy = x - center, y - center
    distance2 = dx * dx + dy * dy
    if distance2 <= radius * radius:
        return x, y
    distance = math.sqrt(distance2)
    scale = (distance - 2 * radius + 1) / distance
    return center + int(dx * scale), center + int(dy * scale)


def main(buttons=None, speed=None):
    """Play Roids at the requested motion speed.

    Args:
        buttons: Optional active-low controls in place of board pins.
        speed: Fraction of original speed from 0.25 to 1.0. Defaults to
            tft_config.ROIDS_SPEED or a value based on display size.
    """
    if speed is None:
        speed = getattr(tft_config, "ROIDS_SPEED", None)
    if speed is not None and not 0.25 <= speed <= 1:
        raise ValueError("speed must be between 0.25 and 1.0")

    if buttons is None:
        import tft_buttons
        buttons = tft_buttons.Buttons()
        poll = None
    else:
        poll = getattr(buttons, "poll", None)
    if getattr(tft_config, "BOARD", None) == "t-rgb" or getattr(buttons, "guition", False):
        # Preserve unchanged pixels when swapping the two RGB buffers.
        tft = tft_config.config(0, dirty_tracking=True)
    else:
        tft = tft_config.config(tft_config.WIDE)

    class Poly():
        '''
        Poly class to keep track of a polygon based sprite
        '''

        def __init__(
                self,
                # list (x,y) tuples of convex polygon, must be closed
                polygon,
                x=None,             # x location of polygon
                y=None,             # y location of polygon
                v_x=None,           # velocity in x axis
                v_y=None,           # velocity in y axis
                angle=None,         # angle in radians polygon is facing
                spin=None,          # spin in radians per frame_time
                scale=None,         # scale factor for polygon
                radius=None,        # radius of polygon for collision detection
                max_velocity=10,    # max velocity of polygon
                counter=0):

            # scale the polygon if scale was given
            self.polygon = (
                polygon if scale is None else [(int(scale*x[0]), int(scale*x[1])) for x in polygon])

            # if no location given assign a random location
            self.x = random.randrange(width) if x is None else x
            self.y = random.randrange(height) if y is None else y
            if round_panel:
                # Include the farthest rotated vertex and a small bezel margin.
                extent = max(a*a + b*b for a, b in self.polygon)
                self.limit = center - 2 - math.ceil(math.sqrt(extent))

            # set angle if given
            self.angle = float(0) if angle is None else angle

            # set random spin unless one was given
            self.spin = random.randint(-3, 3) / 16 if spin is None else spin

            # set random velocity unless one was given
            self.velocity_x = random.uniform(
                0.50, 0.99)*6-3 + 0.75 if v_x is None else v_x
            self.velocity_y = random.uniform(
                0.50, 0.99)*6-3 + 0.75 if v_y is None else v_y

            # set radius, max_velocity and radius counter
            self.radius = radius
            self.max_velocity = max_velocity
            self.counter = counter
            self.rest_x = self.rest_y = 0.0

        def rotate(self, rad):
            '''
            Rotate polygon in radians
            '''
            self.angle = (self.angle + rad) % rad_max

        def move(self, speed=1):
            '''
            Rotate and move polygon velocity distance.
            '''
            if self.spin != 0:
                self.rotate(self.spin * speed)

            dx, dy = int(self.velocity_x), int(self.velocity_y)
            if speed < 1:
                # Carry fractions forward so slow objects keep moving.
                self.rest_x += dx * speed
                self.rest_y += dy * speed
                dx, dy = int(self.rest_x), int(self.rest_y)
                self.rest_x -= dx
                self.rest_y -= dy
            self.x += dx
            self.y += dy
            if round_panel:
                self.x, self.y = wrap_disk(self.x, self.y, center, self.limit)
            else:
                self.x %= width
                self.y %= height

        def draw(self, color):
            '''
            Draw the polygon
            '''
            tft.polygon(self.polygon, self.x + x_offset, self.y, color, 255, self.angle, 0, 0)

        def collision(self, poly):
            '''
            Detect collisions using overlapping radiuses.
            Returns True on collision.
            '''
            return abs(
                ((self.x - poly.x) * (self.x - poly.x) +
                 (self.y - poly.y) * (self.y - poly.y))
                < (self.radius + poly.radius) * (self.radius + poly.radius))

    def create_roid(size, x=None, y=None, v_x=None, v_y=None):
        '''
        Create a new roid with the given parameters.
        '''
        if round_panel and x is None:
            x, y = disk_point(center, center - 23, ship, 80 if opening else 40)
        return Poly(
            roid_poly,
            x=x,
            y=y,
            v_x=v_x,
            v_y=v_y,
            scale=roid_scale[size],
            radius=roid_radius[size],
            counter=size)

    def update_missiles():
        '''
        Update active missiles and handle asteroid hits.
        '''
        for missile in list(missiles):                          # for each missile
            missile.draw(s3lcd.BLACK)                          # erase old missile
            if missile.counter > 0:                             # if counter > 0 missile is active
                # The counter stores pixels remaining, including a partial final step.
                travel = min(missile.counter, missile_step)
                missile.move(travel / missile_velocity)

                for roid in list(roids):                        # for each roid
                    if missile.collision(roid):                 # check if missile collides with roid
                        roid.draw(s3lcd.BLACK)                 # erase the roid
                        if roid.counter > 0:                    # if roid is not the smallest size
                            roids.append(                       # add first smaller roid
                                create_roid(
                                    roid.counter-1,
                                    x=roid.x,
                                    y=roid.y,
                                    v_x=roid.velocity_x,
                                    v_y=roid.velocity_y))
                            roids.append(                       # add second smaller roid
                                create_roid(
                                    roid.counter-1,
                                    x=roid.x,
                                    y=roid.y,
                                    v_x=-roid.velocity_x,
                                    v_y=-roid.velocity_y))

                        roids.remove(roid)                      # remove the roid that was hit
                        missile.counter = 0

                if missile.counter > 0:                         # if the missile has life left
                    missile.draw(s3lcd.WHITE)                  # draw missile
                    missile.counter -= travel
                else:

                    missiles.remove(missile)                    # remove exploded missile
            else:
                missiles.remove(missile)                        # remove expired missile

    def update_ship():
        '''
        Update ship velocity and limit to max_velocity
        '''
        # apply drag to velocity of ship so it will eventually slow to a stop
        ship.velocity_x -= ship.velocity_x * ship_drag_frame
        ship.velocity_y -= ship.velocity_y * ship_drag_frame

        if ship.velocity_x > ship.max_velocity:        # Limit ship velocity to +/- max_velocity
            ship.velocity_x = ship.max_velocity
        elif ship.velocity_x < -ship.max_velocity:
            ship.velocity_x = -ship.max_velocity

        if ship.velocity_y > ship.max_velocity:
            ship.velocity_y = ship.max_velocity
        elif ship.velocity_y < -ship.max_velocity:
            ship.velocity_y = -ship.max_velocity

        if abs(ship.velocity_x) < 0.1:                  # if ship is moving very slowly, stop it
            ship.velocity_x = 0.0

        if abs(ship.velocity_y) < 0.1:
            ship.velocity_y = 0.0

        ship.move(speed)                                     # move the ship and draw it
        ship.draw(s3lcd.WHITE)

    def update_roids(speed):
        '''
        Update roid positions handle ship collisions
        Returns True if not hit, False if hit
        '''
        not_hit = True

        for roid in roids:                  # for each roid, erase, move then draw
            roid.draw(s3lcd.BLACK)
            roid.move(speed)
            roid.draw(s3lcd.WHITE)

            if roid.collision(ship):        # check for roid/ship collision
                ship.draw(s3lcd.BLACK)     # erase ship
                ship.velocity_x = 0.0       # stop movement
                ship.velocity_y = 0.0

                not_hit = False

        return not_hit

    def explode_ship():
        '''
        Increment explosion step and alternate between drawing
        explosion poly and explosion poly rotated 45 degrees

        Returns True when explosion is finished
        '''
        ship.counter += 1
        if ship.counter % 2 == 0:
            tft.polygon(explosion_poly, ship.x + x_offset, ship.y, s3lcd.BLACK, 255,  0.785398)
            tft.polygon(explosion_poly, ship.x + x_offset, ship.y, s3lcd.WHITE)
        else:
            tft.polygon(explosion_poly, ship.x + x_offset, ship.y, s3lcd.WHITE, 255, 0.785398)
            tft.polygon(explosion_poly, ship.x + x_offset, ship.y, s3lcd.BLACK)

        if ship.counter > 25:
            # erase explosion, move ship to center and stop explosion
            tft.polygon(explosion_poly, ship.x + x_offset, ship.y, s3lcd.BLACK)
            # move ship to center
            ship.x = width >> 1
            ship.y = height >> 1
            ship.counter = 0
            return True

        return False

    try:
        # enable display and clear screen
        tft.init()
        tft.fill(s3lcd.BLACK)
        width = tft.width()
        setup = getattr(buttons, "setup_playfield", None)
        draw_controls = getattr(buttons, "draw_controls", None)
        height = setup(tft) if setup else tft.height()
        if speed is None:
            speed = 0.5 if min(width, height) <= 128 else 1
        round_panel = (getattr(tft_config, "ROUND", False) or
                       getattr(tft_config, "BOARD", None) == "esp32-s3-lcd-1.28")
        # Keep disk physics in square coordinates, centered above the touch strip.
        x_offset = (width - height) // 2 if round_panel else 0
        if round_panel:
            width = height
        center = width // 2

        rad_max = 2 * math.pi               # 360' in radians

        # ship variables
        ship_alive = True
        ship_radius = 7
        ship_rad_frame = speed * rad_max / (32 if round_panel else 16)
        ship_accel_frame = 0.6 * speed              # acceleration per frame
        ship_drag_frame = 0.015 * speed             # drag factor per frame

        ship_poly = [(-7, -7), (7, 0), (-7, 7), (-3, 0), (-7, -7)]

        ship = Poly(
            ship_poly,
            x=width >> 1,
            y=height >> 1,
            v_x=0,
            v_y=0,
            radius=ship_radius,
            spin=0.0,
            max_velocity=4.0)

        explosion_poly = [(-4, -4), (-4, 4), (4, 4), (4, -4), (-4, -4)]

        # asteroid variables
        roid_radius = [5, 10, 16]
        roid_scale = [0.33, 0.66, 1.0]

        roid_poly = [
            (-5, -15), (-2, -13), (11, -14), (15, -7), (14, 0),
            (16, 5), (11, 16), (7, 16), (-7, 14), (-14, 7),
            (-13, 1), (-14, -8), (-11, -15), (-5, -15)]
        roids = []

        # missile variables
        missile_velocity = 8
        # Scale the distance per frame, keeping range and aim unchanged.
        missile_step = missile_velocity * speed
        missile_max = 8
        # Expire shots before they can circle the short axis back to the ship.
        missile_range = min(240, min(width, height) * 3 // 4)
        missile_rate = int(200 / speed)
        missile_last = utime.ticks_ms()
        missile_poly = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
        missiles = []

        frame_time = 30 # target frame rate delay

        # Ease in the first wave without slowing steering or fire.
        opening = round_panel
        warmup_ms = 12000
        elapsed = 0 if round_panel else warmup_ms

        # game loop
        while True:
            # A disconnected controller waits here, before advancing physics.
            if poll is not None:
                poll(tft)
            last_frame = utime.ticks_ms()

            # add roids if there are none
            if len(roids) == 0:
                roids = [create_roid(2), create_roid(2)]
                opening = False

            update_missiles()

            # Erase the ship
            ship.draw(s3lcd.BLACK)

            if ship_alive:
                # A wheel can move several detents between frames.
                turn = getattr(buttons, "turn_steps", 0)
                if buttons.left and buttons.left.value() == 0:
                    turn -= 1
                if buttons.right and buttons.right.value() == 0:
                    turn += 1
                if turn:
                    ship.rotate(turn * ship_rad_frame)

                # if hyperspace button pressed move ship to random location
                if buttons.hyper and buttons.hyper.value() == 0:
                    diameter = ship.radius * 2
                    if round_panel:
                        ship.x, ship.y = disk_point(center, ship.limit)
                    else:
                        ship.x = random.randint(diameter, width - diameter)
                        ship.y = random.randint(diameter, height - diameter)

                    # stop movement
                    ship.velocity_x = 0.0
                    ship.velocity_y = 0.0

                # if thrust button pressed
                if buttons.thrust and buttons.thrust.value() == 0:
                    # accelerate ship in the direction the ship is facing
                    acceleration = ship_accel_frame * getattr(buttons, "power", 1)
                    d_y = math.sin(ship.angle) * acceleration
                    d_x = math.cos(ship.angle) * acceleration
                    ship.velocity_x += d_x
                    ship.velocity_y += d_y

                # if the fire button is pressed and less than missile_max active missles
                if buttons.fire and buttons.fire.value() == 0 and len(missiles) < missile_max:

                    # limit missiles firing to once every missile_rate ms
                    if utime.ticks_diff(last_frame, missile_last) > missile_rate:

                        # fire missile in direction ship in facing
                        v_y = math.sin(ship.angle) * missile_velocity
                        v_x = math.cos(ship.angle) * missile_velocity

                        # create new missile
                        missile = Poly(
                            missile_poly,
                            x=ship.x,
                            y=ship.y,
                            v_x=v_x,
                            v_y=v_y,
                            angle=ship.angle,
                            radius=1,
                            spin=0.0,
                            counter=missile_range,
                            max_velocity=missile_velocity)

                        # add to to missile list and save last fire time
                        missiles.append(missile)
                        missile_last = last_frame

                update_ship()

            else:
                # explosion animation until returns True
                ship_alive = explode_ship()

            # update roids and return if ship was not hit
            ramp = (1 + 2 * elapsed / warmup_ms) / 3 if elapsed < warmup_ms else 1
            not_hit = update_roids(speed * ramp)
            if ship_alive:
                ship_alive = not_hit

            # wait until frame time expires
            if draw_controls:
                draw_controls(tft)
            tft.show()
            remaining = frame_time - utime.ticks_diff(utime.ticks_ms(), last_frame)
            if remaining > 0:
                utime.sleep_ms(remaining)
            if elapsed < warmup_ms:
                elapsed += utime.ticks_diff(utime.ticks_ms(), last_frame)

    finally:
        tft.deinit()
