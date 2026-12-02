# NeuroSwitch: A Hands-Free EEG Light Switch

EDES301 Project 01, Sunny Yu (Rice University, Fall 2026)

**Hackster page:** https://www.hackster.io/sy88/neuroswitch-a-hands-free-eeg-light-switch-d4b943#overview
**Demo video:** [ADD LINK]

## What is this?

For this project I built a light switch that you control with your brain. **Close your eyes and the light turns off. Open them again and it turns back on.**

This works because when you close your eyes, the visual cortex at the back of your head produces a strong 8–12 Hz rhythm called the **alpha wave**. I record that rhythm with one EEG channel, process it in real time on a PocketBeagle, and use it to switch a set of LEDs. Everything runs on the PocketBeagle in Python, with no laptop in the loop. The whole thing runs off a USB power bank and starts automatically when it boots.

My research is in neural signal processing and brain-computer interfaces, so I wanted to build a full (if very simple) BCI pipeline myself: sensor → analog front end → real-time filtering → feature → control.

## How it works

```
gel electrodes (back of head) -> BioAmp EXG Pill -> 10k/10k divider -> AIN0 (P1_19)
  -> sample at 250 Hz -> 60 Hz notch + 8-12 Hz band-pass
  -> alpha power every 0.25 s (1 s window) -> threshold w/ hysteresis -> LEDs
```

1. **Sampling:** The BioAmp EXG Pill amplifies the tiny (µV-level) EEG signal. Its output can go up to 3.3 V, but the PocketBeagle ADC only takes 0–1.8 V, so I put a 10k/10k voltage divider in between. `EEGSampler` reads AIN0 at 250 Hz.
2. **Filtering:** `SignalFilter` applies a 60 Hz notch (to remove powerline noise) and an 8–12 Hz Butterworth band-pass. I keep the filter state between calls so it can filter sample by sample in real time.
3. **Alpha power:** `AlphaDetector` keeps the last 1 s of filtered signal. Every 0.25 s it computes the mean of the squared signal. Since the signal is already limited to 8–12 Hz, this is basically the alpha band power, and it is a lot cheaper than running an FFT on the PocketBeagle.
4. **Calibration:** Alpha strength is different for every person and every time you put the electrodes on, so a fixed threshold doesn't work. `calibrate.py` records 20 s with eyes open and 20 s with eyes closed, then sets two thresholds between the two levels:
   - an upper threshold at 60% of the way from the open level to the closed level
   - a lower threshold at 40% of the way
5. **Switching:** `main.py` turns the light OFF when alpha power stays above the upper threshold for 3 updates in a row (0.75 s), and turns it back ON when alpha power stays below the lower threshold for 3 updates. Having two thresholds plus the "3 in a row" rule stops the light from flickering.

The filter and band-power code was adapted from [Chords-Python](https://github.com/upsidedownlabs/Chords-Python) by Upside Down Labs.

## Files

| File | What it does |
|---|---|
| `eeg_sampler.py` | `EEGSampler`: reads the ADC at 250 Hz. Run it directly to check the sampling rate |
| `signal_filter.py` | `SignalFilter`: 60 Hz notch + 8–12 Hz band-pass |
| `test_filter.py` | Tests `SignalFilter` with a fake signal (10/20/60 Hz sines + noise) |
| `alpha_detector.py` | `AlphaDetector`: computes alpha power every 0.25 s |
| `lamp.py` | `Lamp`: controls the LEDs. Run it directly to blink them |
| `calibrate.py` | Eyes open/closed calibration, saves thresholds to `config.json` |
| `main.py` | Main real-time loop and lamp logic. Logs data to `data/run_*.csv` |
| `systemd/neuroswitch.service` | Starts `main.py` automatically on boot |

## Hardware

**Parts**
- PocketBeagle
- Upside Down Labs BioAmp EXG Pill, electrode cable, and 3 gel electrodes
- 2 × 10 kΩ resistors (voltage divider)
- 3 LEDs, each with a 220–330 Ω resistor
- Breadboard and jumper wires
- USB power bank and a micro-USB cable

**Wiring**

| From | To |
|---|---|
| BioAmp VCC / GND | P1_14 (3.3 V) / P1_16 (GND) |
| BioAmp OUT | top of the 10k/10k divider (bottom of the divider goes to GND) |
| Divider middle node | AIN0 (P1_19) |
| P1_17 (ADC ground) | GND |
| LEDs (through resistors) | P2_2, P2_4, P2_6 → GND |

**Electrodes:** IN+ goes on the back of the head (occipital, around O1/Oz) and IN− a few cm next to it. Move the hair aside so the gel actually touches skin. REF goes on the bony spot behind the ear.

> ⚠️ **Safety:** while the electrodes are on someone, only power the PocketBeagle from a **USB power bank**. Never use a wall charger, or a laptop that is plugged into the wall.
>
> ⚠️ The ADC pins can't take more than **1.8 V**. Build the divider first and check it with a multimeter before connecting the BioAmp output.

## Software setup

I used the stock PocketBeagle Debian image, which already has Python 3.7.3, numpy 1.16.2, scipy 1.1.0 and Adafruit_BBIO, so I didn't need to install anything. If something is missing:

```bash
sudo apt install python3-numpy python3-scipy
sudo pip3 install Adafruit_BBIO
```

Put the project on the board at `/var/lib/cloud9/EDES301/project_01`. I uploaded the files through Cloud9, but `git clone` also works if the board has internet.

**Note:** scipy 1.1 is old and doesn't support the `fs=` argument in `butter()` or `iirnotch()`. My code was originally written on my laptop with a newer scipy, so it broke on the board at first. I fixed it by dividing the cutoff frequencies by the Nyquist frequency (125 Hz) instead.

## How to run

```bash
cd /var/lib/cloud9/EDES301/project_01

python3 lamp.py          # LEDs should blink 5 times
python3 eeg_sampler.py   # should print a rate of about 250 Hz
python3 calibrate.py     # 20 s eyes open, then 20 s eyes closed -> config.json
python3 main.py          # close eyes = light off, open eyes = light on (Ctrl-C to stop)
```

`calibrate.py` prints the ratio of closed-eye to open-eye alpha power. If the ratio is below 1.3, calibration fails, and you should re-gel or move the electrodes and try again. You can also add `--sim` to `calibrate.py` or `main.py` to test the code on a laptop without any hardware.

### Auto-start on boot

```bash
sudo cp systemd/neuroswitch.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable neuroswitch.service
sudo systemctl start neuroswitch.service
journalctl -u neuroswitch -f     # see the output
```

Run `calibrate.py` at least once before this, because `main.py` needs `config.json`.

## Using it

1. Put the electrodes on and plug in the power bank.
2. Wait about 30–40 s for it to boot. The LEDs blink 3 times and then stay on.
3. Close your eyes and relax. The light turns off after about 1–2 s.
4. Open your eyes and the light comes back on.
5. If it isn't working well, re-gel the electrodes and run `calibrate.py` again.

## Results

| Metric | Result |
|---|---|
| Closed/open alpha ratio from calibration | [ADD] |
| Trials where the light matched my eyes (out of 10) | [ADD] |
| False switches per minute with eyes open | [ADD] |
| Average switching delay | [ADD] |

## What I changed from my original plan and what I'd do next

- I originally planned calibration as a state inside `main.py`, triggered by a long button press. Because I ran out of time, I simplified it into a separate script.
- I didn't get to the button or the buzzer. The LEDs blink as the status cue instead.
- If I had more time, I would add blink-artifact rejection, save the EEG to the SD card, add a button to re-calibrate, and add an EOG "double blink" mode for people whose alpha is weak.