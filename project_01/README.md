# NeuroSwitch: A Hands-Free EEG Light Switch

EDES301 Project 01, Sunny Yu, Rice University, Fall 2026

Hackster: https://www.hackster.io/sy88/neuroswitch-a-hands-free-eeg-light-switch-d4b943

Demo video: https://drive.google.com/file/d/1uCvaALuzy-R3JxJuD99Ncqz5dC5y2CPs/view?usp=sharing

## Overview

A light switch controlled by biosignals, running on a PocketBeagle in Python.

The original idea was to use EEG alpha waves (close your eyes and the light turns off). When I tested it, the eyes-closed/eyes-open alpha ratio was only 0.96 and there was no peak around 10 Hz. I think the gel electrodes couldn't make good contact through my hair. So I switched to the backup plan from my proposal: EOG. With the same hardware and electrodes moved around the eye, a hard double blink toggles the LEDs and normal blinks are ignored.

![pipeline](docs/NeuroSwitch_pipeline.png)

## Hardware

- PocketBeagle
- BioAmp EXG Pill + 3 gel electrodes
- 10k/10k voltage divider (BioAmp output goes up to 3.3 V, the ADC only takes 1.8 V)
- 3 LEDs with resistors
- USB power bank

| From | To |
|---|---|
| BioAmp VCC / GND | P1_14 / P1_16 |
| BioAmp OUT → divider middle | AIN0 (P1_19) |
| P1_17 (ADC GND) | GND |
| LEDs | P2_2, P2_4, P2_6 |

Electrodes: IN+ above the left eyebrow, IN- below the left eye, REF behind the right ear.

Safety: don't connect the board to wall power (or a plugged-in laptop) while the electrodes are on.

## Software

| File | Description |
|---|---|
| `eog_switch.py` | Final version: calibration, blink detection, LED control |
| `eeg_sampler.py` | Reads AIN0 at 250 Hz |
| `lamp.py` | LED control |
| `systemd/neuroswitch.service` | Runs `eog_switch.py` on boot |
| `signal_filter.py`, `alpha_detector.py`, `calibrate.py`, `main.py` | Original alpha version |

How `eog_switch.py` works:
1. 60 Hz notch + 0.5-10 Hz band-pass filter
2. Calibration: 10 s normal blinks, then 10 s hard blinks. The threshold is set between the two.
3. A blink counts if it's above the threshold for 0.02-0.6 s
4. Two blinks 0.15-0.9 s apart toggle the LEDs (1.5 s lockout after each toggle)

Note: the board has scipy 1.1, which doesn't support `fs=` in `butter()`/`iirnotch()`, so cutoffs are divided by the Nyquist frequency (125 Hz).

## How to run

```bash
cd /var/lib/cloud9/EDES301/project_01
python3 eog_switch.py --recal   # first time: calibrate, then run
python3 eog_switch.py           # use the saved calibration
python3 eog_switch.py --thr 500 # try a different threshold
```

Auto-start:
```bash
sudo cp systemd/neuroswitch.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now neuroswitch
```

## Results

- Alpha calibration ratio: 0.96 (needed at least 1.3)
- EOG calibration: hard blinks were 1.67x bigger than normal blinks
- Demo: 5/5 hard double blinks toggled the light, a normal blink did not

## Future work

- Get the EEG version working with better electrodes (gold cup + paste), and combine it with the blink mode
- Control real devices (a lamp or fan through a relay or smart plug), e.g. as an assistive tool for people who can't use their hands

The filter code was adapted from [Chords-Python](https://github.com/upsidedownlabs/Chords-Python) by Upside Down Labs.
