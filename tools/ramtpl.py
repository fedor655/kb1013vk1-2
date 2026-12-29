"""RAM macro: the 13 x 20 bit static RAM of KB1013VK1-2 (SM5A: 5 x 13 nibbles) rebuilt from a
cell template instead of the generic extraction (input to egraph.py build, overrides key "ram").

Array geometry (global coordinates of the stitched no-metal photo):
  * a lattice of 392 x 191 px tiles, origin O(k, r) = O0 + k*u + r*v (fitted to 54 instances of the
    averaged tile, residual < 0.6 px; the mosaic is rotated by ~0.24 deg);
  * tile k holds an n half-column n_{k+1} (centre x = 117.5 in tile coordinates, NMOS in a p-well)
    and a p half-column p_{k+1} (centre x = 314, PMOS in the n-substrate); k = -2..8, i.e. half
    columns p_-1, n_0, p_0, ..., n_9, p_9 (p_-1 only its right quarter, p_9 only its left quarter);
  * period r holds a cell part (centre y = 56.4) and a band (centre y = 151.5); the cell part
    is the lower half of the upper row 2r and the upper half of the lower row 2r+1 ... see
    below; rows 0..12, i.e. periods 0..5 full and the upper row of period 6;
  * a bit sits between a half-column centre n and the neighbouring p centre: bit A of tile k =
    n_{k+1} right quarter + p_{k+1} left quarter, bit B = p_{k+1} right quarter + n_{k+2} left
    quarter; bits left to right B(-2), A(-1), B(-1), ..., A(8) = 20 bits per row.

Bit cell (8 transistors), read from the averaged tile (ramavg) and raw instances:
  Q  = NOT QB       inverter: BWn (n, the "black window" on the thin n stripe) + BWp (p)
  QB = NOT Q        clocked inverter, enabled by the column lines XN = 1 / XP = 0:
                      n: XN-bar (n, the bar under the column cross) in series with TnQ (n, gate Q)
                      p: XP-bar (p) in series with TpQ (p, gate Q)
  QB <-> BL         transmission gate in the band: Cn (n, gate RL2) || Cp (p, gate RL1)
  VSS of the n side: the p+ stripe S1 (p-well tap) via butted contacts (central n bar, BWn source);
  VDD of the p side: the central p bar butted to an n+ substrate tap (no VDD metal in the array);
  BL: the p+ stripe S2 next to S1 at the n|p boundary of the bit.
Lines: RL1/RL2 per row (metal, horizontal), XN/XP at every half-column centre (metal crosses in the
cell parts joined by diffusion in the bands), BL per bit (diffusion).
  * RL1.row comes from the row decoder at the left (NAND chains of n transistors, x ~ 2320..2590);
    RL2.row = NOT RL1.row is made by a driver pair per row at the right edge (p column x ~ 6575 with
    the source butted to the substrate, n column x ~ 6620 with the source on an n+ bracket and the
    rail x ~ 6658 = net RNS).
  * all XN centre lines go up to the bus L1 (y ~ 1494) through metal T's, all XP lines to the bus L2
    (y ~ 1510); the buses run to drivers at the left: XN and XP are two global signals.
  * BL leave the array at the bottom.
Inside the array the extracted metal is dropped (metal_clear, the template is the truth); only stubs
at the left/right edges stay and are tied to the template nets.

    from ramtpl import ram_macro
    inside = ram_macro(work, cfg, g, TR, elem_at, problems)   # -> f(x, y) True inside the array
"""
import math

O0 = (3085.78, 1568.77)
U = (392.058, 1.608)
V = (-0.737, 190.822)
KMIN, KMAX = -2, 8
RMAX = 6                       # last period (upper row only)

