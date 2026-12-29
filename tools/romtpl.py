"""ROM word lines as template nets (input to egraph.py build, overrides key "rom").

The ROM array (63 rows x 240 chains, read by rom_extract.py into chip/rom/rom_grid.json and
rom_bits.npy) is a NAND ROM: vertical p chains crossed by horizontal metal word lines. The chains
are masked out of the generic extraction and rebuilt by the ROM macro in egraph.py. The word lines
used to be the extracted metal at each crossing; the oxide steps at both edges of every chain draw
dark bars across the line in the metal photo, and the extracted lines fell apart into 1816 pieces
(5229 of 6197 ROM gates had no driver).

Now each word line is one template net ("ROM", "WL", r): the extracted metal inside the array is
dropped before the sub-piece split (metal_clear), and only the stub right of the array, where the
line leaves for the row decoder (x ~ 6730..6790), is tied to the template net.

Geometry: the grid is stored in a frame rotated by theta (rot_matrix: global - region origin ->
rotated); chains at x_rot = chain_x_rot[c], rows at y_rot = row_y_rot[r]. The metal bands of the
word lines lie ~1 px below the row positions (row 0: ~5 px; its grid row was placed 4 px high,
measured with wlprof.py on the metal photo right of the array).
"""
import json, os
import numpy as np

ROW0_SHIFT = 4.0          # row 0: the transistor row / word line lies 4 px below the grid row
WL_SHIFT = 1.0            # word-line band centre vs the grid row (right edge)
CLEAR_X = (-35.0, 41.0)   # metal dropped from x_rot = chain 0 - 35 to chain 239 + 41 (array + right strip;
#   left: from x ~ 2500, the stubs of rows 24..26 were joined by false metal along x ~ 2515)
CLEAR_Y = 11.0            # ... and from row 0 - 11 to row 62 + 11 (word-line half pitch)
STRIP_X = 6.0             # the right strip: chain 239 + 6 .. + 41 (x ~ 6725..6760)
# The right strip, per row: the word line passes over a small gate window on a vertical p stripe
# (x ~ 6748; one key per row, the stripe floats at both ends: a dummy chain) and ends on a contact pad
# (x ~ 6762..6780) on its own row stripe of the decoder (p+, from x ~ 6782 to the right). Extracted,
# the line broke over the small window, pads lost their contact window, and bright stripe pieces read
# as metal joined rows 39/40. The strip is rebuilt: its metal, edges and transistors are dropped.
EDGE_X1 = 63.0            # edges (contacts, ghosts, bridges) dropped up to chain 239 + 63: the pad column too.
#   The lens of substrate between two neighbouring pads reads as diffusion and both pad contacts reached
#   it (rows 24/25/26 merged); the word line is tied straight to its row stripe instead.
TIE_M = (53.0,)           # metal: the contact pad (x_rot = chain 239 + dx)
TIE_D = (72.0,)           # diffusion: the decoder's row stripe just right of the pad
TIE_DX_LEFT = (-42.0, -50.0)  # left of chain 0 (x ~ 2486..2494): the stub from the pad (x ~ 2479) of the per-row
#   n key (x ~ 2452, gate: a common vertical line, source: a common rail)


class RomFrame:
    def __init__(self, base, cfg):
        gr = json.load(open(os.path.join(base, cfg["grid"])))
        self.M = np.array(gr["rot_matrix"], float)
        self.ox, self.oy = float(gr["region"][0]), float(gr["region"][1])
        A = np.vstack([self.M, [0.0, 0.0, 1.0]])
        self.Minv = np.linalg.inv(A)
        self.CX = np.array(gr["chain_x_rot"], float)
        self.RY = np.array(gr["row_y_rot"], float)
        self.R, self.C = len(self.RY), len(self.CX)
        self.cross = gr["crossings"]

    def g2r(self, x, y):
        M = self.M; dx, dy = x - self.ox, y - self.oy
        return M[0, 0] * dx + M[0, 1] * dy + M[0, 2], M[1, 0] * dx + M[1, 1] * dy + M[1, 2]

    def r2g(self, xr, yr):
        v = self.Minv @ np.array([xr, yr, 1.0])
        return float(v[0] + self.ox), float(v[1] + self.oy)

    def wl_y(self, r):
        return self.RY[r] + (ROW0_SHIFT if r == 0 else WL_SHIFT)

    def box(self):
        return (self.CX[0] + CLEAR_X[0], self.CX[-1] + CLEAR_X[1], self.wl_y(0) - CLEAR_Y, self.wl_y(self.R - 1) + CLEAR_Y)

    def inside(self, x, y):
        """edges here are dropped: the array, the right strip and the pad column"""
        xr, yr = self.g2r(x, y); x0, x1, y0, y1 = self.box()
        return x0 <= xr <= self.CX[-1] + EDGE_X1 and y0 <= yr <= y1

    def metal_clear(self, gx0, gy0, h, w):
        """bool mask (h, w) of a window at global (gx0, gy0): word-line metal inside the array"""
        x0, x1, y0, y1 = self.box()
        xs = np.array([gx0, gx0 + w, gx0, gx0 + w], float); ys = np.array([gy0, gy0, gy0 + h, gy0 + h], float)
        xr, yr = self.g2r(xs, ys)
        if xr.max() < x0 or xr.min() > x1 or yr.max() < y0 or yr.min() > y1:
            return np.zeros((h, w), bool)
        yy, xx = np.mgrid[0:h, 0:w]
        xr, yr = self.g2r(xx + gx0, yy + gy0)
        return (xr >= x0) & (xr <= x1) & (yr >= y0) & (yr <= y1)


    def in_strip(self, x, y):
        xr, yr = self.g2r(x, y)
        return (self.CX[-1] + STRIP_X <= xr <= self.CX[-1] + CLEAR_X[1] and
                self.wl_y(0) - CLEAR_Y <= yr <= self.wl_y(self.R - 1) + CLEAR_Y)


