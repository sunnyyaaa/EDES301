"""
--------------------------------------------------------------------------
lamp.py
--------------------------------------------------------------------------
Project : NeuroSwitch - EEG Light Switch (EDES301 Project 01)
Author  : Sunny Yu
Date    : 2026-12-01

Description:
    Lamp class. Drives the "light" (LEDs on PocketBeagle GPIO pins,
    each through a ~220-330 ohm resistor to GND).

Usage:
    lamp = Lamp(["P2_2", "P2_4", "P2_6"])
    lamp.on(); lamp.off(); lamp.is_on
    lamp.blink(3)     # status cue (e.g. after calibration / on start-up)
--------------------------------------------------------------------------
"""

import time


class Lamp:
    def __init__(self, pins=("P2_2", "P2_4", "P2_6"), simulate=False):
        self.pins = list(pins)
        self.simulate = simulate
        self.is_on = False
        if not simulate:
            import Adafruit_BBIO.GPIO as GPIO
            self._gpio = GPIO
            for p in self.pins:
                GPIO.setup(p, GPIO.OUT)
        self.off()

    def _write(self, high):
        if self.simulate:
            return
        for p in self.pins:
            self._gpio.output(p, self._gpio.HIGH if high else self._gpio.LOW)

    def on(self):
        self._write(True)
        self.is_on = True

    def off(self):
        self._write(False)
        self.is_on = False

    def blink(self, times=3, period=0.3):
        state = self.is_on
        for _ in range(times):
            self.on(); time.sleep(period / 2)
            self.off(); time.sleep(period / 2)
        if state:
            self.on()


if __name__ == "__main__":
    # Hardware test: blink all LEDs 5 times.
    lamp = Lamp()
    lamp.blink(5, 0.6)
    print("Lamp test done")