# ---- transistors of one tile, tile-local coordinates of the averaged tile ----
# (bit side, row, x, y, type, orient, gate, source, drain); row "lo" = lower row of the period
# (2r+1), "up" = upper row (2r); side "Bn": n-half part of bit B, positioned with the NEXT tile's
# origin (its left quarter).  Nets: XN XP VSS VDD Q QB NA PA RL1 RL2 BL
T_CELL = [
    # bit A, lower row
    ("A", "lo", 135.5, 67.0, "n", "v", "XN", "VSS", "NA"),
    ("A", "lo", 146.5, 96.0, "n", "h", "Q", "NA", "QB"),
    ("A", "lo", 190.5, 80.0, "n", "v", "QB", "VSS", "Q"),
    ("A", "lo", 298.5, 66.4, "p", "v", "XP", "VDD", "PA"),
    ("A", "lo", 284.5, 96.4, "p", "h", "Q", "PA", "QB"),
    ("A", "lo", 241.0, 80.5, "p", "v", "QB", "VDD", "Q"),
    ("A", "lo", 153.5, 139.0, "n", "v", "RL2", "QB", "BL"),
    ("A", "lo", 281.5, 125.5, "p", "v", "RL1", "QB", "BL"),
    # bit A, upper row (cell part mirrored about y = 56.4, the band above: combs of the period before)
    ("A", "up", 135.5, 46.0, "n", "v", "XN", "VSS", "NA"),
    ("A", "up", 147.0, 15.5, "n", "h", "Q", "NA", "QB"),
    ("A", "up", 190.5, 33.0, "n", "v", "QB", "VSS", "Q"),
    ("A", "up", 298.5, 45.4, "p", "v", "XP", "VDD", "PA"),
    ("A", "up", 285.0, 16.0, "p", "h", "Q", "PA", "QB"),
    ("A", "up", 241.0, 33.0, "p", "v", "QB", "VDD", "Q"),
    ("A", "up", 154.5, -28.0, "n", "v", "RL2", "QB", "BL"),
    ("A", "up", 280.5, -12.0, "p", "v", "RL1", "QB", "BL"),
    # bit B, p part (this tile) - lower / upper
    ("B", "lo", 329.8, 66.8, "p", "v", "XP", "VDD", "PA"),
    ("B", "lo", 344.0, 97.0, "p", "h", "Q", "PA", "QB"),
    ("B", "lo", 387.0, 80.5, "p", "v", "QB", "VDD", "Q"),
    ("B", "lo", 347.0, 125.5, "p", "v", "RL1", "QB", "BL"),
    ("B", "up", 329.7, 45.7, "p", "v", "XP", "VDD", "PA"),
    ("B", "up", 344.0, 16.4, "p", "h", "Q", "PA", "QB"),
    ("B", "up", 387.0, 33.0, "p", "v", "QB", "VDD", "Q"),
    ("B", "up", 347.5, -12.0, "p", "v", "RL1", "QB", "BL"),
    # bit B, n part: the next tile's left quarter of n
    ("Bn", "lo", 100.3, 66.9, "n", "v", "XN", "VSS", "NA"),
    ("Bn", "lo", 87.1, 95.6, "n", "h", "Q", "NA", "QB"),
    ("Bn", "lo", 44.5, 80.0, "n", "v", "QB", "VSS", "Q"),
    ("Bn", "lo", 80.0, 139.0, "n", "v", "RL2", "QB", "BL"),
    ("Bn", "up", 100.2, 45.9, "n", "v", "XN", "VSS", "NA"),
    ("Bn", "up", 87.5, 15.4, "n", "h", "Q", "NA", "QB"),
    ("Bn", "up", 44.5, 33.0, "n", "v", "QB", "VSS", "Q"),
    ("Bn", "up", 79.5, -28.0, "n", "v", "RL2", "QB", "BL"),
]

# ---- where the lines run (tile-local), to tie the extracted pieces of each line together ----
# row lines in the band of period r: "lo" = row 2r+1, "up" = row 2r+2; x positions away from
# the comb boxes and contacts (bright metal runs of the averaged tile)
ROWLINE = {
    ("RL1", "lo"): [(40, 119), (104, 119), (216, 120), (320, 124)],
    ("RL2", "lo"): [(40, 133), (104, 139), (216, 134), (320, 144)],
    ("RL2", "up"): [(40, 168), (104, 163), (216, 169), (320, 160)],
    ("RL1", "up"): [(40, 182), (104, 183), (216, 183), (320, 180)],
}
ROWLINE_P9 = {("RL1", "lo"): (300, 124), ("RL2", "lo"): (300, 144), ("RL2", "up"): (300, 160), ("RL1", "up"): (300, 180)}
# column lines: bit lines S2 (diffusion), centre lines (metal cross in the cell part, diffusion in the band)
BL_X = {"A": 224.5, "B": 403.7}
COL_Y_CELL_UP = (15, 40)          # cell part, upper half (exists for periods 0..6)
COL_Y_CELL_LO = (75, 95)          # cell part, lower half (periods 0..5)
COL_Y_BAND = (115, 135, 170, 190)  # band (periods -1..5; -1: only y > 151.5)
X_CROSS_Y = (28, 85)              # metal of the column cross (85: periods 0..5)
X_BAND_Y = (125, 175)             # diffusion of the centre line in the band


