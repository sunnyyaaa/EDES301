import os
names = {"P1_14":"3V3","P1_16":"GND","P1_17":"AIN_GND","P1_19":"AIN0",
         "P2_2":"GPIO59","P2_4":"GPIO58","P2_6":"GPIO57"}
os.makedirs("lib/PocketBeagle.pretty", exist_ok=True)
F = '(effects (font (size 1.27 1.27)))'
pins = []
for side, hdr, x, rot in (("L","P1",-17.78,0),("R","P2",17.78,180)):
    for i in range(1,37):
        n = f"{hdr}_{i}"; y = 44.45-(i-1)*2.54
        pins.append(f'(pin passive line (at {x} {y:.2f} {rot}) (length 5.08) (name "{names.get(n,n)}" {F}) (number "{n}" {F}))')
sym = f'''(kicad_symbol_lib (version 20231120) (generator "edes301")
 (symbol "PocketBeagle" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)
  (property "Reference" "U" (at 0 48.26 0) {F})
  (property "Value" "PocketBeagle" (at 0 -48.26 0) {F})
  (property "Footprint" "PocketBeagle:PocketBeagle" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
  (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
  (symbol "PocketBeagle_0_1" (rectangle (start -12.7 46.99) (end 12.7 -46.99) (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol "PocketBeagle_1_1"
   {chr(10).join(pins)}
  )
 )
)
'''
open("lib/PocketBeagle.kicad_sym","w").write(sym)
pads = []
for hdr, y0 in (("P1",27.94),("P2",2.54)):
    for i in range(1,37):
        k=(i-1)//2; y = y0 - (0 if i%2 else 2.54)
        shape = "rect" if i==1 else "circle"
        pads.append(f'(pad "{hdr}_{i}" thru_hole {shape} (at {k*2.54:.2f} {y:.2f}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask"))')
fp = f'''(footprint "PocketBeagle" (version 20240108) (generator "edes301") (layer "F.Cu")
 (property "Reference" "REF**" (at 0 -4 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
 (property "Value" "PocketBeagle" (at 21.59 34.5 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
 (attr through_hole)
 (fp_rect (start -6.35 -3.81) (end 49.53 31.75) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS"))
 (fp_rect (start -6.35 -3.81) (end 49.53 31.75) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
 {chr(10).join(pads)}
)
'''
open("lib/PocketBeagle.pretty/PocketBeagle.kicad_mod","w").write(fp)
print("OK: lib/PocketBeagle.kicad_sym + lib/PocketBeagle.pretty/")