def tie_wordlines(rf, g, elem_at, problems, TR=None, kind=4):
    """tie ("ROM", "WL", r) to the decoder pad / row stripe (right) and the key stub (left);
    drops the extracted transistors of the right strip. Returns {r: [pieces]}"""
    if TR is not None:
        n0 = len(TR); TR[:] = [t for t in TR if not rf.in_strip(t[0], t[1])]
        problems.append(f"info: ROM right strip: {n0 - len(TR)} extracted transistors dropped")
    owner, got, left, miss, conf = {}, {}, {}, [], []
    pts = ([("M", rf.CX[-1], d, "r") for d in TIE_M] + [("D", rf.CX[-1], d, "r") for d in TIE_D] +
           [("M", rf.CX[0], d, "l") for d in TIE_DX_LEFT])
    for r in range(rf.R):
        yr = rf.wl_y(r)
        for L, x0_, dx, side in pts:
            hit = None
            for dy in (0, -1, 1, -2, 2, -3, 3):
                X, Y = rf.r2g(x0_ + dx, yr + dy)
                e = elem_at(L, X, Y)
                if e: hit = (e, X, Y); break
            if not hit: continue
            e, X, Y = hit
            if e in owner and owner[e] != r:
                conf.append((r, owner[e], L, round(X), round(Y))); continue
            if e in owner: continue
            owner[e] = r
            g.edge(("ROM", "WL", r), e, kind, X, Y)
            (got if side == "r" else left).setdefault(r, []).append(e)
        if r not in got:
            X, Y = rf.r2g(rf.CX[-1] + TIE_M[0], yr)
            miss.append((r, round(X), round(Y)))
    nd = sum(1 for r in got if any(k[1] == "D" for k in got[r]))
    problems.append(f"info: ROM word lines: {len(got)} of {rf.R} tied at the decoder ({nd} to the row stripe), "
                    f"{len(left)} to the left stub, {len(conf)} conflicts, {len(miss)} missing")
    for r, o, L, X, Y in conf: problems.append(f"rom: {L} piece at ({X},{Y}) claimed by word lines {o} and {r}")
    for r, X, Y in miss: problems.append(f"rom: nothing at the decoder pad of word line {r} at ({X},{Y})")
    return got


