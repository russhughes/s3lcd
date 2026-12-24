# input pins for buttons: you will need to change these to match your wiring

from machine import Pin


class Buttons:
    def __init__(self):
        self.name = "t-display-s3"
        self.left = Pin(0, Pin.IN, Pin.PULL_UP)
        self.right = Pin(14, Pin.IN, Pin.PULL_UP)

        # Leave these unassigned for assisted two-button play in Roids.
        self.fire = 0
        self.thrust = 0
        self.hyper = 0
