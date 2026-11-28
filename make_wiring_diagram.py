#!/usr/bin/env python3
"""Create the wiring diagram (SVG + PNG) for the carrier board.

The main panel shows the eight connections between the ESP32-S3
SuperMini right header and the CC1101 2x4 header.  R2 is drawn inline
in the 3V3 feed and C1/C2 across the CC1101 supply.  The bottom strip
contains the CS pull-up, the power LED and the physical CC1101 header
orientation.
"""
import os

import cairosvg

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "docs")

INK = "#1f2937"
MUTED = "#6b7280"
GRID = "#cbd5e1"
PANEL = "#f8fafc"
BORDER = "#94a3b8"

C_3V3 = "#dc2626"
C_GND = "#111827"
C_MISO = "#2563eb"
C_SCK = "#7c3aed"
C_MOSI = "#16a34a"
C_CS = "#d97706"
C_GDO0 = "#0891b2"
C_GDO2 = "#db2777"
C_PWR = "#ea580c"

FONT = "DejaVu Sans, Arial, sans-serif"


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;"))


def line(x1, y1, x2, y2, color, w=3, dash=None, cap="round"):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<line x1="%g" y1="%g" x2="%g" y2="%g" stroke="%s" '
            'stroke-width="%g" stroke-linecap="%s"%s/>\n'
            % (x1, y1, x2, y2, color, w, cap, d))


def rect(x, y, w, h, fill="none", stroke=INK, sw=1.5, rx=0, dash=None):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    return ('<rect x="%g" y="%g" width="%g" height="%g" rx="%g" '
            'fill="%s" stroke="%s" stroke-width="%g"%s/>\n'
            % (x, y, w, h, rx, fill, stroke, sw, d))


def circle(cx, cy, r, fill="none", stroke="none", sw=0):
    return ('<circle cx="%g" cy="%g" r="%g" fill="%s" stroke="%s" '
            'stroke-width="%g"/>\n' % (cx, cy, r, fill, stroke, sw))


def text(x, y, s, size=16, color=INK, anchor="start", weight="normal",
         family=FONT, style="normal", opacity=1.0):
    return ('<text x="%g" y="%g" font-family="%s" font-size="%g" '
            'fill="%s" text-anchor="%s" font-weight="%s" font-style="%s" '
            'opacity="%g">%s</text>\n'
            % (x, y, family, size, color, anchor, weight, style, opacity,
               esc(s)))


def chip(x, y, w, h, label, color):
    return (rect(x, y, w, h, fill="#ffffff", stroke=color, sw=1.6, rx=4) +
            text(x + w / 2, y + h / 2 + 5, label, size=12, color=color,
                 anchor="middle", weight="bold"))


def junction(x, y, color):
    return circle(x, y, 5.5, fill=color)


def resistor(x, y, w=80, h=28, label="", color=INK):
    """Horizontal resistor centred on (x, y)."""
    s = rect(x - w / 2, y - h / 2, w, h, fill="#ffffff", stroke=color,
             sw=2, rx=3)
    if label:
        s += text(x, y - h / 2 - 10, label, size=13, color=color,
                  anchor="middle", weight="bold")
    return s


def vresistor(x, y1, y2, label="", color=INK, side="right"):
    """Vertical resistor between y1 and y2, body in the middle."""
    cy = (y1 + y2) / 2
    s = line(x, y1, x, cy - 30, color, 2.5)
    s += line(x, cy + 30, x, y2, color, 2.5)
    s += rect(x - 14, cy - 30, 28, 60, fill="#ffffff", stroke=color, sw=2,
              rx=3)
    if label:
        tx = x + 24 if side == "right" else x - 24
        an = "start" if side == "right" else "end"
        s += text(tx, cy + 5, label, size=13, color=color, anchor=an,
                  weight="bold")
    return s


def cap(x, y1, y2, label="", color=INK, side="right"):
    """Vertical capacitor between y1 (top) and y2 (bottom)."""
    cy = (y1 + y2) / 2
    s = line(x, y1, x, cy - 6, color, 2.5)
    s += line(x, cy + 6, x, y2, color, 2.5)
    s += line(x - 16, cy - 6, x + 16, cy - 6, color, 3.5)
    s += line(x - 16, cy + 6, x + 16, cy + 6, color, 3.5)
    if label:
        tx = x + 24 if side == "right" else x - 24
        an = "start" if side == "right" else "end"
        s += text(tx, cy + 5, label, size=13, color=color, anchor=an,
                  weight="bold")
    return s


