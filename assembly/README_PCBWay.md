# PCBWay SMT assembly package

Board: **c1101pcb** — ESP32-S3 SuperMini to CC1101 433 MHz carrier  
Size: **55 × 48 mm**, 2 layers, 1.6 mm FR4, 1 oz copper

## Order

Upload the Gerbers from `c1101pcb_gerbers.zip` (or the `gerbers/` files
inside this package), select **SMT assembly**, and upload:

- `PCBWay_BOM.csv` — six top-side 0805 parts
- `PCBWay_CPL.csv` — centroid/pick-and-place, top side only
- `assembly_top.pdf` — annotated top assembly drawing with LED polarity
- `assembly_bottom.pdf` — bottom reference (no SMT parts)

`c1101pcb_pcbway_assembly.zip` contains all of the above plus the Gerber
and drill files.

## SMT parts

| Ref | Value | Package | Rotation | Suggested MPN |
|---|---|---|---|---|
| R1 | 10k | 0805 | 90° | RC0805FR-0710KL |
| R2 | 0R | 0805 | 0° | RC0805JR-070RL |
| R3 | 1k | 0805 | 0° | RC0805FR-071KL |
| D1 | Red LED | 0805 | 180° | NCD0805R1 |
| C1 | 10uF | 0805 | 90° | CL21A106KPFNNNE |
| C2 | 100nF | 0805 | 90° | CC0805KRX7R9BB104 |

The BOM also lists LCSC part numbers as sourcing hints. The MPNs and
LCSC numbers are suggestions; confirm availability and specifications
before placing a turn-key order.

## Not fitted by PCBWay

- **U1** — 2×10, 2.54 mm ESP32-S3 SuperMini socket (THT)
- **U2** — 2×4, 2.54 mm CC1101 module socket (THT)
- **H1–H4** — M3 non-plated mounting holes
- **M1 / M2** — user-supplied ESP32-S3 SuperMini and CC1101 modules

Only R1, R2, R3, D1, C1 and C2 are in the BOM/CPL. Do not add the
sockets, mounting hardware or modules to the SMT assembly.

## CPL coordinate system

The CPL uses the PCBWay convention:

- Origin: **bottom-left corner of the board outline**
- X increases to the right
- Y increases upwards
- Units: **mm**
- Layer: **Top**

This matches KiCad's footprint-position export when the drill/place
origin is placed at the bottom-left board corner. The board outline in
the Gerbers is 55 × 48 mm (the plotted edge line adds 0.1 mm).

## LED polarity

**D1 is a red 0805 LED.** On this board:

- **Pad 1 = cathode = right-hand pad** (connected to GND)
- **Pad 2 = anode = left-hand pad** (connected through R3 to +3V3)

The CPL rotation for D1 is **180°**. The annotated assembly drawing
marks the cathode with a blue box/arrow. If your LED reel has the
cathode on the opposite side, rotate D1 by 180°.

## Notes

- R2 is a **0 Ω link** between +3V3 and the CC1101 supply. Fit the 0 Ω
  resistor for normal operation; remove it to isolate the radio or
  measure current.
- C1 is 10 µF, ≥10 V, X5R/X7R. C2 is 100 nF, 50 V, X7R.
- All SMT parts are on the top side. The bottom side is a solid ground
  plane with no SMT components.
- The board has no dedicated fiducials; PCBWay can align from the board
  outline and the four M3 holes.
