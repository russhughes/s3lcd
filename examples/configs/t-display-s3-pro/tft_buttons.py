"""Active-low buttons on the LilyGO T-Display-S3 Pro."""

from machine import Pin


class Buttons:
    def __init__(self):
        self.name = "t-display-s3-pro"
        self.left = Pin(0, Pin.IN, Pin.PULL_UP)
        self.right = Pin(16, Pin.IN, Pin.PULL_UP)
        self.thrust = Pin(12, Pin.IN, Pin.PULL_UP)