# ---------------------------------------------------------------------------------------------------
# Column-select tree above the array (overrides "rom": {"tree": {...}})
#
# Each bit group g (chains 30g .. 30g+29) has a 5-level tree of p keys between the chain tops and the
# group's root: a p+ strip at y ~ 4745 above the tree; the read-out p pair gated by net 1057 (y ~ 4680)
# takes the bit from there up into the logic. Chain j16 of a group is the empty dummy chain, chain
# j21 (page 28) has no level-1 / level-2 key.
# In the photo the tree is drawn in the inverse colours of the array (lavender = p+ diffusion, white =
# thin-oxide channel): the generic extraction read the white channels as diffusion and merged the whole
# tree into one net. It is rebuilt here: diffusion and metal inside the tree box are dropped before the
# sub-piece split, the extracted transistors there too, and the keys are template transistors.
# Key type (rom.tree.type): the array and the tree sit in a p-well (the oxide colours are inverted there, the
# guard ring is net 4022 = VSS in ram44) and their keys are n-channel; see the bottom template below.
# Select lines (one pair per page bit, horizontal metal across the ROM): the true line comes from the page
# register in the right clock column, its complement from an inverter at the left edge (x ~ 2404 p,
# x ~ 2467 n). Inside the box the lines are template nets ("ROMSEL", name), tied to the extracted metal
# only at the drivers (overrides rom.tree.ties). A key on the true line selects the branch with bit = 1:
#   level 1 (b0): L1t (1352, y ~ 4957) / L1c (3940, ~4996): keys on the chains, odd pages on L1t
#   level 2 (b1): L2t (1384, ~4880; the L-shaped channels) / L2c (~4925; the diagonal channels)
#   level 3 (b2): L3t (1413/3936, ~4841) / L3c (3935, ~4861)
#   level 4 (b3): L4t (1441, ~4797) / L4c (3932, ~4817)
#   level 5 (b4): L5t (3930, ~4778; right half) / L5c (3928, ~4754; left half)
SEL_DY = {"L5c": -271.0, "L5t": -246.3, "L4t": -226.6, "L4c": -205.3, "L3t": -184.4, "L3c": -163.7,
          "L2t": -145.0, "L2c": -100.0, "L1t": -65.8, "L1c": -36.0}   # y_rot - row_y_rot[0] (group 0, x ~ 2600)
S1 = frozenset({0, 3, 4, 7, 8, 11, 12, 15, 17, 20, 22, 25, 26, 29})  # chains keyed on L1t (odd pages)
TREE_X = (-10.0, 10.0)            # x_rot: chain 0 - 10 .. chain 239 + 10
TREE_CLEAR_Y = (-262.0, -6.0)     # dy_rot: diffusion, metal and edges dropped (keys, nodes, line metal)
TREE_DROP_Y = (-276.0, -6.0)      # dy_rot: extracted transistors dropped (with the level-5 keys under L5c)


def tree_keys():
    """keys of one group: [(line, node_a, node_b, xj)]; 'c<j>' = top of chain j, xj = drawn position (chain units)"""
    K = []
    pair = {17: 8, 18: 8, 19: 9, 20: 9, 22: 10, 23: 10, 24: 11, 25: 11, 26: 12, 27: 12, 28: 13, 29: 13}
    for j in list(range(16)) + sorted(pair):
        K.append(("L1t" if j in S1 else "L1c", f"c{j}", f"P{j // 2 if j < 16 else pair[j]}", float(j)))
    for a, b, ln, xj in [("P0", "Qa", "L2c", 0.5), ("P1", "Qa", "L2t", 2.5), ("P2", "Qb", "L2t", 4.5), ("P3", "Qb", "L2c", 6.5),
                         ("P4", "Qc", "L2c", 8.5), ("P5", "Qc", "L2t", 10.5), ("P6", "Qd", "L2t", 12.5), ("P7", "Qd", "L2c", 14.5),
                         ("P8", "Qe", "L2c", 17.5), ("P9", "Qe", "L2t", 19.5), ("P10", "Qf", "L2c", 22.5), ("P11", "Qf", "L2t", 24.5),
                         ("P12", "Qg", "L2t", 26.5), ("P13", "Qg", "L2c", 28.5),
                         ("Qa", "Oab", "L3c", 1.5), ("Qb", "Oab", "L3t", 5.5), ("Qc", "Ocd", "L3t", 9.5), ("Qd", "Ocd", "L3c", 13.5),
                         ("Qe", "Oe", "L3c", 18.5), ("c21", "Oe", "L3t", 21.0), ("Qf", "Ofg", "L3t", 23.5), ("Qg", "Ofg", "L3c", 27.5),
                         ("Oab", "HL", "L4c", 3.5), ("Ocd", "HL", "L4t", 11.5), ("Oe", "HR", "L4t", 19.5), ("Ofg", "HR", "L4c", 25.5),
                         ("HL", "ROOT", "L5c", 7.5), ("HR", "ROOT", "L5t", 22.5)]:
        K.append((ln, a, b, xj))
    return K


def check_tree(page_of_column):
    """the tree must connect ROOT to exactly the chain of each page (keys on the active line of every level)"""
    K = tree_keys(); bad = []
    for page in range(29):
        act = {f"L{k + 1}{'t' if (page >> k) & 1 else 'c'}" for k in range(5)}
        adj = {}
        for ln, a, b, _ in K:
            if ln in act: adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
        seen, st = {"ROOT"}, ["ROOT"]
        while st:
            for v in adj.get(st.pop(), []):
                if v not in seen: seen.add(v); st.append(v)
        got = sorted(int(v[1:]) for v in seen if v.startswith("c"))
        want = [j for j, p in page_of_column.items() if p == page]
        if got != want: bad.append((page, want, got))
    return bad


