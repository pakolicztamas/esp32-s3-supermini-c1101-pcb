#!/usr/bin/env python3
"""Create the two custom module-socket footprints for the carrier board.

Run from the project directory:
    python3 make_footprints.py
"""
import os
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "c1101pcb.pretty")

MM = pcbnew.FromMM
V = pcbnew.VECTOR2I


def add_tht_pad(fp, number, x, y, dia=1.7, drill=1.0):
    pad = pcbnew.PAD(fp)
    pad.SetNumber(str(number))
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetSize(V(MM(dia), MM(dia)))
    pad.SetDrillSize(V(MM(drill), MM(drill)))
    pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    layers = pcbnew.LSET.AllCuMask()
    layers.AddLayer(pcbnew.F_Mask)
    layers.AddLayer(pcbnew.B_Mask)
    pad.SetLayerSet(layers)
    pad.SetPosition(V(MM(x), MM(y)))
    fp.Add(pad)
    return pad


def add_line(fp, x1, y1, x2, y2, layer=pcbnew.F_SilkS, width=0.15):
    s = pcbnew.PCB_SHAPE(fp)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(MM(x1), MM(y1)))
    s.SetEnd(V(MM(x2), MM(y2)))
    s.SetLayer(layer)
    s.SetWidth(MM(width))
    fp.Add(s)
    return s


def add_rect(fp, x1, y1, x2, y2, layer=pcbnew.F_SilkS, width=0.15):
    add_line(fp, x1, y1, x2, y1, layer, width)
    add_line(fp, x2, y1, x2, y2, layer, width)
    add_line(fp, x2, y2, x1, y2, layer, width)
    add_line(fp, x1, y2, x1, y1, layer, width)


def add_circle(fp, x, y, r, layer=pcbnew.F_SilkS, width=0.15, filled=False):
    c = pcbnew.PCB_SHAPE(fp)
    c.SetShape(pcbnew.SHAPE_T_CIRCLE)
    c.SetCenter(V(MM(x), MM(y)))
    c.SetEnd(V(MM(x + r), MM(y)))
    c.SetLayer(layer)
    c.SetWidth(MM(width))
    c.SetFilled(filled)
    fp.Add(c)
    return c


def new_fp(name, reference, value):
    fp = pcbnew.FOOTPRINT(None)
    fp.SetFPID(pcbnew.LIB_ID("c1101pcb", name))
    fp.SetReference(reference)
    fp.SetValue(value)
    fp.SetPosition(V(0, 0))
    return fp


def make_esp():
    fp = new_fp("ESP32-S3-SuperMini_Socket", "U1", "ESP32-S3-SuperMini")
    # 2 x 9, 2.54 mm pitch, 15.24 mm row spacing, module body 18 x 23.5 mm.
    # The 18-pin module has nine pins per side; the pin field is centred on
    # the 23.5 mm body, leaving 1.59 mm of body beyond the end pins.
    for i in range(1, 10):
        add_tht_pad(fp, i, -7.62, -10.16 + (i - 1) * 2.54)
    for i in range(10, 19):
        add_tht_pad(fp, i, 7.62, 10.16 - (i - 10) * 2.54)
    # No silk body outline: the module covers this area when plugged in.
    # The outline is kept on the fabrication layer only.
    add_rect(fp, -9.0, -11.75, 9.0, 11.75, pcbnew.F_Fab, 0.10)
    # Courtyard follows the module body so the corner mounting hole and
    # the parts placed underneath the socketed module do not create
    # meaningless courtyard conflicts.
    add_rect(fp, -9.0, -11.75, 9.0, 11.75, pcbnew.F_CrtYd, 0.05)
    fp.Reference().SetLayer(pcbnew.F_Fab)
    fp.Value().SetLayer(pcbnew.F_Fab)
    return fp


def make_cc1101():
    fp = new_fp("CC1101_433MHz_Module_Socket", "U2", "CC1101 433MHz module")
    rows = [(+12.40, +9.86)]  # local y of odd / even pin rows
    xs = [-3.81, -1.27, 1.27, 3.81]
    for col, x in enumerate(xs):
        add_tht_pad(fp, 2 * col + 1, x, rows[0][0])
        add_tht_pad(fp, 2 * col + 2, x, rows[0][1])
    # 30 x 15 mm module body (header edge at local +Y), SMA at local -Y.
    add_rect(fp, -7.5, -16.0, 7.5, 14.0, pcbnew.F_SilkS, 0.15)
    add_rect(fp, -7.5, -16.0, 7.5, 14.0, pcbnew.F_Fab, 0.10)
    # SMA connector outline.  The physical connector overhangs the board
    # edge, but the silkscreen stops just inside Edge.Cuts.
    add_rect(fp, -4.75, -21.7, 4.75, -16.0, pcbnew.F_SilkS, 0.15)
    add_line(fp, -4.75, -16.0, 4.75, -16.0, pcbnew.F_SilkS, 0.15)
    add_rect(fp, -7.8, -27.0, 7.8, 14.2, pcbnew.F_CrtYd, 0.05)
    fp.Reference().SetLayer(pcbnew.F_Fab)
    fp.Value().SetLayer(pcbnew.F_Fab)
    return fp


def main():
    os.makedirs(LIB, exist_ok=True)
    io = pcbnew.PCB_IO_KICAD_SEXPR()
    for fp in (make_esp(), make_cc1101()):
        io.FootprintSave(LIB, fp)
        name = str(fp.GetFPID().GetLibItemName())
        print("wrote", os.path.join(LIB, name + ".kicad_mod"))


if __name__ == "__main__":
    main()
