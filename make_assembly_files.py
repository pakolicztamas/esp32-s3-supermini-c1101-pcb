#!/usr/bin/env python3
"""Generate the PCBWay SMT assembly package for the c1101pcb carrier.

The board has six top-side 0805 parts.  U1/U2 are 2.54 mm through-hole
sockets, H1-H4 are non-plated mounting holes, and the two radio modules
are user-supplied, so none of those parts belong in the SMT BOM/CPL.

Run with KiCad's Python module on the path, for example:

    PYTHONPATH=/usr/lib/python3/dist-packages python3 make_assembly_files.py

The script expects the current preview PNGs in previews/ and the current
Gerber/drill files in gerbers/.  Run make_previews.py and the KiCad Gerber
export first when the board has changed.

CPL coordinates use the PCBWay convention: the bottom-left corner of the
board outline is (0, 0), X increases to the right, Y increases upwards, and
units are millimetres.  This matches KiCad's footprint-position export when
the drill/place origin is placed at the bottom-left board corner.
"""

from __future__ import annotations

import csv
import zipfile
from pathlib import Path

import pcbnew
from PIL import Image, ImageChops, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
BOARD_PATH = ROOT / "c1101pcb.kicad_pcb"
ASSEMBLY_DIR = ROOT / "assembly"
GERBER_DIR = ROOT / "gerbers"
PREVIEW_DIR = ROOT / "previews"
ZIP_PATH = ASSEMBLY_DIR / "c1101pcb_pcbway_assembly.zip"

BOARD_W_MM = 55.0
BOARD_H_MM = 48.0
EDGE_LINE_MM = 0.1

# Suggested turn-key parts.  PCBWay sources by MPN; the LCSC number is an
# additional sourcing hint.  Confirm availability and LED polarity before
# placing the assembly order.
PARTS = {
    "R1": {
        "value": "10k",
        "mpn": "RC0805FR-0710KL",
        "manufacturer": "YAGEO",
        "description": "10k 0805 1% 0.125W resistor",
        "lcsc": "C84376",
        "notes": "CS/CSN pull-up to +3V3",
    },
    "R2": {
        "value": "0R",
        "mpn": "RC0805JR-070RL",
        "manufacturer": "YAGEO",
        "description": "0 ohm 0805 5% 0.125W resistor",
        "lcsc": "C96345",
        "notes": "CC1101 supply link; remove to isolate/measure",
    },
    "R3": {
        "value": "1k",
        "mpn": "RC0805FR-071KL",
        "manufacturer": "YAGEO",
        "description": "1k 0805 1% 0.125W resistor",
        "lcsc": "C95781",
        "notes": "Power LED series resistor",
    },
    "D1": {
        "value": "RED LED",
        "mpn": "NCD0805R1",
        "manufacturer": "NationStar",
        "description": "Red 0805 LED, 1.6-2.6V, 20mA",
        "lcsc": "C84256",
        "notes": "Power LED; pad 1 = cathode = right, pad 2 = anode = left",
    },
    "C1": {
        "value": "10uF",
        "mpn": "CL21A106KPFNNNE",
        "manufacturer": "Samsung Electro-Mechanics",
        "description": "10uF 0805 10V X5R ceramic capacitor",
        "lcsc": "C17024",
        "notes": "CC1101 bulk decoupling",
    },
    "C2": {
        "value": "100nF",
        "mpn": "CC0805KRX7R9BB104",
        "manufacturer": "YAGEO",
        "description": "100nF 0805 50V X7R ceramic capacitor",
        "lcsc": "C49678",
        "notes": "CC1101 high-frequency decoupling",
    },
}

SMD_ORDER = ["R1", "R2", "R3", "D1", "C1", "C2"]


def mm(value: int) -> float:
    return pcbnew.ToMM(value)


def load_board() -> pcbnew.BOARD:
    if not BOARD_PATH.exists():
        raise SystemExit(f"Missing board: {BOARD_PATH}")
    return pcbnew.LoadBoard(str(BOARD_PATH))