def origin(k, r):
    return (O0[0] + k * U[0] + r * V[0], O0[1] + k * U[1] + r * V[1])


def to_lattice(x, y):
    """global point -> lattice-normalised (X, Y): tile-local coordinates of tile (0, 0) unrolled"""
    dx, dy = x - O0[0], y - O0[1]
    det = U[0] * V[1] - U[1] * V[0]
    a = (dx * V[1] - dy * V[0]) / det
    b = (U[0] * dy - U[1] * dx) / det
    return a * 392.0, b * 191.0


X_LO, X_HI = KMIN * 392.0 + 314.0 - 2, KMAX * 392.0 + 314.0 + 2      # p_-1 centre .. p_9 centre
Y_LO, Y_HI = -191.0 + 151.5, RMAX * 191.0 + 59.0                     # band above row 0 .. cell centre of period 6
CLEAR_MARGIN = 40.0            # extracted metal kept only this far inside the left/right array edge

# ---- the top edge: the column lines leave the array upwards ----
# Every n centre line (XN) runs up through the band above row 0 as a diffusion crossunder to a
# contact, then a metal T joins the bus L1; every p centre line (XP) ends in a contact on the bus L2
# just below. L2 passes the XN T's through diffusion arches. Both buses run along the whole array
# to the drivers at the left (x ~ 2460..2540): XN and XP are global, not per column.
# (tile-local coordinates in the frame of period r = -1)
TOP_XN = [("D", 117.5, 152.0), ("D", 117.5, 176.0), ("M", 117.5, 128.0)]     # crossunder (2 pieces), T stem
TOP_XP = [("D", 314.0, 152.0), ("D", 314.0, 176.0), ("M", 314.0, 133.0)]     # crossunder, contact on L2
BUS_X = (60.0, 170.0, 250.0, 330.0)        # sample points along the buses, clear of the T's and crossunders
BUS_L1_Y, BUS_L2_Y = 114.5, 131.0

# ---- the right edge: row drivers RL2.row = NOT RL1.row ----
# (frame of tile KMAX, period r; "lo" = row 2r+1, "up" = row 2r+2, period -1 only "up" = row 0)
# p column at x = RE_PX: source (butted to the n substrate = VDD) / gate RL1 / drain = RL2 contact;
# n column at x = RE_NX: source = the n+ bracket ("[") tied to the rail at x ~ RE_RAIL_X / gate / drain.
# The extracted metal covers the p column between the windows (pale diffusion read as metal), merging
# RL1, RL2 and the source pad: cut at RE_CUT_Y.
RE_PX, RE_NX, RE_RAIL_X = 353.0, 397.5, 436.0
RE_ROW = {"lo": dict(src=93.4, gate=115.4, out=138.4, rl1=117.5),
          "up": dict(src=208.4, gate=186.4, out=163.4, rl1=183.5)}
RE_RL1_X = (368.0, 391.0)
RE_CUT_X = (343.0, 366.0)
RE_CUT_Y = (104.4, 127.0, 151.4, 177.0, 195.4)
RE_ARM = (("D", 425.0, 88.0), ("D", 425.0, 208.0), ("M", RE_RAIL_X, 151.0))
RE_X_END = KMAX * 392.0 + 410.0           # lattice X end of the driver strip (extracted transistors dropped)


def inside(x, y):
    X, Y = to_lattice(x, y)
    return X_LO <= X <= X_HI and Y_LO <= Y <= Y_HI


def in_strip(x, y):
    X, Y = to_lattice(x, y)
    return X_HI < X <= RE_X_END and Y_LO <= Y <= Y_HI


