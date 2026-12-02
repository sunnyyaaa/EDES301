"""
--------------------------------------------------------------------------
main.py  (NeuroSwitch)
--------------------------------------------------------------------------
Project : NeuroSwitch - EEG Light Switch (EDES301 Project 01)
Author  : Sunny Yu
Date    : 2026-12-01

Description:
    Main real-time loop of NeuroSwitch. Runs on boot via systemd.

        EEGSampler (250 Hz, AIN0) -> SignalFilter (60 Hz notch + 8-12 Hz)
        -> AlphaDetector (1 s window, 0.25 s hop) -> threshold logic -> Lamp

    Eyes CLOSED -> alpha power rises above thr_high -> lamp OFF
    Eyes OPEN   -> alpha power falls below thr_low  -> lamp ON
    The lamp only switches after N_CONFIRM (3) consecutive alpha values
    beyond the threshold (0.75 s), which together with the two thresholds
    (hysteresis) prevents flicker.

    Thresholds are read from config.json (written by calibrate.py).
    Every alpha value and lamp state is logged to data/run_<time>.csv
    for the evaluation (agreement rate, false switches, latency).

Usage:
    python3 main.py            # real hardware
    python3 main.py --sim      # laptop test, simulated eyes open/closed
--------------------------------------------------------------------------
"""

import argparse
import json
import os
import sys
import time

from eeg_sampler import EEGSampler
from signal_filter import SignalFilter
from alpha_detector import AlphaDetector
from lamp import Lamp

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(HERE, "config.json")
DATA_DIR = os.path.join(HERE, "data")
N_CONFIRM = 3          # consecutive alpha values needed to switch
WARMUP_S = 2.0         # ignore filter start-up transient


def load_config():
    if not os.path.exists(CONFIG_PATH):
        print("No config.json found. Run calibrate.py first.")
        sys.exit(1)
    with open(CONFIG_PATH) as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", action="store_true")
    ap.add_argument("--duration", type=float, default=0, help="seconds to run (0 = forever)")
    args = ap.parse_args()

    cfg = load_config()
    thr_high, thr_low = cfg["thr_high"], cfg["thr_low"]

    fs = 250
    sampler = EEGSampler(sampling_rate=fs, simulate=args.sim)
    filt = SignalFilter(sampling_rate=fs)
    det = AlphaDetector(sampling_rate=fs)
    lamp = Lamp(simulate=args.sim)

    if not os.path.isdir(DATA_DIR):
        os.makedirs(DATA_DIR)
    log_path = os.path.join(DATA_DIR, "run_%s.csv" % time.strftime("%Y%m%d_%H%M%S"))
    log = open(log_path, "w")
    log.write("t_s,alpha_power,lamp_on\n")

    print("NeuroSwitch running. thr_high=%.2f thr_low=%.2f  log: %s" % (thr_high, thr_low, log_path))
    lamp.blink(3)
    lamp.on()

    above = below = 0
    t0 = time.monotonic()
    try:
        while True:
            t = sampler.n / float(fs)            # time from sample count
            if args.sim:
                sampler.eyes_closed_sim = (int(t) // 10) % 2 == 1   # 10 s open / 10 s closed
            if args.duration and t >= args.duration:
                break

            y = filt.process(sampler.read())[0]
            p = det.update(y)
            if p is None or t < WARMUP_S:
                continue

            if p > thr_high:
                above += 1; below = 0
            elif p < thr_low:
                below += 1; above = 0
            else:
                above = below = 0

            if lamp.is_on and above >= N_CONFIRM:
                lamp.off()
                print("%7.2f s  eyes CLOSED -> lamp OFF  (alpha %.1f)" % (t, p))
            elif not lamp.is_on and below >= N_CONFIRM:
                lamp.on()
                print("%7.2f s  eyes OPEN   -> lamp ON   (alpha %.1f)" % (t, p))

            log.write("%.3f,%.3f,%d\n" % (t, p, int(lamp.is_on)))
    except KeyboardInterrupt:
        pass
    finally:
        log.close()
        lamp.off()
        print("Stopped. Wall time %.1f s, sampling overruns: %d"
              % (time.monotonic() - t0, sampler.overruns))


if __name__ == "__main__":
    main()
