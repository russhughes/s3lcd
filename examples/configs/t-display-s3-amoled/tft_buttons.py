"""LilyGO T-Display-S3 AMOLED buttons."""
from machine import Pin


class Buttons:
    def __init__(self):
        self.name = "t-display-s3-amoled"
        self.left = Pin(0, Pin.IN, Pin.PULL_UP)
        self.right = Pin(21, Pin.IN, Pin.PULL_UP)
