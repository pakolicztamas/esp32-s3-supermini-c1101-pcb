#!/usr/bin/env python3
"""Generate the ESP32-S3 SuperMini <-> CC1101 433 MHz carrier board.

The board is a two-layer, 55 x 48 mm carrier.  Both modules plug into
2.54 mm sockets.  All digital signals are routed on the top layer except
GDO2, which uses a short bottom-layer link because it has to cross the
SPI staircase.  The bottom layer is otherwise a solid ground plane.
"""
import os
import sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "c1101pcb.pretty")
OUT = os.path.join(HERE, "c1101pcb.kicad_pcb")
FP_LIB = "/usr/share/kicad/footprints"

MM = pcbnew.FromMM
V = pcbnew.VECTOR2I


def mm(x, y):
    return V(MM(x), MM(y))


def add_track(board, net, layer, width, pts):
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetNet(net)
        t.SetLayer(layer)
        t.SetWidth(MM(width))
        t.SetStart(mm(*a))
        t.SetEnd(mm(*b))
        board.Add(t)


def add_via(board, net, x, y, dia=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetNet(net)
    v.SetPosition(mm(x, y))
    v.SetWidth(MM(dia))
    v.SetDrill(MM(drill))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    board.Add(v)
    return v


def add_zone(board, net, layer, pts):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(MM(x), MM(y))
    z.SetLocalClearance(MM(0.25))
    z.SetMinThickness(MM(0.25))
    z.SetThermalReliefGap(MM(0.30))
    z.SetThermalReliefSpokeWidth(MM(0.50))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    board.Add(z)
    return z


def add_rule_area(board, pts, layer_set, allow_pads=True):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(not allow_pads)
    z.SetDoNotAllowFootprints(False)
    z.SetLayerSet(layer_set)
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(MM(x), MM(y))
    board.Add(z)
    return z


def add_edge_rect(board, x1, y1, x2, y2, width=0.10):
    for a, b in [((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)),
                 ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))]:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(mm(*a))
        s.SetEnd(mm(*b))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(MM(width))
        board.Add(s)


