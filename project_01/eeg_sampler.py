"""
--------------------------------------------------------------------------
eeg_sampler.py
--------------------------------------------------------------------------
Project : NeuroSwitch - EEG Light Switch (EDES301 Project 01)
Author  : Sunny Yu
Date    : 2026-12-01

Description:
    EEGSampler class. Reads the BioAmp EXG Pill output on AIN0 (P1_19)
    of the PocketBeagle at a fixed rate (default 250 Hz) using a
    deadline-based timing loop.

    Signal chain:
        electrodes -> BioAmp EXG Pill -> 10k/10k divider (/2) -> AIN0
    The PocketBeagle ADC accepts 0-1.8 V. Adafruit_BBIO ADC.read()
    returns 0.0-1.0 (fraction of 1.8 V).

    read() returns one sample in microvolts (uV) referred to the
    electrodes. The DC offset is not removed here; the band-pass
    filter in SignalFilter removes it.

Usage:
    sampler = EEGSampler()          # fs = 250 Hz, pin P1_19
    x_uv = sampler.read()           # blocks until the next 4 ms tick

    EEGSampler(simulate=True) generates a synthetic signal (no hardware)
    so the rest of the pipeline can be tested on a laptop.
--------------------------------------------------------------------------
"""

import time
import numpy as np

ADC_FULL_SCALE_V = 1.8     # PocketBeagle ADC reference voltage
DIVIDER_RATIO = 2.0        # 10k / 10k divider halves the BioAmp output
BIOAMP_GAIN = 1210.0       # BioAmp EXG Pill gain; only scales the units.
                           # Thresholds come from calibration, so an
                           # inexact value here does not break anything.


class EEGSampler:
    def __init__(self, pin="P1_19", sampling_rate=250, simulate=False):
        self.pin = pin
        self.sampling_rate = sampling_rate
        self.period = 1.0 / sampling_rate
        self.simulate = simulate
        self.n = 0                 # samples read so far
        self.overruns = 0          # samples that were late (timing check)
        self.next_t = None
        self.eyes_closed_sim = False   # used only in simulate mode

        if not simulate:
            import Adafruit_BBIO.ADC as ADC
            ADC.setup()
            self._adc = ADC

    def _read_volts(self):
        """Voltage at the BioAmp output (before the divider)."""
        if self.simulate:
            t = self.n * self.period
            alpha_amp = 40e-6 if self.eyes_closed_sim else 8e-6     # volts at electrodes
            v_eeg = (alpha_amp * np.sin(2 * np.pi * 10 * t)
                     + 5e-6 * np.random.randn()
                     + 20e-6 * np.sin(2 * np.pi * 60 * t))
            return 1.65 + v_eeg * BIOAMP_GAIN
        frac = self._adc.read(self.pin)
        return frac * ADC_FULL_SCALE_V * DIVIDER_RATIO

    def read(self):
        """Wait for the next sample time, read the ADC, return uV."""
        now = time.monotonic()
        if self.next_t is None:
            self.next_t = now
        if not self.simulate:
            delay = self.next_t - now
            if delay > 0:
                time.sleep(delay)
            elif delay < -self.period:
                self.overruns += 1
                self.next_t = now          # fell behind: resync, do not burst
        self.next_t += self.period

        v = self._read_volts()
        self.n += 1
        return v / BIOAMP_GAIN * 1e6


if __name__ == "__main__":
    # Quick hardware test: read 5 s and report the real sampling rate.
    s = EEGSampler()
    t0 = time.monotonic()
    vals = [s.read() for _ in range(5 * s.sampling_rate)]
    dt = time.monotonic() - t0
    print("samples: %d  time: %.2f s  rate: %.1f Hz  overruns: %d"
          % (len(vals), dt, len(vals) / dt, s.overruns))
    print("mean: %.1f uV  std: %.1f uV" % (np.mean(vals), np.std(vals)))
