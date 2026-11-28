# ESP32-S3 SuperMini ↔ CC1101 433 MHz carrier board

A two-layer carrier PCB that connects an **ESP32-S3 SuperMini** to a
**CC1101 433 MHz module** (the common 2×4-header breakout with SMA
connector). Both modules plug into 2.54 mm sockets, so they can be
removed or swapped.

![Top and bottom preview](previews/board_preview.png)

## Board at a glance

| Item | Value |
|---|---|
| Board size | 55.0 × 48.0 mm (nominal Edge.Cuts) |
| Layers | 2 (F.Cu / B.Cu), 1.6 mm FR4, 1 oz copper |
| Finish | HASL or ENIG; solder mask both sides |
| Minimum trace / space | 0.20 mm / 0.20 mm (signals routed at 0.25 mm, power at 0.50 mm) |
| Vias | 0.60 mm diameter / 0.30 mm drill |
| Mounting | 4 × M3 non-plated holes, 3.2 mm, 4 mm from the board edges |
| Module sockets | U1: 2×10, 2.54 mm; U2: 2×4, 2.54 mm |
| DRC status | 0 violations, 0 unconnected pads (KiCad 9.0.2) |
| RF | 433 MHz ISM; SMA is on the CC1101 module, not on the carrier |

Top copper carries the signals and a ground pour; the bottom copper is a
solid ground plane with one short GDO2 link. Both layers have copper-free
keep-outs under the ESP32 PCB antenna and the CC1101 SMA/antenna area.

### Routing detail

![Top-layer routing detail](previews/route_zoom.png)

GDO2 is the only bottom-layer signal; see
[`previews/routing_bottom.png`](previews/routing_bottom.png).

## Wiring diagram

![Wiring diagram](docs/wiring_diagram.png)

The diagram is also available as a scalable
[SVG](docs/wiring_diagram.svg). The pin table below is the authoritative
connection list.

## Pin mapping

### ESP32-S3 SuperMini orientation

Viewed from the top with the **USB connector at the top**:

- Pin 1 is the **top-left** pad.
- Pins **1–10** run down the left header.
- Pin **11** is the **bottom-right** pad; pins **11–20** run up the right
  header.
- This board uses only the **right header (pins 11–20)**. The left header
  (GPIO48, TX, RX, GPIO1–GPIO7) is not connected.
- GPIO48 also drives the onboard RGB LED on many SuperMini variants.

### CC1101 module orientation

Viewed from the top with the **SMA connector at the bottom**, the 2×4
header is at the top:

- **Pin 1 is top-right.**
- Top row, left → right: **7, 5, 3, 1**
- Bottom row, left → right: **8, 6, 4, 2**
- Pin 1 is **GND**; it should show continuity to the SMA shell/ground.

The board silk marks `USB` at the ESP32 end, `1` at ESP32 pin 1, and `1` next to CC1101 pin 1.

### Connections

| ESP32 pin | ESP32 silk | ESP32 GPIO | Net | CC1101 pin | CC1101 signal | Notes |
|---:|---|---|---|---:|---|---|
| 20 | BAT | — | — | — | — | Not connected |
| 19 | 5V | — | — | — | — | Not connected; the board is powered through the ESP32 USB connector |
| 18 | GND | — | GND | 1 | GND | Ground pour / plane |
| 17 | 3V3 | — | +3V3 → CC_PWR | 2 | VCC | Through R2 (0 Ω); C1/C2 decoupling |
| 16 | 13 | GPIO13 | MISO | 7 | MISO | SPI data from radio to ESP32 |
| 15 | 12 | GPIO12 | SCK | 5 | SCK | SPI clock |
| 14 | 11 | GPIO11 | MOSI | 6 | MOSI | SPI data from ESP32 to radio |
| 13 | 10 | GPIO10 | CS | 4 | CSN | Chip select, active low; R1 10 kΩ pull-up to +3V3 |
| 12 | 9 | GPIO9 | GDO0 | 3 | GDO0 | General-purpose digital I/O / packet interrupt |
| 11 | 8 | GPIO8 | GDO2 | 8 | GDO2 | General-purpose digital I/O / carrier sense |

All signals are **3.3 V logic**. No level shifters are required.

## Power

```
ESP32 3V3 (pin 17) ── R2 0Ω ── CC_PWR ── CC1101 VCC (pin 2)
                                  │
                          C1 10µF ─┴─ C2 100nF ── GND
```

- The CC1101 is fed **3.3 V**, not 5 V. Do not connect 5 V to the module
  VCC pin.
