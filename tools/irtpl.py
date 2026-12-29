"""irtpl.py: the instruction-register cells above the ROM-decoder matrix, rebuilt from a template.

Overrides key "ir": {"cells": [[xd, yd, mirror], ...], "box": [dx0, dy0, dx1, dy1]}
  (xd, yd) = centre of the gate window of P1 (the p whose gate is the ROM data line); mirror = 1 for the normal
  layout, -1 for the mirrored one (x offsets change sign).  All offsets below are for mirror = 1.

One cell (read from the photos of bit 3, x 4454; the eight cells share the layout):

    master  OUT = NOT DATA (domino):  P1 p  gate DATA  OUT - N1        T4 n  gate DATA  OUT - S2
                                      P2 p  gate STB   N1  - B         T5 n  gate 929   S2  - VSS
    data-line reset                   T6 n  gate P     DATA - VSS
    slave   X = NOT OUT (C2MOS):      U1 p  gate OUT   X  - N2         T3 n  gate OUT   X  - Na
                                      U2 p  gate L3437 N2 - B          T1, T2 n  gate TOP  Na - VSS (parallel)

  STB = the horizontal line y ~ 3390, 929 y ~ 3232, P y ~ 3256, TOP y ~ 3187, L3437 y ~ 3437, B y ~ 3412,
  VSS y ~ 3209.  DATA comes up from the ROM root pass pair as p+ diffusion (x = xd + 20); X goes down into the
  decoder matrix as p+ diffusion (x = xd - 49).  OUT stays inside the cell.

The extraction read the gate windows of T1, T2, U1, U2 as contacts (gate metal tied to the diffusion) and
merged OUT, X and L3437 into one net; several devices were missing or mistyped.  Inside each cell box the
extracted devices are dropped and the contact / pad edges ignored (cap bridges kept: they carry the lines over
the gate windows); the ten devices are added with
template nodes and tied to the lines and to the two diffusion lines by explicit edges."""

DEV = [  # name, type, (dx, dy) of the window, gate, s, d
    ("P1", "p", (0, 0), "DATA", "OUT", "N1"),
    ("P2", "p", (0, 23), "STB", "N1", "B"),
    ("U1", "p", (-30.5, 2), "OUT", "X", "N2"),
    ("U2", "p", (-17.5, 73), "L3437", "N2", "B"),
    ("T1", "n", (-36, -180), "TOP1", "VSS", "Na"),
    ("T2", "n", (-13, -180), "TOP2", "Na", "VSS"),
    ("T3", "n", (-34, -89), "OUT", "Na", "X"),
    ("T4", "n", (-3, -89), "DATA", "S2", "OUT"),
    ("T5", "n", (8, -134), "929", "S2", "VSS"),
    ("T6", "n", (20, -110), "P", "VSS", "DATA"),
]
# external pieces of the template nodes: node -> list of (layer, dx, dy)
EXT = {
    "DATA": [("D", 20, 40)],          # the data line below the cell
    "X": [("D", -49, 40)],            # the output line below the cell
    "B": [("M", -1, 46)],             # the line y ~ 3412 at the cell's contact
    "VSS": [("M", -45, -157), ("M", 19, -157)],
    "STB": [("M", 0, 23)],
    "L3437": [("M", -17.5, 73)],
    "TOP1": [("M", -36, -180)],
    "TOP2": [("M", -13, -180)],
    "929": [("M", 8, -134)],
    "P": [("M", 20, -110)],
}
BOX = (-54, -192, 30, 86)


def tie_ir(g, elem_at, problems, TR, cfg, kind=3):
    cells = cfg["cells"]
    bx0, by0, bx1, by1 = cfg.get("box", BOX)
    boxes = []
    for xd, yd, m in cells:
        xa, xb = sorted((xd + m * bx0, xd + m * bx1))
        boxes.append((xa, yd + by0, xb, yd + by1))

    def inside(x, y):
        return any(a <= x <= c and b <= y <= d for a, b, c, d in boxes)
    n0 = len(TR)
    TR[:] = [t for t in TR if t[7] in ("ROM", "ROMT") or not inside(t[0], t[1])]
    dropped = n0 - len(TR)
    for b, (xd, yd, m) in enumerate(cells):
        key = lambda nm: g.node(("IR", b, nm))
        for nm, pts in EXT.items():
            for L, dx, dy in pts:
                x, y = xd + m * dx, yd + dy
                e = elem_at(L, x, y)
                if e is None:
                    problems.append(f"IR cell {b}: no {L} piece for {nm} at ({x:.1f},{y:.1f})")
                    continue
                g.edge(("IR", b, nm), e, kind, x, y)
        for nm, ty, (dx, dy), gt, s, d in DEV:
            TR.append([round(xd + m * dx, 1), round(yd + dy, 1), ty, "h", key(gt), key(s), key(d), "IRT"])
    problems.append(f"info: IR cells: {dropped} extracted transistors dropped, {len(cells) * len(DEV)} template devices")
    return inside
