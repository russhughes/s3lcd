"""Waveshare ESP32-S3-Touch-LCD-1.54 active-low keys."""

from machine import Pin


class Buttons:
    """Map minus and plus to the two-button game controls."""

    def __init__(self):
        """Configure the keys, leaving the power switch alone."""
        self.name = "esp32-s3-touch-lcd-1.54"
        self.left = Pin(0, Pin.IN, Pin.PULL_UP)
        self.right = Pin(4, Pin.IN, Pin.PULL_UP)