def _in_tree(rf, xr, yr, ys):
    return ((xr >= rf.CX[0] + TREE_X[0]) & (xr <= rf.CX[-1] + TREE_X[1]) &
            (yr >= rf.RY[0] + ys[0]) & (yr <= rf.RY[0] + ys[1]))


def in_tree(rf, x, y, ys=TREE_CLEAR_Y):
    xr, yr = rf.g2r(x, y)
    return bool(_in_tree(rf, xr, yr, ys))


def tree_clear(rf, gx0, gy0, h, w):
    """bool mask (h, w) of a window at global (gx0, gy0): the tree box (diffusion and metal rebuilt)"""
    xs = np.array([gx0, gx0 + w, gx0, gx0 + w], float); ys = np.array([gy0, gy0, gy0 + h, gy0 + h], float)
    xr, yr = rf.g2r(xs, ys)
    if (xr.max() < rf.CX[0] + TREE_X[0] or xr.min() > rf.CX[-1] + TREE_X[1] or
            yr.max() < rf.RY[0] + TREE_CLEAR_Y[0] or yr.min() > rf.RY[0] + TREE_CLEAR_Y[1]):
        return np.zeros((h, w), bool)
    yy, xx = np.mgrid[0:h, 0:w]
    xr, yr = rf.g2r(xx + gx0, yy + gy0)
    return _in_tree(rf, xr, yr, TREE_CLEAR_Y)


