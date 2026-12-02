"""
--------------------------------------------------------------------------
alpha_detector.py
--------------------------------------------------------------------------
Project : NeuroSwitch - EEG Light Switch (EDES301 Project 01)
Author  : Sunny Yu
Date    : 2026-12-01

Description:
    AlphaDetector class. Keeps a 1 s ring buffer of the 8-12 Hz filtered
    EEG and, every 0.25 s (hop), returns the alpha power = mean of the
    squared filtered signal over the window (uV^2).

    Because the input is already band-passed to 8-12 Hz, the mean square
    of the window equals the alpha band power (Parseval), which is cheaper
    than an FFT on the PocketBeagle.

Usage:
    det = AlphaDetector(sampling_rate=250)
    p = det.update(y)     # y = one filtered sample
    if p is not None:     # a new value every hop (0.25 s)
        ...
--------------------------------------------------------------------------
"""

import numpy as np


class AlphaDetector:
    def __init__(self, sampling_rate=250, window_s=1.0, hop_s=0.25):
        self.win = int(window_s * sampling_rate)
        self.hop = int(round(hop_s * sampling_rate))
        self.buf = np.zeros(self.win)     # ring buffer
        self.idx = 0
        self.count = 0

    def update(self, y):
        """Add one filtered sample. Returns alpha power every hop, else None."""
        self.buf[self.idx] = y
        self.idx = (self.idx + 1) % self.win
        self.count += 1
        if self.count >= self.win and self.count % self.hop == 0:
            return float(np.mean(self.buf ** 2))
        return None