def metal_clear(gx0, gy0, h, w):
    """bool mask (h, w) of a window at global (gx0, gy0): metal of the array interior, dropped
    before the sub-piece split (the template provides it; only stubs at the left/right edge stay)"""
    import numpy as np
    # quick reject by the corners
    xs = [gx0, gx0 + w, gx0, gx0 + w]; ys = [gy0, gy0, gy0 + h, gy0 + h]
    XY = [to_lattice(a, b) for a, b in zip(xs, ys)]
    if (max(p[0] for p in XY) < X_LO + CLEAR_MARGIN or min(p[0] for p in XY) > X_HI - CLEAR_MARGIN or
            max(p[1] for p in XY) < Y_LO - 1 or min(p[1] for p in XY) > Y_HI):
        return np.zeros((h, w), bool)
    yy, xx = np.mgrid[0:h, 0:w]
    X, Y = to_lattice(xx + gx0, yy + gy0)
    return (X >= X_LO + CLEAR_MARGIN) & (X <= X_HI - CLEAR_MARGIN) & (Y >= Y_LO - 1) & (Y <= Y_HI)


def ram_cuts(cfg):
    """metal cuts (global segments) for the sub-piece split: the false metal over the p column of the
    right-edge row drivers, between source pad / RL1 / RL2 pad / RL2 pad / RL1 / source pad"""
    cuts = []
    for r in range(-1, RMAX):
        ox, oy = origin(KMAX, r)
        for y in RE_CUT_Y:
            if r < 0 and y < 151.5: continue
            cuts.append(["M", ox + RE_CUT_X[0], oy + y, ox + RE_CUT_X[1], oy + y])
    return cuts + [list(c) for c in cfg.get("cuts", [])]


def bit_index(side, k):
    return 2 * k + 3 if side == "A" else 2 * k + 4