def led(x, y1, y2, label=""):
    """Vertical LED, anode at top, cathode at bottom."""
    cy = (y1 + y2) / 2
    s = line(x, y1, x, cy - 14, C_MOSI, 2.5)
    s += line(x, cy + 12, x, y2, C_GND, 2.5)
    s += ('<path d="M %g %g L %g %g L %g %g Z" fill="#ffffff" stroke="%s" '
          'stroke-width="2.5"/>\n'
          % (x - 14, cy - 14, x + 14, cy - 14, x, cy + 10, C_MOSI))
    s += line(x - 16, cy + 10, x + 16, cy + 10, C_GND, 3.5)
    # two little arrows
    for dx in (-22, -32):
        s += line(x + dx, cy + 24, x + dx + 12, cy + 36, C_MOSI, 1.8)
        s += line(x + dx + 12, cy + 36, x + dx + 7, cy + 30, C_MOSI, 1.8)
        s += line(x + dx + 12, cy + 36, x + dx + 5, cy + 35, C_MOSI, 1.8)
    if label:
        s += text(x + 30, cy + 8, label, size=13, color=INK, anchor="start",
                  weight="bold")
    return s


def main():
    os.makedirs(OUT, exist_ok=True)
    W, H = 1600, 1260
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n',
           '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
           'viewBox="0 0 %d %d">\n' % (W, H, W, H),
           rect(0, 0, W, H, fill="#ffffff", stroke="none", sw=0)]

    out.append(text(60, 52, "ESP32-S3 SuperMini  \u2194  CC1101 433 MHz", 30,
                    INK, weight="bold"))
    out.append(text(60, 82, "Carrier board wiring \u2014 all logic is 3.3 V. "
                    "Pin numbers are the module header pins.", 16, MUTED))

    # ---- main module blocks -------------------------------------------
    out.append(rect(70, 116, 450, 716, fill=PANEL, stroke=BORDER, sw=2, rx=12))
    out.append(rect(1160, 116, 360, 716, fill=PANEL, stroke=BORDER, sw=2,
                    rx=12))
    out.append(text(295, 152, "ESP32-S3 SuperMini", 21, INK, anchor="middle",
                    weight="bold"))
    out.append(text(295, 178, "right header \u00b7 USB at top", 14, MUTED,
                    anchor="middle"))
    out.append(text(1340, 152, "CC1101 433 MHz", 21, INK, anchor="middle",
                    weight="bold"))
    out.append(text(1340, 178, "2\u00d74 header \u00b7 SMA at bottom", 14,
                    MUTED, anchor="middle"))

    esp = [
        ("18", "5V", 230, None),
        ("17", "GND", 290, C_GND),
        ("16", "3V3", 350, C_3V3),
        ("15", "GPIO13", 430, C_MISO),
        ("14", "GPIO12", 490, C_SCK),
        ("13", "GPIO11", 550, C_MOSI),
        ("12", "GPIO10", 610, C_CS),
        ("11", "GPIO9", 670, C_GDO0),
        ("10", "GPIO8", 730, C_GDO2),
    ]
    for num, name, y, color in esp:
        out.append(rect(505, y - 8, 22, 16, fill="#ffffff", stroke=BORDER,
                        sw=1.2, rx=8))
        out.append(text(490, y + 5, num, 13, MUTED, anchor="end",
                        family="DejaVu Sans Mono, monospace"))
        out.append(text(462, y + 6, name, 17, color or INK, anchor="end",
                        weight="bold"))
        if color is None:
            out.append(text(540, y + 5, "NC", 12, MUTED, weight="bold"))

    out.append(text(295, 778, "Left header not used:", 14, MUTED,
                    anchor="middle", weight="bold"))
    out.append(text(295, 800, "TX, RX, GPIO1\u2013GPIO7",
                    13, MUTED, anchor="middle"))
    out.append(text(295, 818, "GPIO48 drives the onboard RGB LED",
                    11, MUTED, anchor="middle"))

    cc = [
        ("1", "GND", 290, C_GND),
        ("2", "VCC", 230, C_PWR),
        ("7", "MISO", 430, C_MISO),
        ("5", "SCK", 490, C_SCK),
        ("6", "MOSI", 550, C_MOSI),
        ("4", "CSN", 610, C_CS),
        ("3", "GDO0", 670, C_GDO0),
        ("8", "GDO2", 730, C_GDO2),
    ]
    for num, name, y, color in cc:
        out.append(rect(1148, y - 8, 22, 16, fill="#ffffff", stroke=BORDER,
                        sw=1.2, rx=8))
        out.append(text(1180, y + 5, num, 13, MUTED, anchor="start",
                        family="DejaVu Sans Mono, monospace"))
        out.append(text(1208, y + 6, name, 17, color, anchor="start",
                        weight="bold"))

    out.append(text(1340, 778, "Antenna / SMA keep-out", 14, C_CS,
                    anchor="middle", weight="bold"))
    out.append(text(1340, 804, "VCC: 3.3 V only", 14, C_3V3,
                    anchor="middle", weight="bold"))
    out.append(line(1190, 760, 1490, 760, C_CS, 1.4, dash="6 6"))
    # SMA connector stub
    out.append(rect(1250, 832, 180, 34, fill="#e2e8f0", stroke=INK, sw=2,
                    rx=6))
    out.append(text(1340, 855, "SMA", 16, INK, anchor="middle",
                    weight="bold"))

    # ---- main wires ----------------------------------------------------
    # GND
    out.append(line(530, 290, 1148, 290, C_GND, 4))
    # 3V3 -> R2 -> CC_PWR -> VCC
    out.append(line(530, 350, 890, 350, C_3V3, 4))
    out.append(resistor(930, 350, 80, 30, "R2  0\u03a9", C_3V3))
    out.append(line(970, 350, 1015, 350, C_PWR, 4))
    out.append(line(1015, 350, 1015, 230, C_PWR, 4))
    out.append(line(1015, 230, 1148, 230, C_PWR, 4))
    out.append(text(1000, 236, "remove R2 to isolate", 11, MUTED,
                    anchor="end"))
    out.append(text(1000, 252, "or measure current", 11, MUTED, anchor="end"))
    out.append(text(1000, 276, "CC_PWR", 13, C_PWR, anchor="end",
                    weight="bold"))

    for name, y, color in [("MISO", 430, C_MISO), ("SCK", 490, C_SCK),
                           ("MOSI", 550, C_MOSI), ("CS", 610, C_CS),
                           ("GDO0", 670, C_GDO0), ("GDO2", 730, C_GDO2)]:
        out.append(line(530, y, 1148, y, color, 3.2))
        out.append(text(840, y - 9, name, 12, color, anchor="middle",
                        weight="bold"))

    # decoupling across CC_PWR and GND
    out.append(line(1015, 230, 1120, 230, C_PWR, 4))
    out.append(cap(1052, 230, 290, "", C_PWR))
    out.append(cap(1105, 230, 290, "", C_PWR))
    out.append(text(1052, 321, "C1 10\u00b5F", 12, C_PWR, anchor="middle",
                    weight="bold"))
    out.append(text(1105, 339, "C2 100nF", 12, C_PWR, anchor="middle",
                    weight="bold"))
    for x in (1015, 1052, 1105):
        out.append(junction(x, 230, C_PWR))
    for x in (1052, 1105):
        out.append(junction(x, 290, C_GND))

    # annotations for the parts shown in the detail strip
    out.append(junction(820, 610, C_CS))
    out.append(line(820, 610, 820, 632, C_CS, 1.4, dash="4 4"))
    out.append(text(832, 643, "R1 10 k\u03a9 pull-up to +3V3", 12, C_CS,
                    weight="bold"))
    out.append(junction(690, 350, C_3V3))
    out.append(line(690, 350, 690, 372, C_3V3, 1.4, dash="4 4"))
    out.append(text(702, 383, "D1 power LED + R3 1 k\u03a9 to GND", 12, C_3V3,
                    weight="bold"))

    # ---- legend ---------------------------------------------------------
    lx, ly = 60, 1215
    out.append(text(lx, ly - 26, "Net colours", 14, INK, weight="bold"))
    legend = [("+3V3", C_3V3), ("GND", C_GND), ("MISO", C_MISO),
              ("SCK", C_SCK), ("MOSI", C_MOSI), ("CS", C_CS),
              ("GDO0", C_GDO0), ("GDO2", C_GDO2), ("CC_PWR", C_PWR)]
    x = lx
    for name, color in legend:
        out.append(line(x, ly, x + 30, ly, color, 4))
        out.append(text(x + 38, ly + 5, name, 12, INK))
        x += 38 + len(name) * 8 + 26

    # ---- bottom detail strip -------------------------------------------
    top = 930
    panels = [(70, 520), (550, 1010), (1040, 1520)]
    for x1, x2 in panels:
        out.append(rect(x1, top, x2 - x1, 250, fill=PANEL, stroke=BORDER,
                        sw=2, rx=12))

    # A: CS pull-up
    out.append(text(100, 968, "CS pull-up", 17, INK, weight="bold"))
    out.append(line(100, 1000, 480, 1000, C_3V3, 3.5))
    out.append(text(100, 992, "+3V3", 12, C_3V3, weight="bold"))
    out.append(vresistor(290, 1000, 1090, "R1  10 k\u03a9", C_CS))
    out.append(line(290, 1090, 290, 1140, C_CS, 3.5))
    out.append(line(100, 1140, 480, 1140, C_CS, 3.5))
    out.append(text(480, 1133, "CS", 13, C_CS, anchor="end", weight="bold"))
    out.append(text(100, 1162, "Keeps CSN high while the ESP32 is reset or "
                    "before firmware starts.", 11, MUTED))

    # B: power LED
    out.append(text(580, 968, "Power indicator", 17, INK, weight="bold"))
    out.append(line(580, 1000, 960, 1000, C_3V3, 3.5))
    out.append(text(580, 992, "+3V3", 12, C_3V3, weight="bold"))
    out.append(vresistor(690, 1000, 1090, "R3  1 k\u03a9", C_3V3))
    out.append(line(690, 1090, 690, 1100, C_3V3, 3.5))
    out.append(line(690, 1100, 800, 1100, C_3V3, 3.5))
    out.append(led(800, 1100, 1140, "D1"))
    out.append(line(580, 1140, 960, 1140, C_GND, 3.5))
    out.append(text(580, 1133, "GND", 12, C_GND, weight="bold"))
    out.append(text(580, 1162, "0805 LED; ~2 mA with 1 k\u03a9 at 3.3 V.",
                    11, MUTED))

    # C: CC1101 header orientation
    out.append(text(1070, 968, "CC1101 header \u2014 top view", 17, INK,
                    weight="bold"))
    hx = [1140, 1200, 1260, 1320]
    hy = [1020, 1072]
    top_row = ["7", "5", "3", "1"]
    bot_row = ["8", "6", "4", "2"]
    for i, x in enumerate(hx):
        for j, (num, row) in enumerate([(top_row[i], hy[0]),
                                        (bot_row[i], hy[1])]):
            is_pin1 = num == "1"
            out.append(circle(x, row, 18, fill="#ffffff",
                              stroke=C_CS if is_pin1 else BORDER,
                              sw=3 if is_pin1 else 1.8))
            out.append(text(x, row + 6, num, 15, INK if is_pin1 else MUTED,
                            anchor="middle", weight="bold",
                            family="DejaVu Sans Mono, monospace"))
    out.append(text(1348, 1026, "pin 1", 12, C_CS, anchor="start",
                    weight="bold"))
    out.append(rect(1170, 1112, 180, 34, fill="#e2e8f0", stroke=INK, sw=2,
                    rx=6))
    out.append(text(1260, 1135, "SMA", 14, INK, anchor="middle",
                    weight="bold"))
    out.append(text(1070, 1162, "Pin 1 = top-right with the SMA at the "
                    "bottom.", 11, MUTED))
    out.append(text(1070, 1176, "Verify your module pinout before "
                    "soldering.", 11, MUTED))

    out.append('</svg>\n')
    svg = os.path.join(OUT, "wiring_diagram.svg")
    with open(svg, "w", encoding="utf-8") as f:
        f.write("".join(out))
    print("wrote", svg)

    png = os.path.join(OUT, "wiring_diagram.png")
    cairosvg.svg2png(url=svg, write_to=png, output_width=1600,
                     background_color="white")
    print("wrote", png)


if __name__ == "__main__":
    main()
