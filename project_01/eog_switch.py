"""
--------------------------------------------------------------------------
eog_switch.py  (v4.1, final)
--------------------------------------------------------------------------
Project : NeuroSwitch - EEG Light Switch (EDES301 Project 01)
Author  : Sunny Yu
Date    : 2026-12-03

Description:
    Fallback mode (planned in the proposal): same hardware, EOG double-blink
    detection instead of occipital alpha. A deliberate, HARD double blink
    toggles the lamp; normal (spontaneous) blinks are ignored.

    Electrodes: IN+ ~1 cm above the left eyebrow, IN- ~1 cm below the left
    eye, REF on the mastoid behind the right ear. Polarity is detected
    automatically, so IN+/IN- may be swapped.

    Pipeline:
        60 Hz notch -> 0.5-10 Hz band-pass
        -> blink events (threshold crossing, peak + width per event)
        -> width check (rejects spikes and slow eye movements)
        -> two hard blinks 0.15-0.9 s apart (2nd one: 0.7 x thr)
        -> toggle lamp (1.5 s lockout)

    Two-phase calibration:
        1) 10 s relaxed, normal blinking  -> noise + normal blink size
        2) 10 s HARD blinks, ~1 per second -> hard blink size
        threshold = halfway between the largest normal blink and the
        typical hard blink, so only hard blinks count.

Usage:
    python3 eog_switch.py            # uses eog_config.json if present
    python3 eog_switch.py --recal    # new calibration
    python3 eog_switch.py --thr 300  # override threshold for this run
    python3 eog_switch.py --quiet    # print toggles only
    python3 eog_switch.py --sim      # no hardware
Compatible with Python 3.7 / numpy 1.16 / scipy 1.1 (no fs= argument).
--------------------------------------------------------------------------
"""

import argparse
import json
import os
import time

import numpy as np
from scipy import signal

from eeg_sampler import EEGSampler
from lamp import Lamp

FS = 250
NYQ = FS / 2.0
HERE = os.path.dirname(os.path.abspath(__file__))
CFG_PATH = os.path.join(HERE, "eog_config.json")
DATA_DIR = os.path.join(HERE, "data")

CAL_SECS = 10        # length of each calibration phase
MIN_GAP = 0.15       # s, min time between the two blinks of a double blink
MAX_GAP = 0.90       # s, max time between the two blinks of a double blink
LOCKOUT = 1.5        # s, ignore blinks right after a toggle
REARM = 0.6          # event ends when signal falls below REARM * thr
MIN_W, MAX_W = 0.02, 0.60   # s, accepted blink width (time above threshold)
SECOND = 0.7         # 2nd blink of a pair only needs SECOND * thr (it rides on
                     # the undershoot of the 1st blink, so it always looks smaller)

B, A = signal.butter(2, [0.5 / NYQ, 10.0 / NYQ], btype="band")
BN, AN = signal.iirnotch(60.0 / NYQ, 30.0)


class Filt(object):
    """60 Hz notch -> 0.5-10 Hz band-pass, sample by sample."""
    def __init__(self, x0):
        self.zn = signal.lfilter_zi(BN, AN) * x0   # steady state: no start-up transient
        self.zb = np.zeros(max(len(A), len(B)) - 1)
        self.x0 = x0

    def __call__(self, x):
        y, self.zn = signal.lfilter(BN, AN, [x], zi=self.zn)
        y, self.zb = signal.lfilter(B, A, [y[0] - self.x0], zi=self.zb)
        return y[0]


class BlinkDetector(object):
    """Turns the filtered signal into blink events (start_t, peak, width)."""
    def __init__(self, thr):
        self.thr = thr
        self.active = False
        self.start = 0.0
        self.peak = 0.0
        self.above_end = 0.0

    def update(self, t, y):
        if not self.active:
            if y > self.thr:
                self.active = True
                self.start = t
                self.peak = y
                self.above_end = t
            return None
        if y > self.peak:
            self.peak = y
        if y > self.thr:
            self.above_end = t
        if y < REARM * self.thr:
            self.active = False
            return (self.start, self.peak, self.above_end - self.start + 1.0 / FS)
        return None


def events_in(ys, thr):
    det = BlinkDetector(thr)
    out = []
    for i, y in enumerate(ys):
        e = det.update(i / float(FS), y)
        if e is not None and MIN_W <= e[2] <= MAX_W:
            out.append(e)
    return out