def ram_macro(work, cfg, g, TR, elem_at, problems):
    # 1. the generic extraction inside the array and in the driver strip is replaced
    n0 = len(TR)
    TR[:] = [t for t in TR if not inside(t[0], t[1])]
    dropped = n0 - len(TR)
    n1 = len(TR)
    strip_dropped = [t for t in TR if in_strip(t[0], t[1])]
    TR[:] = [t for t in TR if not in_strip(t[0], t[1])]
    dropped_strip = n1 - len(TR)

    def N(name):
        return g.node(("RAM", name))

    def net(ref, side, k, row):
        b = bit_index("B" if side == "Bn" else side, k)
        if ref in ("Q", "QB", "NA", "PA"): return f"{ref}{row}.{b}"
        if ref in ("RL1", "RL2"): return f"{ref}.{row}"
        if ref == "BL": return f"BL{b}"
        return ref                                     # XN XP (global), VSS, VDD

    added = 0
    for k in range(KMIN, KMAX + 1):
        for r in range(0, RMAX + 1):
            for side, half, x, y, ty, orr, gn, sn, dn in T_CELL:
                row = 2 * r + 1 if half == "lo" else 2 * r
                if row > 12: continue
                if side == "A" and not (-1 <= k <= 8): continue
                if side in ("B", "Bn") and not (-2 <= k <= 7): continue
                ox, oy = origin(k + 1, r) if side == "Bn" else origin(k, r)
                X, Y = ox + x, oy + y
                TR.append([round(X, 1), round(Y, 1), ty, orr, N(net(gn, side, k, row)), N(net(sn, side, k, row)),
                           N(net(dn, side, k, row)), "RAM", -1, -1])
                added += 1
    # right-edge row drivers
    for r in range(-1, RMAX):
        ox, oy = origin(KMAX, r)
        for half, d in RE_ROW.items():
            if r < 0 and half == "lo": continue
            row = 2 * r + 1 if half == "lo" else 2 * r + 2
            g_, o_ = N(f"RL1.{row}"), N(f"RL2.{row}")
            TR.append([round(ox + RE_PX, 1), round(oy + d["gate"], 1), "p", "v", g_, N("VDD"), o_, "RAM", -1, -1])
            TR.append([round(ox + RE_NX, 1), round(oy + d["gate"], 1), "n", "v", g_, N("RNS"), o_, "RAM", -1, -1])
            added += 2

    # 2. lines: tie the extracted pieces where a line leaves the array to the template net
    owner = {}
    conflicts = []
    nties = 0
    miss = []

    def tie(name, layer, X, Y, must=False):
        nonlocal nties
        e = elem_at(layer, X, Y)
        if e is None:
            if must: miss.append((name, layer, round(X), round(Y)))
            return
        if e in owner and owner[e] != name:
            conflicts.append((name, owner[e], layer, round(X), round(Y)))
            return
        if e in owner: return
        owner[e] = name
        g.edge(("RAM", name), e, 6, X, Y); nties += 1

    # row lines: only the stubs at the left/right edge still have extracted metal
    for k in range(KMIN, KMAX + 1):
        for r in range(-1, RMAX):
            ox, oy = origin(k, r)
            for (ln, half), pts in ROWLINE.items():
                row = 2 * r + 1 if half == "lo" else 2 * r + 2
                if row < 0 or row > 12: continue
                for x, y in pts:
                    X, Y = ox + x, oy + y
                    if inside(X, Y): tie(f"{ln}.{row}", "M", X, Y)
                if k == KMAX:
                    x, y = ROWLINE_P9[(ln, half)]
                    tie(f"{ln}.{row}", "M", ox + x, oy + y, must=True)
    # right-edge drivers: RL2 pads on both columns, RL1 between them, the n-source bracket / rail
    for r in range(-1, RMAX):
        ox, oy = origin(KMAX, r)
        for half, d in RE_ROW.items():
            if r < 0 and half == "lo": continue
            row = 2 * r + 1 if half == "lo" else 2 * r + 2
            tie(f"RL2.{row}", "M", ox + RE_PX, oy + d["out"], must=True)
            tie(f"RL2.{row}", "M", ox + RE_NX, oy + d["out"], must=True)
            for x in RE_RL1_X: tie(f"RL1.{row}", "M", ox + x, oy + d["rl1"])
        for l_, x, y in RE_ARM:
            if r < 0 and y < 151.5: continue
            tie("RNS", l_, ox + x, oy + y)
    # bit lines (diffusion, the whole height; they leave the array at the bottom)
    for k in range(KMIN, KMAX + 1):
        for r in range(-1, RMAX + 1):
            ox, oy = origin(k, r)
            ys_d = []
            if r >= 0: ys_d += list(COL_Y_CELL_UP)
            if 0 <= r < RMAX: ys_d += list(COL_Y_CELL_LO)
            if r < RMAX: ys_d += [y for y in COL_Y_BAND if r >= 0 or y > 151.5]
            for side, bx in BL_X.items():
                if side == "A" and not (-1 <= k <= 8): continue
                if side == "B" and not (-2 <= k <= 7): continue
                b = bit_index(side, k)
                for y in ys_d:
                    if inside(ox + bx, oy + y): tie(f"BL{b}", "D", ox + bx, oy + y)
    # column centre lines: global XN / XP, through the band above row 0 to the buses L1 / L2
    for k in range(KMIN, KMAX + 1):
        ox, oy = origin(k, -1)
        for nm_, pts, cx in (("XN", TOP_XN, 117.5), ("XP", TOP_XP, 314.0)):
            if not (X_LO <= to_lattice(ox + cx, oy + 150)[0] <= X_HI): continue
            for l_, x, y in pts: tie(nm_, l_, ox + x, oy + y, must=(l_ == "M"))
        for x in BUS_X:
            if not (X_LO <= to_lattice(ox + x, oy + 120)[0] <= X_HI): continue
            tie("XN", "M", ox + x, oy + BUS_L1_Y)
            tie("XP", "M", ox + x, oy + BUS_L2_Y)
    # 3. supplies: the cells take VDD from the substrate and VSS from the p-well (butted contacts)
    for nm_ in ("VDD", "VSS"):
        pts = cfg.get("supply", {}).get(nm_) or []
        for l, x, y in pts:
            e = elem_at(l, x, y)
            if e: g.edge(("RAM", nm_), e, 6, x, y)
            else: problems.append(f"ram: supply {nm_} point {l}({x},{y}): nothing there")
    problems.append(f"info: RAM macro: {dropped} extracted transistors replaced by {added} template "
                    f"transistors ({dropped_strip} more dropped in the right driver strip), {nties} line "
                    f"pieces tied, {len(conflicts)} conflicts, {len(miss)} expected pieces missing")
    for c in conflicts[:60]:
        problems.append(f"ram: piece claimed by {c[0]} and {c[1]} at {c[2]}({c[3]},{c[4]})")
    for m in miss[:60]:
        problems.append(f"ram: no {m[1]} piece of {m[0]} at ({m[2]},{m[3]})")
    for t in strip_dropped[:40]:
        problems.append(f"info: ram strip: dropped {t[2]} transistor at ({t[0]},{t[1]}) tile {t[7]}")
    return inside
