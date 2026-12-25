"""Waveshare ESP32-S3-LCD-1.28 active-low BOOT button."""

from machine import Pin


class Buttons:
    def __init__(self):
        self.name = "esp32-s3-lcd-1.28"
        self.button = Pin(0, Pin.IN, Pin.PULL_UP)
        self.left = self.right = self.button
        self.fire = self.thrust = self.hyper = 0