def tie_columns(rf, g, elem_at, problems, TR, cfg, kind=4):
    """template keys of the column trees of all groups; select lines and roots tied per cfg.
    Returns [(node key, name)] for the netlist names."""
    n0 = len(TR)
    TR[:] = [t for t in TR if t[7] in ("ROM", "ROMT") or not in_tree(rf, t[0], t[1], TREE_DROP_Y)]
    problems.append(f"info: ROM tree: {n0 - len(TR)} extracted transistors dropped")
    K = tree_keys(); names = []
    for grp in range(rf.C // 30):
        c0 = 30 * grp

        def node(nm):
            return ("ROM", c0 + int(nm[1:]), 0) if nm[0] == "c" else ("ROMT", grp, nm)
        for ln, a, b, xj in K:
            xr = rf.CX[c0] + xj * (rf.CX[c0 + 29] - rf.CX[c0]) / 29.0
            x, y = rf.r2g(xr, rf.RY[0] + SEL_DY[ln])
            TR.append([round(x, 1), round(y, 1), cfg.get("type", "p"), "v", g.node(("ROMSEL", ln)), g.node(node(a)),
                       g.node(node(b)), "ROMT"])
        names.append((("ROMT", grp, "ROOT"), f"ROM_ROOT{grp}"))
        names.append((("ROMB", grp), f"ROM_BOT{grp}"))
    for ln in SEL_DY: names.append((("ROMSEL", ln), f"ROM_{ln}"))
    for ln, pts in cfg.get("ties", {}).items():
        for L, x, y in pts:
            e = elem_at(L, x, y)
            if e: g.edge(("ROMSEL", ln), e, kind, x, y)
            else: problems.append(f"rom tree: nothing at the {ln} tie {L}({x},{y})")
    for grp, pt in enumerate(cfg.get("roots", [])):
        if not pt: problems.append(f"rom tree: root of group {grp} not tied"); continue
        e = elem_at(*pt)
        if e: g.edge(("ROMT", grp, "ROOT"), e, kind, pt[1], pt[2])
        else: problems.append(f"rom tree: nothing at the root tie of group {grp} {pt}")
    problems.append(f"info: ROM tree: {len(K) * (rf.C // 30)} template keys")
    return names


# ---------------------------------------------------------------------------------------------------
# Bottom of the array (overrides "rom": {"bottom": {...}})
#
# Each group's chain bottoms end on a bottom rail (template node ("ROMB", g)).  Under it, all on one gate line
# (EVAL, y ~ 6527 .. 6545, extracted in pieces):
#   - a p key from the rail to the precharge supply (j ~ 1: a wide diffusion block with a long gate window
#     and a row of contacts to the supply line at y ~ 6595; missed by the extraction in groups 0, 3, 4);
#   - two wide n keys from the rail to the ground bus (j ~ 10 and ~ 22, drains on the bus y ~ 6572 .. 6593,
#     extracted in the pieces 4022 | 4487 | 4534 in ram44; the same bus is the source of the word-line
#     precharge keys at the left edge and the p-well guard ring of the array).
# A NAND ROM read: with the word lines decoded and EVAL low the chains are charged from both ends (roots by
# PRE, bottoms by the p key); EVAL high grounds the bottoms and a chain without a key on the selected row
# pulls its root low.  The extracted devices in the key row are dropped and replaced by template keys.
BOT_KEYS = ((1.0, "p", "PSUP"), (10.0, "n", "GND"), (21.9, "n", "GND"))
BOT_DY = 89.0                     # key row: y_rot = RY[-1] + 89 (row 62 + 89)
BOT_DROP = (80.0, 100.0)          # extracted transistors dropped in this dy band under the array


def tie_bottom(rf, g, elem_at, problems, TR, cfg, kind=4):
    """template keys under the array of each group; EVAL / GND tied to cfg points (one per group: they join the
    extracted pieces of the gate line and of the ground bus).  Names: ROM_EVAL; GND -> cfg["gnd_name"] (VSS),
    PSUP -> cfg["psup_name"] (VDD) unless tied."""
    pitch = (rf.CX[-1] - rf.CX[0]) / (rf.C - 1)
    n0 = len(TR)

    def in_box(x, y):
        xr, yr = rf.g2r(x, y)
        return (rf.CX[0] - 10 <= xr <= rf.CX[-1] + 10) and (rf.RY[-1] + BOT_DROP[0] <= yr <= rf.RY[-1] + BOT_DROP[1])
    TR[:] = [t for t in TR if t[7] in ("ROM", "ROMT") or not in_box(t[0], t[1])]
    problems.append(f"info: ROM bottom: {n0 - len(TR)} extracted transistors dropped")
    for grp in range(rf.C // 30):
        for j, ty, other in BOT_KEYS:
            x, y = rf.r2g(rf.CX[0] + (30 * grp + j) * pitch, rf.RY[-1] + BOT_DY)
            TR.append([round(x, 1), round(y, 1), ty, "h", g.node(("ROMT", "EVAL")), g.node(("ROMB", grp)),
                       g.node(("ROMT", other)), "ROMT"])
    for key in ("EVAL", "GND", "PSUP"):
        for L, x, y in cfg.get(key.lower(), []):
            e = elem_at(L, x, y)
            if e: g.edge(("ROMT", key), e, kind, x, y)
            else: problems.append(f"rom bottom: nothing at the {key} tie {L}({x},{y})")
    problems.append(f"info: ROM bottom: {len(BOT_KEYS) * (rf.C // 30)} template keys")
    names = [(("ROMT", "EVAL"), "ROM_EVAL")]
    if cfg.get("gnd_name"): names.append((("ROMT", "GND"), cfg["gnd_name"]))
    if cfg.get("psup_name"): names.append((("ROMT", "PSUP"), cfg["psup_name"]))
    return names


# ---------------------------------------------------------------------------------------------------
# Complement inverters of the select lines (overrides "rom": {"selinv": {...}})
#
# At the left edge of the tree, one CMOS inverter per page bit: a p (x ~ 2403, source on the substrate-tap
# strip x ~ 2392) and an n (x ~ 2467, inside the p-well, source on the n+ ground strip x ~ 2458), gates on the
# true line L<k>t (from the page register), drains on L<k>c.  The metal over them is mostly lost in the mask
# (two p gates had no net, the n keys of bits 1..3 were not extracted), so the ten devices are rebuilt here.
def tie_selinv(rf, g, elem_at, problems, TR, cfg, kind=4):
    x0, y0, x1, y1 = cfg["box"]
    n0 = len(TR)
    TR[:] = [t for t in TR if t[7] in ("ROM", "ROMT") or not (x0 <= t[0] <= x1 and y0 <= t[1] <= y1)]
    for k, (px, py), (nx, ny) in cfg["inv"]:
        gt, dc = g.node(("ROMSEL", f"L{k}t")), g.node(("ROMSEL", f"L{k}c"))
        TR.append([px, py, "p", "h", gt, g.node(("ROMT", "SVDD")), dc, "ROMT"])
        TR.append([nx, ny, "n", "h", gt, g.node(("ROMT", "SVSS")), dc, "ROMT"])
    problems.append(f"info: ROM select inverters: {n0 - len(TR) + 2 * len(cfg['inv'])} extracted transistors dropped, "
                    f"{2 * len(cfg['inv'])} template keys")
    return [(("ROMT", "SVDD"), cfg.get("vdd_name", "VDD")), (("ROMT", "SVSS"), cfg.get("vss_name", "VSS"))]