def add_text(board, text, x, y, size=1.0, layer=pcbnew.F_SilkS,
             angle=0.0, thickness=None, bold=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(mm(x, y))
    t.SetLayer(layer)
    t.SetTextSize(V(MM(size), MM(size)))
    t.SetTextThickness(MM(thickness if thickness is not None else size * 0.15))
    t.SetTextAngleDegrees(angle)
    t.SetBold(bold)
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    board.Add(t)
    return t


def load_fp(board, libname, fpid, ref, value, pos, rot=0.0):
    fp = pcbnew.FootprintLoad(os.path.join(FP_LIB, libname), fpid)
    if fp is None:
        raise RuntimeError("missing footprint %s:%s" % (libname, fpid))
    fp.SetReference(ref)
    fp.SetValue(value)
    board.Add(fp)
    fp.SetPosition(mm(*pos))
    fp.SetOrientationDegrees(rot)
    return fp


def load_custom(board, name, ref, value, pos, rot=0.0):
    fp = pcbnew.FootprintLoad(LIB, name)
    if fp is None:
        raise RuntimeError("missing custom footprint " + name)
    fp.SetReference(ref)
    fp.SetValue(value)
    board.Add(fp)
    fp.SetPosition(mm(*pos))
    fp.SetOrientationDegrees(rot)
    return fp


def text_on_fab(fp, ref_pos, val_pos):
    r = fp.Reference()
    r.SetLayer(pcbnew.F_Fab)
    r.SetPosition(mm(*ref_pos))
    v = fp.Value()
    v.SetLayer(pcbnew.F_Fab)
    v.SetPosition(mm(*val_pos))


def main():
    board = pcbnew.NewBoard(OUT)
    board.SetCopperLayerCount(2)

    ds = board.GetDesignSettings()
    ds.m_MinClearance = MM(0.20)
    ds.m_TrackMinWidth = MM(0.20)
    ds.m_ViasMinSize = MM(0.50)
    ds.m_ViasMinAnnularWidth = MM(0.10)
    ds.m_CopperEdgeClearance = MM(0.30)
    nc = board.GetAllNetClasses()["Default"]
    nc.SetClearance(MM(0.20))
    nc.SetTrackWidth(MM(0.25))
    nc.SetViaDiameter(MM(0.60))
    nc.SetViaDrill(MM(0.30))

    nets = {}
    for name in ["GND", "+3V3", "CC_PWR", "CS", "SCK", "MOSI", "MISO",
                 "GDO0", "GDO2", "LED_A"]:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n

    # ---- modules ---------------------------------------------------------
    u1 = load_custom(board, "ESP32-S3-SuperMini_Socket", "U1",
                     "ESP32-S3-SuperMini", (17.54, 15.75), 0)
    u2 = load_custom(board, "CC1101_433MHz_Module_Socket", "U2",
                     "CC1101 433MHz", (39.5, 26.0), 180)

    # ---- passives / connectors ------------------------------------------
    r1 = load_fp(board, "Resistor_SMD.pretty", "R_0805_2012Metric",
                 "R1", "10k", (20.0, 18.0), 90)
    r2 = load_fp(board, "Resistor_SMD.pretty", "R_0805_2012Metric",
                 "R2", "0R", (29.5, 10.0), 0)
    r3 = load_fp(board, "Resistor_SMD.pretty", "R_0805_2012Metric",
                 "R3", "1k", (28.45, 7.0), 0)
    d1 = load_fp(board, "LED_SMD.pretty", "LED_0805_2012Metric",
                 "D1", "PWR LED", (31.9, 7.0), 180)
    c1 = load_fp(board, "Capacitor_SMD.pretty", "C_0805_2012Metric",
                 "C1", "10uF", (49.0, 21.0), 90)
    c2 = load_fp(board, "Capacitor_SMD.pretty", "C_0805_2012Metric",
                 "C2", "100nF", (52.0, 21.0), 90)

    # ---- mounting holes --------------------------------------------------
    for ref, pos in [("H1", (4, 4)), ("H2", (51, 4)),
                     ("H3", (4, 44)), ("H4", (51, 44))]:
        h = load_fp(board, "MountingHole.pretty", "MountingHole_3.2mm_M3",
                    ref, "M3", pos, 0)
        h.Reference().SetVisible(False)
        h.Value().SetVisible(False)
        for g in list(h.GraphicalItems()):
            if g.GetLayer() == pcbnew.F_CrtYd:
                h.Remove(g)

    # ---- board outline ---------------------------------------------------
    add_edge_rect(board, 0, 0, 55, 48)

    # ---- nets on pads ----------------------------------------------------
    # ESP32-S3 SuperMini: see README for the physical pin order.
    u1_nets = {
        "11": "GDO2", "12": "GDO0", "13": "CS", "14": "MOSI",
        "15": "SCK", "16": "MISO", "17": "+3V3", "18": "GND",
    }
    for num, name in u1_nets.items():
        u1.FindPadByNumber(num).SetNet(nets[name])

    u2_nets = {"1": "GND", "2": "CC_PWR", "3": "GDO0", "4": "CS",
               "5": "SCK", "6": "MOSI", "7": "MISO", "8": "GDO2"}
    for num, name in u2_nets.items():
        u2.FindPadByNumber(num).SetNet(nets[name])

    # R1 vertical: pad nearest +3V3 rail is the top pad.
    for p in r1.Pads():
        y = pcbnew.ToMM(p.GetPosition())[1]
        p.SetNet(nets["+3V3"] if y < 18.0 else nets["CS"])
    r2.FindPadByNumber("1").SetNet(nets["+3V3"])
    r2.FindPadByNumber("2").SetNet(nets["CC_PWR"])
    r3.FindPadByNumber("1").SetNet(nets["+3V3"])
    r3.FindPadByNumber("2").SetNet(nets["LED_A"])
    # D1 rotated 180: pad 2 (anode) is on the left, pad 1 (cathode) right.
    d1.FindPadByNumber("2").SetNet(nets["LED_A"])
    d1.FindPadByNumber("1").SetNet(nets["GND"])
    for cap in (c1, c2):
        for p in cap.Pads():
            y = pcbnew.ToMM(p.GetPosition())[1]
            p.SetNet(nets["CC_PWR"] if y < 21.0 else nets["GND"])


    for fp in (r1, c1, c2):
        fp.Reference().SetLayer(pcbnew.F_Fab)
        fp.Reference().SetVisible(False)
    r2.Reference().SetLayer(pcbnew.F_Fab)
    r2.Reference().SetVisible(False)

    # R1 sits under the socketed ESP32 module, so its courtyard would
    # always overlap the module courtyard.  Drop just this courtyard.
    for g in list(r1.GraphicalItems()):
        if g.GetLayer() == pcbnew.F_CrtYd:
            r1.Remove(g)

    # ---- routing ---------------------------------------------------------
    def P(fp, num):
        return pcbnew.ToMM(fp.FindPadByNumber(num).GetPosition())

    # +3V3 rail.  The horizontal run sits between pads 17 and 18 of U1,
    # then drops to R3 and continues to R2.
    add_track(board, nets["+3V3"], pcbnew.F_Cu, 0.50,
              [P(u1, 17), (22.5, 11.94), (22.5, 10.9)])
    add_track(board, nets["+3V3"], pcbnew.F_Cu, 0.25,
              [(22.5, 10.9), (28.0, 10.9), P(r2, 1)])
    add_track(board, nets["+3V3"], pcbnew.F_Cu, 0.25,
              [(27.5375, 10.9), P(r3, 1)])
    add_track(board, nets["+3V3"], pcbnew.F_Cu, 0.25,
              [(22.5, 11.94), (20.0, 11.94), P(r1, 2)])

    # CC1101 supply, with 0R jumper R2 and local decoupling
    add_track(board, nets["CC_PWR"], pcbnew.F_Cu, 0.50,
              [P(r2, 2), (45.0, 10.0), (45.0, 16.14), P(u2, 2)])
    add_track(board, nets["CC_PWR"], pcbnew.F_Cu, 0.50,
              [(45.0, 16.14), (49.0, 16.14), P(c1, 2)])
    add_track(board, nets["CC_PWR"], pcbnew.F_Cu, 0.50,
              [P(c1, 2), P(c2, 2)])

    # CS pull-up and CC1101 CSN
    add_track(board, nets["CS"], pcbnew.F_Cu, 0.25,
              [P(r1, 1), (20.0, 22.1), P(u1, 13)])
    add_track(board, nets["CS"], pcbnew.F_Cu, 0.25,
              [P(u1, 13), (41.5, 22.1), (41.5, 16.14), P(u2, 4)])

    # SPI staircase (top layer)
    add_track(board, nets["MISO"], pcbnew.F_Cu, 0.25,
              [P(u1, 16), (33.5, 14.48), (33.5, 13.60), P(u2, 7)])
    add_track(board, nets["SCK"], pcbnew.F_Cu, 0.25,
              [P(u1, 15), (25.7, 17.60), (36.96, 17.60),
               (36.96, 13.60), P(u2, 5)])
    add_track(board, nets["MOSI"], pcbnew.F_Cu, 0.25,
              [P(u1, 14), (39.5, 19.56), (39.5, 16.14), P(u2, 6)])

    # GDO0 uses the right-hand channel between pads 2/4 and 1/3.
    add_track(board, nets["GDO0"], pcbnew.F_Cu, 0.25,
              [P(u1, 12), (42.04, 24.64), (42.04, 13.60), P(u2, 3)])

    # GDO2 has to cross the staircase: direct bottom-layer link between
    # the two through-hole pads.
    add_track(board, nets["GDO2"], pcbnew.B_Cu, 0.25,
              [P(u1, 11), P(u2, 8)])

    # LED branch
    add_track(board, nets["LED_A"], pcbnew.F_Cu, 0.25,
              [P(r3, 2), P(d1, 2)])

    # ---- local ground returns and stitching -----------------------------
    add_track(board, nets["GND"], pcbnew.F_Cu, 0.50, [P(u2, 1), (43.31, 11.0)])
    add_via(board, nets["GND"], 43.31, 11.0)
    add_track(board, nets["GND"], pcbnew.F_Cu, 0.50, [P(c1, 1), (49.0, 22.5)])
    add_via(board, nets["GND"], 49.0, 22.5)
    add_track(board, nets["GND"], pcbnew.F_Cu, 0.50, [P(c2, 1), (52.0, 22.5)])
    add_via(board, nets["GND"], 52.0, 22.5)
    add_track(board, nets["GND"], pcbnew.F_Cu, 0.25, [P(d1, 1), (34.0, 7.0)])
    add_via(board, nets["GND"], 34.0, 7.0)
    for x, y in [(10.0, 2.0), (27.0, 2.0), (40.0, 2.0),
                 (2.0, 15.0), (2.0, 30.0), (53.0, 15.0), (53.0, 30.0),
                 (10.0, 46.0), (27.0, 46.0)]:
        add_via(board, nets["GND"], x, y)

    # ---- copper pours and keep-outs -------------------------------------
    outline = [(0.5, 0.5), (54.5, 0.5), (54.5, 47.5), (0.5, 47.5)]
    add_zone(board, nets["GND"], pcbnew.F_Cu, outline)
    add_zone(board, nets["GND"], pcbnew.B_Cu, outline)

    both = pcbnew.LSET()
    both.AddLayer(pcbnew.F_Cu)
    both.AddLayer(pcbnew.B_Cu)
    # SMA / antenna overhang
    add_rule_area(board, [(34.0, 38.0), (45.0, 38.0),
                          (45.0, 48.0), (34.0, 48.0)], both)
    # ESP32 PCB antenna.  The cutout is 2.54 mm farther from the pin rows
    # on each side than the previous 10.54..24.54 mm extent.
    add_rule_area(board, [(13.08, 25.0), (22.00, 25.0),
                          (22.00, 31.0), (13.08, 31.0)], both)

    # Copper-free ring around each M3 hole so the ground pours respect
    # the non-plated hole clearance.
    import math
    for cx, cy in [(4, 4), (51, 4), (4, 44), (51, 44)]:
        pts = []
        for i in range(24):
            a = 2 * math.pi * i / 24
            pts.append((cx + 2.2 * math.cos(a), cy + 2.2 * math.sin(a)))
        add_rule_area(board, pts, both)

    # ---- silkscreen ------------------------------------------------------
    add_text(board, "ESP32-S3 + CC1101 433MHz", 27.5, 1.6, 1.0, bold=True)
    add_text(board, "USB", 12.34, 2.9, 0.8)
    add_text(board, "CC1101 433MHz", 39.5, 8.4, 0.8)
    add_text(board, "U1", 17.54, 29.2, 0.8)
    add_text(board, "U2", 48.6, 31.0, 0.8)
    add_text(board, "R2", 29.5, 8.7, 0.8)
    add_text(board, "C1", 49.0, 24.2, 0.8)
    add_text(board, "C2", 52.0, 24.2, 0.8)
    add_text(board, "1", 9.5, 2.9, 0.8)
    add_text(board, "1", 45.8, 11.2, 0.8)

    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(OUT)
    print("saved", OUT)

    print("\nPad positions (mm):")
    for fp in board.GetFootprints():
        print(fp.GetReference(), fp.GetValue(),
              pcbnew.ToMM(fp.GetPosition()), fp.GetOrientationDegrees())
        for p in fp.Pads():
            print("   ", p.GetNumber(), pcbnew.ToMM(p.GetPosition()),
                  "net=", p.GetNetname())


if __name__ == "__main__":
    main()
