#!/usr/bin/env python3
"""Create documentation previews from the finished board.

- top/bottom.png : copper + silkscreen + edge, with ground pours shown
- routing_top/bottom.png : copper only (pours removed) so the tracks are clear
- board_preview.png : side-by-side top and bottom view
"""
import os
import subprocess
import pcbnew
import cairosvg
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, "c1101pcb.kicad_pcb")
PREV = os.path.join(HERE, "previews")
TMP = "/tmp/opencode/routing.kicad_pcb"


def svg_png(svg, png, width=1600):
    cairosvg.svg2png(url=svg, write_to=png, output_width=width,
                     background_color="white")


def export(board, name, layers):
    svg = os.path.join(PREV, name + ".svg")
    subprocess.run([
        "kicad-cli", "pcb", "export", "svg", "-o", svg,
        "-l", layers, "--mode-single", "--page-size-mode", "2",
        "--exclude-drawing-sheet", board
    ], check=True, stdout=subprocess.DEVNULL)
    svg_png(svg, os.path.join(PREV, name + ".png"))


def main():
    os.makedirs(PREV, exist_ok=True)
    export(BOARD, "top", "F.Cu,F.Silkscreen,Edge.Cuts")
    export(BOARD, "bottom", "B.Cu,B.Silkscreen,Edge.Cuts")

    # Copper-only copy: remove the pours so the routing is legible.
    b = pcbnew.LoadBoard(BOARD)
    for z in list(b.Zones()):
        b.Remove(z)
    b.Save(TMP)
    export(TMP, "routing_top", "F.Cu,F.Silkscreen,Edge.Cuts")
    export(TMP, "routing_bottom", "B.Cu,B.Silkscreen,Edge.Cuts")

    # Side-by-side sheet.
    a = Image.open(os.path.join(PREV, "top.png")).convert("RGB")
    c = Image.open(os.path.join(PREV, "bottom.png")).convert("RGB")
    h = max(a.height, c.height)
    margin, gap, title_h = 30, 30, 60
    out = Image.new("RGB", (a.width + c.width + gap + 2 * margin,
                            h + title_h + 2 * margin), "white")
    out.paste(a, (margin, margin + title_h))
    out.paste(c, (margin + a.width + gap, margin + title_h))
    d = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
    except Exception:
        font = ImageFont.load_default()
    d.text((margin, 18), "TOP VIEW", fill="#222", font=font)
    d.text((margin + a.width + gap, 18), "BOTTOM VIEW", fill="#222", font=font)
    out.save(os.path.join(PREV, "board_preview.png"))
    print("previews written to", PREV)
    # pcbnew in this environment can segfault during interpreter teardown;
    # all files are already flushed, so exit immediately.
    os._exit(0)


if __name__ == "__main__":
    main()
