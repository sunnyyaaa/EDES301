# NeuroSwitch PCB – EDES301 Project 2
Author: Sunny Yu

PocketBeagle cape for the NeuroSwitch (Project 1): a BioAmp EXG Pill reads EOG signals, and a double blink toggles three LEDs.

## Board
- Size: 68.5 x 69.0 mm (2.70" x 2.72"), 2 layers, GND pour on bottom
- J1: BioAmp EXG Pill (VCC / GND / OUT)
- R1/R2: 10k/10k divider, OUT -> AIN0 (P1_19), keeps the ADC input <= 1.8 V
- D1-D3 + R3-R5 (330R): LEDs on P2_2 / P2_4 / P2_6
- Custom library part: hardware/lib/PocketBeagle (symbol + footprint); the library also holds the resistor, LED and header parts used on the board
- Design rules: 10 mil signal / 15 mil power and GND traces

## Files
- hardware/ : KiCad project and library
- neuroswitch_schematic.pdf : schematic PDF
- hardware/MFG/ : gerbers, drill, BOM, placement
- docs/ : mechanical diagram, PCB top/bottom screenshots, MacroFab quotes

## MacroFab quote (Standard tier)
PCB + assembly. J1 and U1 are through-hole and marked DNP (hand soldered), so they are not in the price.

| Qty | Total | Per board | Lead time |
|---|---|---|---|
| 1 | $658.28 | $658.28 | 18 days |
| 10 | $753.52 | $75.35 | 18 days |
| 100 | $1,169.37 | $11.69 | 23 days |
| 1000 | $6,761.70 | $6.76 | 33 days |

Per-board cost drops ~97x from 1 to 1000 because the one-time setup costs are spread over more boards.