def find_smd_parts(board: pcbnew.BOARD) -> dict[str, pcbnew.FOOTPRINT]:
    found: dict[str, pcbnew.FOOTPRINT] = {}
    for fp in board.GetFootprints():
        ref = str(fp.GetReference())
        pads = list(fp.Pads())
        smd_pads = [p for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
        tht_pads = [p for p in pads if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
        if smd_pads:
            if tht_pads:
                raise SystemExit(f"{ref}: mixed SMD/THT footprint is not supported")
            found[ref] = fp

    expected = set(SMD_ORDER)
    if set(found) != expected:
        raise SystemExit(
            "SMD reference mismatch: expected "
            f"{sorted(expected)}, found {sorted(found)}"
        )

    for ref in SMD_ORDER:
        fp = found[ref]
        if fp.GetLayer() != pcbnew.F_Cu:
            raise SystemExit(f"{ref}: SMT part is not on the top layer")
        if len(list(fp.Pads())) != 2:
            raise SystemExit(f"{ref}: expected exactly two pads")

    return found


def validate_polarity(board: pcbnew.BOARD) -> None:
    """Check the LED/resistor nets so the assembly notes stay accurate."""
    d1 = board.FindFootprintByReference("D1")
    r3 = board.FindFootprintByReference("R3")
    if d1 is None or r3 is None:
        raise SystemExit("D1/R3 missing from board")

    d1_nets = {str(p.GetNumber()): str(p.GetNetname()) for p in d1.Pads()}
    r3_nets = {str(p.GetNumber()): str(p.GetNetname()) for p in r3.Pads()}
    if d1_nets.get("1") != "GND" or d1_nets.get("2") != "LED_A":
        raise SystemExit(f"D1 polarity/nets changed: {d1_nets}")
    if r3_nets.get("1") != "+3V3" or r3_nets.get("2") != "LED_A":
        raise SystemExit(f"R3 polarity/nets changed: {r3_nets}")


def write_bom(parts: dict[str, pcbnew.FOOTPRINT]) -> Path:
    path = ASSEMBLY_DIR / "PCBWay_BOM.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "Line#",
                "Qty",
                "Designator",
                "MPN",
                "Manufacturer",
                "Description",
                "Package",
                "Type",
                "LCSC Part #",
                "Notes",
            ]
        )
        for line, ref in enumerate(SMD_ORDER, start=1):
            data = PARTS[ref]
            writer.writerow(
                [
                    line,
                    1,
                    ref,
                    data["mpn"],
                    data["manufacturer"],
                    data["description"],
                    "0805",
                    "SMD",
                    data["lcsc"],
                    data["notes"],
                ]
            )
    return path


def cpl_rows(parts: dict[str, pcbnew.FOOTPRINT]) -> list[list[str]]:
    rows: list[list[str]] = []
    for ref in SMD_ORDER:
        fp = parts[ref]
        pos = fp.GetPosition()
        x = mm(pos.x)
        y = BOARD_H_MM - mm(pos.y)
        rotation = fp.GetOrientationDegrees() % 360.0
        rows.append(
            [
                ref,
                f"{x:.3f}",
                f"{y:.3f}",
                "Top",
                f"{rotation:.1f}",
            ]
        )
    return rows


def write_cpl(parts: dict[str, pcbnew.FOOTPRINT]) -> Path:
    path = ASSEMBLY_DIR / "PCBWay_CPL.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        writer.writerows(cpl_rows(parts))
    return path


def load_preview(name: str) -> Image.Image:
    path = PREVIEW_DIR / name
    if not path.exists():
        raise SystemExit(
            f"Missing {path}. Regenerate previews with make_previews.py first."
        )
    image = Image.open(path).convert("RGB")
    background = Image.new("RGB", image.size, (255, 255, 255))
    bbox = ImageChops.difference(image, background).getbbox()
    if bbox:
        image = image.crop(bbox)
    return image


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", size)


def board_px(
    x_mm: float,
    y_mm: float,
    board_x: int,
    board_y: int,
    board_w: int,
    board_h: int,
) -> tuple[float, float]:
    """Map a KiCad board coordinate to a pixel in the cropped board image."""
    x0 = -EDGE_LINE_MM / 2.0
    y0 = -EDGE_LINE_MM / 2.0
    span_x = BOARD_W_MM + EDGE_LINE_MM
    span_y = BOARD_H_MM + EDGE_LINE_MM
    return (
        board_x + (x_mm - x0) / span_x * board_w,
        board_y + (y_mm - y0) / span_y * board_h,
    )


def draw_arrow(
    draw: ImageDraw.ImageDraw,
    start: tuple[float, float],
    end: tuple[float, float],
    color: tuple[int, int, int],
    width: int = 5,
) -> None:
    draw.line([start, end], fill=color, width=width)
    # Small arrowhead at the end.
    x0, y0 = start
    x1, y1 = end
    dx, dy = x1 - x0, y1 - y0
    length = max((dx * dx + dy * dy) ** 0.5, 1.0)
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    head = 18
    wing = 9
    draw.polygon(
        [
            (x1, y1),
            (x1 - ux * head + px * wing, y1 - uy * head + py * wing),
            (x1 - ux * head - px * wing, y1 - uy * head - py * wing),
        ],
        fill=color,
    )