- C1 (10 µF) and C2 (100 nF) are local decoupling for the radio. Keep
  them close to U2.
- R2 is a 0 Ω link. Remove it to isolate the radio, insert a current
  meter, or power the CC1101 from an external 3.3 V supply.
- R1 (10 kΩ) holds CSN high while the ESP32 is resetting or before
  firmware configures the pin, preventing the radio from driving MISO.
- A CC1101 draws roughly 15–30 mA in RX/TX. ESP32-S3 Wi-Fi bursts can be
  several hundred mA; use a USB supply and cable that can deliver at
  least 1 A. The SuperMini's onboard 3.3 V regulator must be able to
  supply the ESP32 peaks plus the radio.

## Assembly

1. Solder **R1** first. It sits on the top layer under the ESP32 module,
   between the two socket rows.
2. Solder the **U1 2×10** and **U2 2×4 female headers**, openings facing
   up, on the top side.
3. Solder R2, R3, D1, C1 and C2. D1 is placed with its **anode on the
   left** (toward R3) and **cathode on the right** (toward the GND via).
   See [`assembly/assembly_top.pdf`](assembly/assembly_top.pdf) for the
   annotated SMT placement and polarity.
4. Inspect for bridges, especially around the CC1101 header and the
   ground stitching vias.
5. Insert the modules: ESP32 USB connector at the `USB` silk mark; CC1101
   SMA at the bottom edge, pin 1 at the top-right.
6. Use **nylon M3 screws/standoffs or insulating washers**. The holes are
   non-plated, but metal hardware can still contact the ground pour, so
   insulating washers are a good precaution.

## 3D-printable enclosure

A two-piece, screw-together enclosure is in [`enclosure/`](enclosure/).
It has four PCB standoffs, a 14 × 7.5 mm USB-C opening, a Ø12 mm
CC1101 SMA/antenna opening, lid ventilation slots over both modules, and
a small power-LED window. The parametric OpenSCAD source and printable
STLs are included.

![Base with PCB fit check](previews/box_base_fit.png)

| Enclosure item | Value |
|---|---|
| Base outside (walls only) | 65.4 × 58.4 × 28.4 mm |
| Lid | 69.4 × 62.4 × 5.0 mm (3.0 mm plate + 2.0 mm lip) |
| Assembled envelope | 69.4 × 62.4 × 31.4 mm |
| PCB mounting | 4× Ø6 × 5 mm standoffs, M3 × 6 mm self-tapping screws |
| Lid fixing | 4× M3 × 12 mm self-tapping screws |
| USB-C opening | 14 × 7.5 mm rounded slot, centre x=17.54 mm |
| CC1101 antenna opening | Ø12 mm, centre x=39.5 mm |
| Print orientation | Base floor-down; lid outside/top-face-down; no supports required |

The openings are positioned for standard 10.5 mm female headers (USB-C
centre about 20.0 mm above the base floor, CC1101 SMA centre about
17.7 mm). If you use low-profile or unusually tall headers, adjust
`header_h` and the opening heights in
[`enclosure/c1101pcb_box.scad`](enclosure/c1101pcb_box.scad). See
[`enclosure/README.md`](enclosure/README.md) for print settings,
assembly order and hardware notes.

## Firmware / bring-up

Suggested ESP32-S3 pin constants:

```cpp
#define CC_SCK   12
#define CC_MISO  13
#define CC_MOSI  11
#define CC_CS    10
#define CC_GDO0   9
#define CC_GDO2   8
```

- SPI mode **0** (CPOL = 0, CPHA = 0), MSB first.
- The CC1101 supports SPI clocks up to **6.5 MHz**. Start at 1–4 MHz.
- CS is active low. R1 keeps it high while the ESP32 boots.
- With the **ELECHOUSE CC1101** Arduino library, for example:

```cpp
#include <ELECHOUSE_CC1101_SRC_DRV.h>

void setup() {
  ELECHOUSE_cc1101.setSpiPin(CC_SCK, CC_MISO, CC_MOSI, CC_CS);
  ELECHOUSE_cc1101.Init();
  ELECHOUSE_cc1101.setMHZ(433.92);
  // ELECHOUSE_cc1101.setGDO0(CC_GDO0);
  // ELECHOUSE_cc1101.setGDO2(CC_GDO2);
}
```

- GDO0 and GDO2 are optional; configure them for packet RX/TX, carrier
  sense, or a ready signal as required by your protocol.
