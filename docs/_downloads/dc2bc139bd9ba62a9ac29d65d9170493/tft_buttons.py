"""LilyGO T-RGB active-low BOOT button."""

from machine import Pin


class Buttons:
    def __init__(self):
        self.name = "t-rgb"
        self.button = Pin(0, Pin.IN, Pin.PULL_UP)
        self.left = self.right = self.button
        self.fire = self.thrust = self.hyper = 0