def compose_drawing(
    preview_name: str,
    output_stem: str,
    title: str,
    subtitle: str,
    note_lines: list[str],
    annotate_d1: bool,
    show_table: bool = True,
    panel_title: str = "PCBWay SMT ASSEMBLY",
    panel_subtitle: str = "Top side only  |  6 parts  |  all 0805",
) -> tuple[Path, Path]:
    image = load_preview(preview_name)

    board_h = 1180
    board_w = round(image.width * board_h / image.height)
    image = image.resize((board_w, board_h), Image.LANCZOS)

    margin = 55
    header_h = 155
    gap = 45
    panel_w = 1080
    footer_h = 95
    canvas_w = margin * 2 + board_w + gap + panel_w
    canvas_h = margin + header_h + board_h + 30 + footer_h
    canvas = Image.new("RGB", (canvas_w, canvas_h), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    title_font = font(50, bold=True)
    subtitle_font = font(29)
    panel_title_font = font(37, bold=True)
    panel_sub_font = font(26)
    table_head_font = font(26, bold=True)
    table_font = font(25)
    note_font = font(27)
    footer_font = font(24)

    draw.text((margin, 35), title, fill=(0, 0, 0), font=title_font)
    draw.text((margin, 102), subtitle, fill=(55, 55, 55), font=subtitle_font)

    board_x = margin
    board_y = margin + header_h
    canvas.paste(image, (board_x, board_y))

    panel_x = board_x + board_w + gap
    panel_y = board_y
    draw.rounded_rectangle(
        [panel_x, panel_y, panel_x + panel_w, panel_y + board_h],
        radius=18,
        outline=(25, 25, 25),
        width=3,
        fill=(252, 252, 252),
    )

    px = panel_x + 30
    py = panel_y + 22
    draw.text((px, py), panel_title, fill=(0, 0, 0), font=panel_title_font)
    draw.text(
        (px, py + 50),
        panel_subtitle,
        fill=(55, 55, 55),
        font=panel_sub_font,
    )

    if show_table:
        table_y = py + 103
        columns = [
            (px, "Ref"),
            (px + 95, "Value"),
            (px + 300, "Package"),
            (px + 445, "Rot"),
            (px + 555, "Suggested MPN"),
        ]
        for col_x, heading in columns:
            draw.text((col_x, table_y), heading, fill=(0, 0, 0), font=table_head_font)
        draw.line(
            [(px, table_y + 34), (panel_x + panel_w - 30, table_y + 34)],
            fill=(120, 120, 120),
            width=2,
        )

        row_y = table_y + 46
        for ref in SMD_ORDER:
            data = PARTS[ref]
            draw.text((px, row_y), ref, fill=(0, 0, 0), font=table_font)
            draw.text((px + 95, row_y), data["value"], fill=(0, 0, 0), font=table_font)
            draw.text((px + 300, row_y), "0805", fill=(0, 0, 0), font=table_font)
            rotation = {
                "R1": "90",
                "R2": "0",
                "R3": "0",
                "D1": "180",
                "C1": "90",
                "C2": "90",
            }[ref]
            draw.text((px + 445, row_y), rotation, fill=(0, 0, 0), font=table_font)
            draw.text((px + 555, row_y), data["mpn"], fill=(0, 0, 0), font=table_font)
            row_y += 43

        note_y = row_y + 20
        draw.line(
            [(px, note_y - 10), (panel_x + panel_w - 30, note_y - 10)],
            fill=(120, 120, 120),
            width=2,
        )
    else:
        note_y = py + 125
        draw.line(
            [(px, note_y - 10), (panel_x + panel_w - 30, note_y - 10)],
            fill=(120, 120, 120),
            width=2,
        )

    for line in note_lines:
        draw.text((px, note_y), line, fill=(0, 0, 0), font=note_font)
        note_y += 36

    if annotate_d1:
        mark = (0, 90, 220)
        x0, y0 = board_px(30.15, 5.85, board_x, board_y, board_w, board_h)
        x1, y1 = board_px(33.70, 8.15, board_x, board_y, board_w, board_h)
        draw.rounded_rectangle(
            [x0, y0, x1, y1], radius=8, outline=mark, width=6
        )
        # Arrow from the open area to the right-hand (cathode) pad.
        start = board_px(36.0, 7.0, board_x, board_y, board_w, board_h)
        end = board_px(33.9, 7.0, board_x, board_y, board_w, board_h)
        draw_arrow(draw, start, end, mark, width=6)
        label_x, label_y = board_px(36.2, 5.85, board_x, board_y, board_w, board_h)
        draw.text(
            (label_x, label_y),
            "CATHODE",
            fill=mark,
            font=font(24, bold=True),
        )
        label_x, label_y = board_px(36.2, 7.65, board_x, board_y, board_w, board_h)
        draw.text(
            (label_x, label_y),
            "pad 1",
            fill=mark,
            font=font(21, bold=True),
        )

    footer = (
        "Origin: bottom-left (0,0)  |  X right, Y up  |  mm  |  "
        "BOM: PCBWay_BOM.csv  |  CPL: PCBWay_CPL.csv"
    )
    draw.text(
        (margin, canvas_h - footer_h + 30),
        footer,
        fill=(55, 55, 55),
        font=footer_font,
    )

    png_path = ASSEMBLY_DIR / f"{output_stem}.png"
    pdf_path = ASSEMBLY_DIR / f"{output_stem}.pdf"
    canvas.save(png_path, dpi=(300, 300))
    canvas.save(pdf_path, "PDF", resolution=300.0)
    return png_path, pdf_path


def write_readme() -> Path:
    path = ASSEMBLY_DIR / "README_PCBWay.md"
    path.write_text(
        """# PCBWay SMT assembly package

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
""",
        encoding="utf-8",
    )
    return path


def write_zip(files: list[Path]) -> Path:
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    gerbers = sorted(p for p in GERBER_DIR.iterdir() if p.is_file())
    if not gerbers:
        raise SystemExit(
            f"No Gerber files in {GERBER_DIR}. Export Gerbers before running."
        )
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in gerbers:
            archive.write(path, f"gerbers/{path.name}")
        for path in files:
            archive.write(path, path.name)
    return ZIP_PATH


def main() -> None:
    ASSEMBLY_DIR.mkdir(exist_ok=True)
    board = load_board()
    parts = find_smd_parts(board)
    validate_polarity(board)

    if not PREVIEW_DIR.joinpath("top.png").exists():
        raise SystemExit("previews/top.png missing; run make_previews.py first")
    if not PREVIEW_DIR.joinpath("bottom.png").exists():
        raise SystemExit("previews/bottom.png missing; run make_previews.py first")

    bom_path = write_bom(parts)
    cpl_path = write_cpl(parts)

    top_notes = [
        "D1: pad 1 = CATHODE = right (GND)",
        "    pad 2 = ANODE = left (LED_A via R3)",
        "R2: 0 ohm link, +3V3 to CC_PWR",
        "All SMT parts are on the top side.",
        "",
        "NOT FITTED BY PCBWay:",
        "U1, U2 (2.54 mm sockets), H1-H4 (M3)",
        "M1 ESP32-S3 SuperMini, M2 CC1101 module",
        "",
        "CPL origin: bottom-left board corner",
        "X right, Y up, units mm. Board 55 x 48 mm.",
        "Rotations: KiCad footprint angles.",
        "D1 = 180 deg; R1/C1/C2 = 90 deg.",
        "MPNs/LCSC are suggestions; confirm before order.",
    ]
    top_png, top_pdf = compose_drawing(
        "top.png",
        "assembly_top",
        "SMT ASSEMBLY DRAWING - TOP SIDE",
        "c1101pcb  |  ESP32-S3 SuperMini + CC1101 433 MHz carrier  |  55 x 48 mm",
        top_notes,
        annotate_d1=True,
    )

    bottom_notes = [
        "NO SMT COMPONENTS ON THE BOTTOM SIDE.",
        "",
        "U1/U2 are through-hole sockets; H1-H4 are",
        "non-plated mounting holes. The bottom layer",
        "is a solid GND plane.",
        "",
        "Do not place SMT parts on the bottom side.",
        "See assembly_top.pdf for the complete SMT",
        "BOM/CPL and LED polarity.",
    ]
    bottom_png, bottom_pdf = compose_drawing(
        "bottom.png",
        "assembly_bottom",
        "BOTTOM SIDE - NO SMT COMPONENTS",
        "c1101pcb  |  bottom reference only  |  55 x 48 mm",
        bottom_notes,
        annotate_d1=False,
        show_table=False,
        panel_title="BOTTOM SIDE REFERENCE",
        panel_subtitle="No SMT parts  |  through-hole only",
    )

    readme_path = write_readme()
    zip_path = write_zip(
        [
            bom_path,
            cpl_path,
            top_pdf,
            top_png,
            bottom_pdf,
            bottom_png,
            readme_path,
        ]
    )

    print(f"Wrote {bom_path.relative_to(ROOT)}")
    print(f"Wrote {cpl_path.relative_to(ROOT)}")
    for path in (top_pdf, top_png, bottom_pdf, bottom_png, readme_path, zip_path):
        print(f"Wrote {path.relative_to(ROOT)}")
    print("\nCPL (bottom-left origin, mm, top side):")
    for row in cpl_rows(parts):
        print("  " + "  ".join(row))


if __name__ == "__main__":
    main()