- GPIO8/GPIO9 are exposed on the right header of the common SuperMini
  variant used for this layout. Verify your board variant before relying
  on them; some clones use different pin orders or add functions on
  those pins.
- Check your local 433 MHz regulations (duty cycle, power, band) before
  transmitting.

## RF / antenna notes

- The carrier does **not** route RF; the SMA connector and antenna are on
  the CC1101 module. The board only provides mechanical clearance.
- A 433 MHz quarter-wave whip is about **17.3 cm**; a half-wave is about
  **34.6 cm**. Use a proper 50 Ω antenna and keep it away from metal,
  batteries, the USB cable and the ESP32 antenna.
- The copper keep-outs under the ESP32 antenna and around the CC1101 SMA
  must stay free of copper, solder, stickers and metal hardware.
- Do not run the transmitter for long without an antenna. For bench
  tests, fit a dummy load or a short antenna.
- Range depends on antenna, orientation, data rate, environment and
  output power. Start at low power and increase only as needed.

## Module variants — verify before soldering

- **CC1101 body length:** common modules are 28 mm or 30 mm long. The
  header footprint and pin spacing are the same, but this board's silk
  and SMA keep-out are drawn for a **30 mm** body. A 28 mm module fits
  electrically; its SMA sits about 2 mm farther from the board edge and
  the silk outline will be slightly long. Dimension reference:
  [`research/cc1101_dims_big.jpg`](research/cc1101_dims_big.jpg); module
  photo: [`research/cc1101_module.jpg`](research/cc1101_module.jpg).
- **CC1101 pinout:** vendor pinouts are not always identical. Before
  inserting a module, buzz out pin 1 to the SMA shell/ground and confirm
  pin 2 is VCC. The expected order is
  `1 GND, 2 VCC, 3 GDO0, 4 CSN, 5 SCK, 6 MOSI, 7 MISO, 8 GDO2`.
- **CC1101 supply:** many breakouts include a 3.3 V regulator and accept
  5 V, but this board feeds **3.3 V**. That is safe for both regulated
  and 3.3 V-only modules. Never feed 5 V into the VCC pin.
- **ESP32-S3 SuperMini:** pin order varies between clones. Compare your
  board's silkscreen with the reference photo in
  [`research/esp32s3_board.png`](research/esp32s3_board.png) and the
  pinout diagram in
  [`research/esp32s3_pinout.png`](research/esp32s3_pinout.png). If the
  right-header order differs, the pin table above will not match.
- **ESP32 antenna:** the module's PCB antenna is at the bottom end
  (opposite the USB connector). Keep that area clear of copper and metal.

## Fabrication files

The `gerbers/` directory contains:

| File | Layer |
|---|---|
| `c1101pcb-F_Cu.gtl` | Top copper |
| `c1101pcb-B_Cu.gbl` | Bottom copper |
| `c1101pcb-F_Silkscreen.gto` | Top silkscreen |
| `c1101pcb-B_Silkscreen.gbo` | Bottom silkscreen |
| `c1101pcb-F_Mask.gts` | Top solder mask |
| `c1101pcb-B_Mask.gbs` | Bottom solder mask |
| `c1101pcb-F_Paste.gtp` | Top paste (SMD parts only) |
| `c1101pcb-Edge_Cuts.gm1` | Board outline |
| `c1101pcb-PTH.drl` | Plated through holes |
| `c1101pcb-NPTH.drl` | Non-plated holes (M3) |
| `c1101pcb-job.gbrjob` | Gerber job file |

A ready-to-upload archive is at **`c1101pcb_gerbers.zip`**.

### SMT assembly files (PCBWay)

A ready-to-upload SMT package is in [`assembly/`](assembly/):

| File | Purpose |
|---|---|
| `PCBWay_BOM.csv` | Turn-key BOM for the six top-side 0805 parts |
| `PCBWay_CPL.csv` | Centroid/pick-and-place file, top side, mm |
| `assembly_top.pdf` | Annotated top assembly drawing with LED polarity |
| `assembly_bottom.pdf` | Bottom reference; no SMT parts |
| `c1101pcb_pcbway_assembly.zip` | Gerbers, drill files, BOM, CPL and drawings |