def record(sampler, filt, secs, label):
    ys = []
    for i in range(int(secs * FS)):
        ys.append(filt(sampler.read()))
        if i % FS == 0:
            print("  %s: %2d s left" % (label, secs - i // FS))
    return np.array(ys)


def calibrate(sampler, lamp):
    print("CALIBRATION (2 x %d s)" % CAL_SECS)
    print("Phase 1: LED ON  -> relax, look at the LED, blink NORMALLY.")
    print("Phase 2: LED OFF -> blink HARD about once per second.")
    for c in (3, 2, 1):
        print("Starting in %d ..." % c)
        time.sleep(1)
    filt = Filt(sampler.read())
    for _ in range(FS):                      # 1 s settling
        filt(sampler.read())
    lamp.on()
    print(">>> PHASE 1: relax, blink normally")
    y1 = record(sampler, filt, CAL_SECS, "normal")
    lamp.off()
    print(">>> PHASE 2: blink HARD, once per second")
    y2 = record(sampler, filt, CAL_SECS, "hard")
    lamp.blink(3)

    # polarity from the hard blinks
    pos, neg = np.percentile(y2, 99.5), -np.percentile(y2, 0.5)
    sign = 1.0 if pos >= neg else -1.0
    y1, y2 = sign * y1, sign * y2

    noise = 1.4826 * np.median(np.abs(y1 - np.median(y1)))
    floor = 5.0 * noise
    ev1 = events_in(y1, floor)
    ev2 = events_in(y2, floor)
    normal_max = max([e[1] for e in ev1]) if ev1 else floor
    hard_med = float(np.median([e[1] for e in ev2])) if ev2 else 0.0

    print("noise=%.1f  normal blinks: %d (max %.1f)  hard blinks: %d (median %.1f)"
          % (noise, len(ev1), normal_max, len(ev2), hard_med))

    if len(ev2) < 4:
        print("WARNING: only %d hard blinks found. Press electrodes / blink harder, retry --recal."
              % len(ev2))
    if hard_med > normal_max:
        thr = 0.5 * (normal_max + hard_med)
    else:
        thr = 0.6 * hard_med
        print("WARNING: hard blinks are not bigger than normal blinks -> blink HARDER, retry --recal.")
    thr = max(thr, floor)
    print("polarity=%+d  thr=%.1f  (hard/normal = %.2f)"
          % (int(sign), thr, hard_med / normal_max if normal_max > 0 else 0))

    cfg = {"version": 4, "sign": sign, "thr": thr, "noise": noise,
           "normal_max": normal_max, "hard_median": hard_med,
           "calibrated_at": time.strftime("%Y%m%d_%H%M%S")}
    with open(CFG_PATH, "w") as f:
        json.dump(cfg, f, indent=2)
    print("Saved %s" % CFG_PATH)
    return cfg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--recal", action="store_true")
    ap.add_argument("--sim", action="store_true")
    ap.add_argument("--thr", type=float, default=None, help="override threshold")
    ap.add_argument("--quiet", action="store_true", help="print toggles only")
    args = ap.parse_args()

    sampler = EEGSampler(sampling_rate=FS, simulate=args.sim)
    lamp = Lamp(simulate=args.sim)

    cfg = None
    if not args.recal and os.path.exists(CFG_PATH):
        with open(CFG_PATH) as f:
            cfg = json.load(f)
        if cfg.get("version") != 4:
            print("Old eog_config.json (v1) found -> recalibrating.")
            cfg = None
        else:
            print("Loaded %s (thr=%.1f)" % (CFG_PATH, cfg["thr"]))
    if cfg is None:
        cfg = calibrate(sampler, lamp)
    sign, thr = cfg["sign"], cfg["thr"]
    if args.thr is not None:
        thr = args.thr
        print("Threshold override: thr=%.1f" % thr)

    if not os.path.isdir(DATA_DIR):
        os.makedirs(DATA_DIR)
    fn = os.path.join(DATA_DIR, "eog_run_%s.csv" % time.strftime("%Y%m%d_%H%M%S"))
    log = open(fn, "w")
    log.write("t,eog,lamp_on,event\n")

    lamp_on = True
    lamp.on()
    print("RUNNING. HARD double blink to toggle the lamp. Ctrl+C to stop.")
    print("Log: %s" % fn)

    filt = Filt(sampler.read())
    det = BlinkDetector(thr)
    last_blink = -10.0
    last_toggle = -10.0
    n = 0
    t_start = time.time()
    try:
        while True:
            y = sign * filt(sampler.read())
            t = n / float(FS)
            n += 1
            event = ""
            if not det.active:   # lower bar while waiting for the 2nd blink
                det.thr = SECOND * thr if (t - last_blink) <= MAX_GAP else thr
            e = det.update(t, y) if t >= 1.0 else None     # 1 s settling
            if e is not None:
                t0, peak, width = e
                if not (MIN_W <= width <= MAX_W):
                    event = "reject_w%.2f" % width
                elif t0 - last_toggle < LOCKOUT:
                    event = "lockout"
                elif MIN_GAP <= t0 - last_blink <= MAX_GAP:
                    lamp_on = not lamp_on
                    if lamp_on:
                        lamp.on()
                    else:
                        lamp.off()
                    last_toggle = t0
                    last_blink = -10.0
                    event = "TOGGLE_ON" if lamp_on else "TOGGLE_OFF"
                    print("%7.2f s  DOUBLE BLINK -> lamp %s   (peak %.0f)"
                          % (t0, "ON" if lamp_on else "OFF", peak))
                else:
                    last_blink = t0
                    event = "blink"
                if not event.startswith("TOGGLE") and not args.quiet:
                    print("%7.2f s  %-12s peak %.0f  width %.2f s" % (t0, event, peak, width))
            log.write("%.3f,%.2f,%d,%s\n" % (t, y, int(lamp_on), event))
            if n % FS == 0:
                log.flush()
    except KeyboardInterrupt:
        pass
    finally:
        log.close()
        el = time.time() - t_start
        print("\nStopped. %d samples in %.1f s (%.1f Hz). Log: %s"
              % (n, el, n / el if el > 0 else 0, fn))


if __name__ == "__main__":
    main()
