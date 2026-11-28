# 3D-printable enclosure

Two-piece enclosure for the ESP32-S3 SuperMini + CC1101 433 MHz carrier PCB in
this repository.  The base holds the PCB on four standoffs; the lid is screwed
down with four M3 self-tapping screws.  The USB-C cable exits through the top
wall and the CC1101 SMA/antenna passes through the bottom wall.

![Base with PCB fit check](../previews/box_base_fit.png)

![Lid](../previews/box_lid_preview.png)

## Files

| File | Purpose |
|---|---|
| `c1101pcb_box.scad` | Parametric OpenSCAD source.  Edit the parameters at the top if your module stack or cable/antenna hardware differs. |
| `c1101pcb_box_base.stl` | Printable base, oriented floor-down. |
| `c1101pcb_box_lid.stl` | Printable lid, oriented outside/top-face-down. |
| `make_enclosure.sh` | Re-exports the STLs and preview images. |
| `../previews/box_base_fit.png` | Base + translucent PCB/module fit check, USB end. |
| `../previews/box_base_antenna.png` | Base + mock-up viewed from the CC1101 antenna end. |
| `../previews/box_lid_preview.png` | Lid outside view. |
| `../previews/box_assembly.png` | Exploded assembly preview. |

## Dimensions

| Item | Value |
|---|---|
| Base outside (walls only) | 65.4 × 58.4 × 28.4 mm |
| Base envelope including screw-boss bulges | 68.2 × 61.2 × 28.4 mm |
| Lid | 69.4 × 62.4 × 5.0 mm (3.0 mm plate + 2.0 mm lip) |
| Assembled envelope | 69.4 × 62.4 × 31.4 mm |
| PCB cavity | 59 × 52 × 26 mm |
| PCB position | board x=0…55, y=0…48; PCB bottom 5 mm above the inside floor |
| PCB standoffs | 4× Ø6 × 5 mm high, Ø2.7 mm × 5 mm deep pilot |
| Lid screws | 4× M3 self-tapping, 12 mm long, Ø2.7 mm × 12 mm deep pilot |
| PCB screws | 4× M3 self-tapping, 6 mm long, through the 3.2 mm PCB holes |
| USB-C opening | 14 × 7.5 mm rounded slot, centre x=17.54 mm, z=20.0 mm |
| CC1101 antenna opening | Ø12 mm, centre x=39.5 mm, z=17.7 mm |
| Lid vents | 5 slots over the ESP32-S3, 4 slots over the CC1101 |
| Power-LED window | Ø3 mm through-hole with a Ø5 × 0.8 mm lens recess |

The board coordinates match the KiCad PCB: +X is to the right, +Y is toward
the CC1101 end, and z=0 is the top of the base floor.  The model mirrors the
KiCad Y axis (`board_y()` in the `.scad` file) so its top view matches the
KiCad top view: the ESP32 USB end is at the top, and the CC1101 antenna is at
the bottom.

## Module stack-up assumed

The openings are positioned for the **usual 2.54 mm female headers**, here a
10.5 mm tall variant:

```
PCB top                         z = 6.6 mm
female header                   +10.5 mm
module PCB bottom               z = 17.1 mm
module PCB (≈1.2 mm)            z = 18.3 mm
USB-C connector centre          z ≈ 20.0 mm
CC1101 SMA centre               z ≈ 17.7 mm
```

The USB opening has roughly ±2 mm vertical margin, and the antenna opening is
generous around the SMA barrel.  If you use very low-profile headers, or a
different module variant, change `header_h`, then re-check `usb_center_z` and
`sma_center_z` in the `.scad` file and re-export.  The lid underside is
4.2 mm above the tallest modelled module part (the USB-C connector).

## Printing

Recommended starting point:

- Material: PETG or ASA for an outdoor/UV-exposed installation; PLA is fine
  indoors.
- Layer height: 0.2 mm.
- Perimeters/walls: 4 (the box walls are 3.2 mm).
- Infill: 20–30 %.
- Supports: none required.
- Base: print **floor down**.  The USB-C and antenna holes are horizontal
  openings in vertical walls; their tops bridge.  Most FDM printers handle the
  14 mm USB slot, but if yours strings or sags there, enable supports only for
  the top of that opening.
- Lid: print **outside/top face down**.  The 90° countersinks then print as
  self-supporting cones, and the locating lip rises from the build plate.  Do
  not print the lid with the lip down and the large plate bridging the cavity.
- A brim is optional; the base has a large flat floor and the lid has a large
  flat top surface.

The lid has a 0.2 mm clearance around its locating lip.  If your printer runs
tight, lightly sand the lip or reduce `lip_gap`/scale the lip in the slicer.

## Assembly

1. Print the base and lid.
2. Drop the PCB into the base, aligning its four 3.2 mm mounting holes with the
   standoffs.  The USB end goes toward the 14 × 7.5 mm opening; the CC1101 SMA
   end goes toward the Ø12 mm opening.
3. Secure the PCB with four **M3 × 6 mm self-tapping screws** from the top.
   Do not overtighten; the standoffs are plastic.
4. Plug in the ESP32-S3 SuperMini and CC1101 modules.
5. Screw the 433 MHz antenna onto the CC1101 SMA connector through the Ø12 mm
   hole in the bottom wall.
6. Plug in the USB-C cable through the top-wall opening.  A slim overmould is
   recommended; the opening is 14 mm wide.
7. Fit the lid, engaging the locating lip, and secure it with four
   **M3 × 12 mm self-tapping screws**.  The four lid screws are at the middle
   of the left/right walls and slightly off-centre on the top/bottom walls so
   they clear the USB and antenna openings.

The lid must be removed to reach the ESP32-S3 BOOT and RESET buttons.  The
power LED (D1) is visible through the small window near the CC1101 end; a drop
of clear glue or a short piece of clear filament can be used as a simple lens.

## Hardware summary

| Quantity | Hardware | Use |
|---:|---|---|
| 4 | M3 × 6 mm self-tapping | PCB to standoffs |
| 4 | M3 × 12 mm self-tapping | Lid to base |
| 1 | 433 MHz SMA antenna | CC1101, user-supplied |
| 1 | USB-C cable | ESP32-S3, user-supplied |

If you prefer machine screws and heat-set inserts, enlarge the pilot holes to
the insert manufacturer’s recommendation (typically Ø4.0 mm for M3 inserts)
and adjust the boss diameter/length in the `.scad` source.

## Regenerating

From the repository root:

```bash
./enclosure/make_enclosure.sh
```

This requires OpenSCAD 2021.01 or newer.  The preview commands also use
`xvfb-run` when a display is unavailable; the STLs do not need a display.
