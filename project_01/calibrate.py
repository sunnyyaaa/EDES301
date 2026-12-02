"""
--------------------------------------------------------------------------
calibrate.py
--------------------------------------------------------------------------
Project : NeuroSwitch - EEG Light Switch (EDES301 Project 01)
Author  : Sunny Yu
Date    : 2026-12-01

Description:
    Simplified calibration (replaces the CALIBRATE state of the original
    software diagram). Records EYES OPEN then EYES CLOSED, saves the raw
    data to data/, compares the alpha power of the two conditions and
    writes the switching thresholds to config.json for main.py.

    Thresholds (hysteresis):
        thr_high = open + 0.6 * (closed - open)  -> above: eyes closed -> lamp OFF
        thr_low  = open + 0.4 * (closed - open)  -> below: eyes open   -> lamp ON
    where open / closed are the median alpha powers of each condition.

    Cues: the LEDs stay ON during the eyes-open phase. The terminal prints
    a countdown; for the eyes-closed phase count the seconds in your head
    or have someone tell you when to open your eyes.

Usage:
    python3 calibrate.py              # 20 s open + 20 s closed
    python3 calibrate.py --secs 30
    python3 calibrate.py --sim        # no hardware (laptop test)
--------------------------------------------------------------------------
"""

import argparse
import json
import os
import time

import numpy as np
from scipy.signal import welch

from eeg_sampler import EEGSampler
from signal_filter import SignalFilter
from alpha_detector import AlphaDetector
from lamp import Lamp

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(HERE, "config.json")
DATA_DIR = os.path.join(HERE, "data")
SKIP_S = 2.0          # ignore the first seconds of each phase (transition)
MIN_RATIO = 1.3       # closed must be at least 1.3x open to be usable


def record_phase(name, secs, sampler, filt, det, eyes_closed):
    sampler.eyes_closed_sim = eyes_closed
    raw, powers = [], []
    n_total = int(secs * sampler.sampling_rate)
    n_skip = int(SKIP_S * sampler.sampling_rate)
    for i in range(n_total):
        x = sampler.read()
        raw.append(x)
        y = filt.process(x)[0]
        p = det.update(y)
        if p is not None and i >= n_skip:
            powers.append(p)
        if i % sampler.sampling_rate == 0:
            print("  %s: %2d s left" % (name, secs - i // sampler.sampling_rate))
    return np.array(raw), np.array(powers)


def spectrum_report(name, raw, fs):
    f, pxx = welch(raw - np.mean(raw), fs=fs, nperseg=fs * 2)
    band = (f >= 5) & (f <= 20)
    peak = f[band][np.argmax(pxx[band])]
    alpha = np.sum(pxx[(f >= 8) & (f <= 12)])
    print("  %-7s spectrum peak (5-20 Hz): %.1f Hz | 8-12 Hz power: %.1f" % (name, peak, alpha))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--secs", type=int, default=20)
    ap.add_argument("--sim", action="store_true")
    args = ap.parse_args()

    fs = 250
    sampler = EEGSampler(sampling_rate=fs, simulate=args.sim)
    filt = SignalFilter(sampling_rate=fs)
    det = AlphaDetector(sampling_rate=fs)
    lamp = Lamp(simulate=args.sim)

    print("Calibration: %d s EYES OPEN, then %d s EYES CLOSED." % (args.secs, args.secs))
    print("Sit still, relax, do not clench your jaw.")
    for c in (3, 2, 1):
        print("Starting in %d ..." % c)
        time.sleep(1)

    lamp.on()
    print("\a>>> EYES OPEN (look at the LED)")
    raw_o, p_o = record_phase("open", args.secs, sampler, filt, det, False)
    lamp.off()
    print("\a>>> CLOSE YOUR EYES now")
    raw_c, p_c = record_phase("closed", args.secs, sampler, filt, det, True)
    print("\a>>> Done, open your eyes.")
    lamp.blink(3)

    # save raw data (uV) with labels: 0 = open, 1 = closed
    if not os.path.isdir(DATA_DIR):
        os.makedirs(DATA_DIR)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    fn = os.path.join(DATA_DIR, "calib_%s.csv" % stamp)
    data = np.column_stack([np.concatenate([raw_o, raw_c]),
                            np.concatenate([np.zeros(len(raw_o)), np.ones(len(raw_c))])])
    np.savetxt(fn, data, delimiter=",", header="uV,eyes_closed", comments="", fmt="%.3f")
    print("Raw data saved to %s" % fn)

    spectrum_report("open", raw_o, fs)
    spectrum_report("closed", raw_c, fs)

    m_o, m_c = float(np.median(p_o)), float(np.median(p_c))
    ratio = m_c / m_o if m_o > 0 else 0.0
    print("Median alpha power  open: %.2f  closed: %.2f  ratio: %.2f" % (m_o, m_c, ratio))

    if ratio < MIN_RATIO:
        print("CALIBRATION FAILED: closed-eye alpha is not clearly larger (ratio < %.1f)." % MIN_RATIO)
        print("Check electrode contact (gel, hair), reference electrode, and try again.")
        lamp.blink(8, 0.15)
        return

    cfg = {
        "thr_high": m_o + 0.6 * (m_c - m_o),
        "thr_low": m_o + 0.4 * (m_c - m_o),
        "open_median": m_o,
        "closed_median": m_c,
        "ratio": ratio,
        "calibrated_at": stamp,
    }
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg, f, indent=2)
    print("CALIBRATION OK. thr_high=%.2f thr_low=%.2f -> %s"
          % (cfg["thr_high"], cfg["thr_low"], CONFIG_PATH))


if __name__ == "__main__":
    main()