Only **R1, R2, R3, D1, C1 and C2** are SMT. The U1/U2 2.54 mm
sockets, H1–H4 mounting holes, and the user-supplied modules are not
in the assembly BOM/CPL. The CPL uses the bottom-left board corner as
`(0,0)`, with X to the right, Y upwards and millimetres as the unit;
this matches KiCad's position export when the drill/place origin is at
the bottom-left corner. D1 is a red 0805 LED: pad 1 is the cathode on
the right (GND) and pad 2 is the anode on the left (LED_A). Suggested
MPNs and LCSC numbers are in the BOM; confirm sourcing and LED polarity
before ordering.

Suggested order settings: 2 layers, 1.6 mm FR4, 1 oz copper, HASL or
ENIG, min trace/space 0.20/0.20 mm, min drill 0.30 mm. The paste layer is
included for completeness; it is only needed if you order SMT assembly of
the 0805 parts.

The final DRC report is [`drc.rpt`](drc.rpt):
**0 DRC violations, 0 unconnected pads, 0 footprint errors.**

## Bill of materials

See [`BOM.csv`](BOM.csv) for the complete board/module BOM. The
SMT-only turn-key BOM with suggested MPNs and LCSC part numbers is
[`assembly/PCBWay_BOM.csv`](assembly/PCBWay_BOM.csv). The ESP32-S3
SuperMini and CC1101 modules are user-supplied and plug into the two
sockets.

## Project files and regeneration

```
c1101pcb/
├── c1101pcb.kicad_pcb       # KiCad 9 board
├── c1101pcb.kicad_pro       # project file
├── c1101pcb.pretty/         # custom module socket footprints
├── fp-lib-table             # local footprint library table
├── gerbers/                 # fabrication output
├── c1101pcb_gerbers.zip     # zipped fabrication output
├── assembly/                # PCBWay SMT BOM, CPL, drawings and zip
├── enclosure/               # OpenSCAD source, STLs and print notes
├── previews/                # board and enclosure previews
├── docs/                    # wiring diagram (SVG + PNG)
├── research/                # module photos and dimension references
├── BOM.csv
├── drc.rpt
├── requirements.txt         # Python preview/doc dependencies
├── generate_board.py        # board generator (pcbnew)
├── make_footprints.py       # custom footprint generator
├── make_previews.py         # PNG/SVG previews
├── make_assembly_files.py   # PCBWay SMT assembly package generator
└── make_wiring_diagram.py   # wiring diagram
```

Regenerate the board and fabrication data with KiCad 9:

```bash
python3 make_footprints.py
python3 generate_board.py

kicad-cli pcb drc --severity-all --format report \
  -o drc.rpt c1101pcb.kicad_pcb

kicad-cli pcb export gerbers -o gerbers/ \
  -l F.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,F.Paste,Edge.Cuts \
  c1101pcb.kicad_pcb

kicad-cli pcb export drill -o gerbers/ --format excellon \
  --drill-origin absolute --excellon-units mm \
  --excellon-separate-th c1101pcb.kicad_pcb

(cd gerbers && python3 -m zipfile -c ../c1101pcb_gerbers.zip *)

# After the board, previews and gerbers are current:
PYTHONPATH=/usr/lib/python3/dist-packages python3 make_assembly_files.py

# Re-export the enclosure STLs and preview images:
./enclosure/make_enclosure.sh
```

`make_assembly_files.py` writes the PCBWay BOM/CPL, annotated assembly
drawings, and `assembly/c1101pcb_pcbway_assembly.zip`. It expects
`previews/top.png`, `previews/bottom.png` and the files in `gerbers/` to
be current; run the preview and Gerber steps first.
`make_enclosure.sh` requires OpenSCAD 2021.01 or newer; it uses
`xvfb-run` for PNG previews when no display is available.

Install the Python preview/documentation dependencies with
`python3 -m pip install -r requirements.txt`. The `pcbnew` module used by
`generate_board.py`, `make_footprints.py` and `make_assembly_files.py`
comes from KiCad 9, not pip.
On Debian/Ubuntu, run the generators with KiCad's Python path, e.g.
`PYTHONPATH=/usr/lib/python3/dist-packages python3 generate_board.py`.
On this machine the preview dependencies are in `/tmp/opencode/venv`; run
`PYTHONPATH=/usr/lib/python3/dist-packages /tmp/opencode/venv/bin/python make_previews.py`
if needed.

## Notes and disclaimer

This is a hobby-level carrier board. The layout was generated and checked
with KiCad 9.0.2, but you should review the plots and verify the module
pinouts against your actual hardware before ordering. The author accepts
no liability for damaged modules, regulatory non-compliance, or other
consequences of building or using this board.

## License

Released under the MIT License. See [LICENSE](LICENSE).
