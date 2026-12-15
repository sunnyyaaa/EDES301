# NeuroSwitch PCB – EDES301 Project 2
Author: Sunny Yu

PocketBeagle cape for the NeuroSwitch (Project 1): a BioAmp EXG Pill reads EOG signals, and a double blink toggles three LEDs.

## Board
- Size: 68.5 x 69.0 mm (2.70" x 2.72"), 2 layers, GND pour on bottom
- J1: BioAmp EXG Pill (VCC / GND / OUT)
- R1/R2: 10k/10k divider, OUT -> AIN0 (P1_19), keeps the ADC input <= 1.8 V
- D1-D3 + R3-R5 (330R): LEDs on P2_2 / P2_4 / P2_6
- Custom library part: hardware/lib/PocketBeagle (symbol + footprint)

## Files
- hardware/ : KiCad project and library
- hardware/MFG/ : gerbers, drill, BOM, placement, schematic PDF
- docs/ : mechanical diagram, PCB top/bottom screenshots, MacroFab quotes

## MacroFab quote (Standard tier)
| Qty | Total | Per board | Lead time |
|---|---|---|---|
| 1 | $698.94 | $698.94 | 17 days |
| 10 | $835.23 | $83.52 | 17 days |
| 100 | $1,500.55 | $15.01 | 23 days |
| 1000 | $9,085.79 | $9.09 | 33 days |

Per-board cost drops ~77x from 1 to 1000 because the one-time setup costs are spread over more boards.