"""Bridge breaks in straight metal lines (input to egraph.py build).

The threshold metal mask loses a line where the aluminium runs dim over oxide steps and
contact frames (typically 5-20 px, e.g. a PLA input line just before its driver contact),
so the line falls apart and its gates lose their driver. Such a break is recognised by:
  * two different metal pieces A, B facing each other across a short gap along a row or a
    column (gap <= GMAX px), with similar line width and aligned edges at the gap;
  * in the metal photo the line's dark edges continue through the gap: in most gap rows the
    line centre is brighter than both edge columns (a "ridge");
  * in the no-metal photo there is no such ridge at the same place (a diffusion stripe
    under the oxide would also show a ridge in the metal photo; metal itself does not show
    in the no-metal photo).

    from mbridge import tile_bridges
    tile_bridges(work, tile) -> [(sub_a, sub_b, x_global, y_global, gap_len, width, score, strict), ...]
    strict: the original rule (ridge in >= FRAC of the gap rows); the relaxed rules (FRAC_LO with a
    clear mean ridge, the outline-row ridge) are left to egraph as conditional links ("cap")
CLI (debug): python -I mbridge.py <work> <tile_id> [out.png]
"""
import os, sys, json
import numpy as np
import cv2

GMAX = 24          # longest gap to bridge, px
WMIN, WMAX = 4, 22  # line width range, px
RIDGE = 12         # metal photo: centre minus edges, grey levels
NM_RIDGE = 10      # no-metal photo: a ridge this strong means topography, not metal
FRAC = 0.7         # share of gap rows that must show the ridge
FRAC_LO = 0.45     # ... or this share, when the gap as a whole shows a clear ridge:
MEAN_RIDGE = 25    # centre minus edges over all gap rows (a line crossing a diffusion stripe:
#   the stripe's edges draw dark oxide steps across the line, a few gap rows lose the ridge)
GAP_ROWS = "centre"  # ridge rows: only where the line centre is not metal ("envelope": all)
OUTLINE_REACH = 5  # ... or the ridge against the darkest outline row within this many px outside
#   the line edges (the mask takes the line narrower than it is where it runs dim; its
#   own edge rows are then still metal)
FRAC_OUT, MEAN_OUT = 0.6, 30


def _runs(mask_line):
    """start/end (exclusive) of True runs in a 1-D bool array"""
    d = np.diff(np.concatenate([[0], mask_line.astype(np.int8), [0]]))
    return np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]


def _width_at(lab, k, along, cross_lo, cross_hi, vertical):
    """extent of piece k on one row (vertical line) / column (horizontal line) near the gap"""
    if vertical:
        seg = lab[along, max(0, cross_lo - WMAX):cross_hi + WMAX]
        off = max(0, cross_lo - WMAX)
    else:
        seg = lab[max(0, cross_lo - WMAX):cross_hi + WMAX, along]
        off = max(0, cross_lo - WMAX)
    idx = np.nonzero(seg == k)[0]
    if not len(idx): return None
    # the run of k that overlaps the gap's cross range
    s, e = _runs(seg == k)
    for a, b in zip(s, e):
        if a + off <= cross_hi and b + off >= cross_lo:
            return a + off, b + off
    return None


def tile_bridges(work, t, debug=False):
    d = os.path.join(work, "tiles", t["id"])
    sub = np.load(os.path.join(d, "sub.npz"))["smreg"]
    Lm = cv2.cvtColor(cv2.imread(os.path.join(d, "m.png")), cv2.COLOR_BGR2LAB)[:, :, 0].astype(np.float32)
    Ln = cv2.cvtColor(cv2.imread(os.path.join(d, "nm.png")), cv2.COLOR_BGR2LAB)[:, :, 0].astype(np.float32)
    H, W = sub.shape
    cand = {}
    for vertical in (True, False):
        lab = sub if vertical else sub.T
        Lm_ = Lm if vertical else Lm.T
        n_lines = lab.shape[1]
        for x in range(n_lines):
            col = lab[:, x]
            s, e = _runs(col == 0)
            for a, b in zip(s, e):                       # gap rows a..b-1 between metal pieces
                if a == 0 or b >= len(col) or b - a > GMAX: continue
                ka, kb = int(col[a - 1]), int(col[b])
                if ka == kb or ka == 0 or kb == 0: continue
                key = (vertical, min(ka, kb), max(ka, kb), a // 4)
                c = cand.setdefault(key, dict(xs=[], a=a, b=b, ka=ka, kb=kb))
                c["xs"].append(x); c["a"] = min(c["a"], a); c["b"] = max(c["b"], b)
    out = []
    seen = set()
    for (vertical, k1, k2, _), c in cand.items():
        if (vertical, k1, k2) in seen: continue
        xs = np.array(sorted(c["xs"]))
        # the gap's cross extent: the longest run of consecutive columns
        brk = np.nonzero(np.diff(xs) > 1)[0]
        groups = np.split(xs, brk + 1)
        g = max(groups, key=len)
        x0, x1 = int(g[0]), int(g[-1]) + 1
        wg = x1 - x0
        if wg < WMIN - 2 or wg > WMAX: continue
        lab = sub if vertical else sub.T
        Lm_, Ln_ = (Lm, Ln) if vertical else (Lm.T, Ln.T)
        a, b = c["a"], c["b"]
        ra = _width_at(lab, c["ka"], a - 1, x0, x1, True)
        rb = _width_at(lab, c["kb"], b, x0, x1, True)
        if ra is None or rb is None: continue
        wa, wb = ra[1] - ra[0], rb[1] - rb[0]
        if not (WMIN <= wa <= WMAX and WMIN <= wb <= WMAX): continue
        if abs(wa - wb) > 4 or abs(ra[0] - rb[0]) > 3 or abs(ra[1] - rb[1]) > 3: continue
        # both pieces must be line-like along the bridging direction: metal continues
        # beyond the gap on both sides for at least 4 px with about the same width
        ok = True
        for k, y_end, step in ((c["ka"], a - 1, -1), (c["kb"], b, 1)):
            for dy in (2, 4):
                yy = y_end + step * dy
                if not (0 <= yy < lab.shape[0]): ok = False; break
                r = _width_at(lab, k, yy, x0, x1, True)
                if r is None or abs((r[1] - r[0]) - (wa if k == c["ka"] else wb)) > 4: ok = False; break
            if not ok: break
        if not ok: continue
        lo = (ra[0] + rb[0]) // 2; hi = (ra[1] + rb[1]) // 2      # line edges (exclusive hi)
        if lo - 2 < 0 or hi + 2 > lab.shape[1]: continue
        cen = slice(lo + 2, hi - 2) if hi - lo > 6 else slice(lo + 1, hi - 1)
        # edge columns: the dark outline straddles the mask boundary
        el = slice(max(0, lo - 2), lo + 1); er = slice(hi - 1, hi + 2)

        def ridge(rows, L_):
            per_row = np.array([L_[y, cen].mean() - max(L_[y, el].mean(), L_[y, er].mean()) for y in rows])
            whole = float(L_[rows, cen].mean() - max(L_[rows, el].mean(), L_[rows, er].mean()))
            return per_row, whole

        rows = np.arange(a, b)
        rn, _ = ridge(rows, Ln_)
        nmr = float(np.median(rn))
        if nmr >= NM_RIDGE: continue
        # rows scored: the envelope of the row runs (it takes in rows inside a piece where one piece
        # ends later on an outline row) and, failing that, only the rows where the line centre is free
        mid = (lo + hi) // 2
        free = rows[lab[rows, mid] == 0]
        good = strict = False
        for rr in ((rows, free) if GAP_ROWS == "centre" and len(free) else (rows,)):
            rm, mr = ridge(rr, Lm_)
            frac = float((rm >= RIDGE).mean())
            if frac >= FRAC or (frac >= FRAC_LO and mr >= MEAN_RIDGE):
                good = True; strict = rr is rows and frac >= FRAC; break
        if not good and OUTLINE_REACH and len(free) and lo - OUTLINE_REACH >= 0 and hi + OUTLINE_REACH <= lab.shape[1]:
            # the outline: per side the darkest column (mean over the free gap rows) within reach
            sub_ = Lm_[free][:, lo - OUTLINE_REACH:hi + OUTLINE_REACH]
            cm = sub_.mean(axis=0)
            jl = int(np.argmin(cm[:OUTLINE_REACH + 1])); jr = int(np.argmin(cm[-(OUTLINE_REACH + 1):])) + sub_.shape[1] - OUTLINE_REACH - 1
            cen_ = sub_[:, jl + 2:jr - 1]
            if cen_.shape[1] >= 3:
                edge_ = np.maximum(sub_[:, jl], sub_[:, jr])
                rr_ = cen_.mean(axis=1) - edge_
                frac = float((rr_ >= RIDGE).mean())
                good = frac >= FRAC_OUT and float(rr_.mean()) >= MEAN_OUT
        if not good: continue
        seen.add((vertical, k1, k2))
        cy, cx = (a + b) / 2, (lo + hi) / 2
        if not vertical: cx, cy = cy, cx
        out.append((c["ka"], c["kb"], float(cx + t["ox"]), float(cy + t["oy"]), int(b - a), int(hi - lo), round(frac, 2), strict))
    return out


def main():
    work, tid = sys.argv[1], sys.argv[2]
    tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
    t = next(t for t in tiles if t["id"] == tid)
    br = tile_bridges(work, t)
    print(f"{tid}: {len(br)} bridges")
    for b in br[:40]: print("  ", b)
    if len(sys.argv) > 3:
        d = os.path.join(work, "tiles", tid)
        m = cv2.imread(os.path.join(d, "m.png"))
        for ka, kb, x, y, gl, w, fr, st in br:
            cv2.circle(m, (int(x - t["ox"]), int(y - t["oy"])), 8, (255, 0, 255), 2)
        cv2.imwrite(sys.argv[3], m)


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------------------- gate stubs
STUB_AREA = 600     # the metal over a gate window cut off from its line: a small piece
STUB_EXT = 40       # ... no longer than this either way
STUB_REACH = 30     # the line's ends within this many px of the stub's edge
STUB_WTOL = 4       # widths of the two line ends agree within this; their runs overlap the stub's
STUB_LINE = 12      # ... and each goes on away from the stub for at least this many px


def _run_at(sm, k, along, centre, vertical, lo_hi=None):
    """the run of label k crossing row/column `along` nearest to `centre` (cross coordinate)"""
    line = sm[along, :] if vertical else sm[:, along]
    s, e = _runs(line == k)
    if not len(s): return None
    best = min(zip(s, e), key=lambda r: 0 if r[0] <= centre < r[1] else min(abs(r[0] - centre), abs(r[1] - 1 - centre)))
    return int(best[0]), int(best[1])


def stub_bridges(work, t):
    """Lines broken on both sides of a gate row. A wide stripe with gate windows under a crossing line
    draws two dark bars (its edges) plus the window frame across the line, more than the frame repair
    in extract.py spans: the line falls into the part above, a stub over the window (the gate) and the
    part below, and the stub's transistor and the far part lose the driver (the ROM's upper select
    line at x = 7258, y 3663-3705). A stub (small metal piece under a transistor's gate) with line ends
    of matching width straight on both sides along one axis is joined to both. The edges are
    conditional (egraph "cap": refused when both sides already have drivers).
    Returns [(stub, other, x_global, y_global)]."""
    d = os.path.join(work, "tiles", t["id"])
    sm = np.load(os.path.join(d, "sub.npz"))["smreg"]
    nl = json.load(open(os.path.join(d, "netlist.json")))
    c = t["core"]; H, W = sm.shape
    out, done = [], set()
    for tr in nl["transistors"]:
        gx, gy = tr["x"] + t["ox"], tr["y"] + t["oy"]
        if not (c[0] <= gx < c[2] and c[1] <= gy < c[3]): continue
        lx, ly = int(round(tr["x"])), int(round(tr["y"]))
        w_ = sm[max(0, ly - 2):ly + 3, max(0, lx - 2):lx + 3].ravel(); w_ = w_[w_ > 0]
        if not len(w_): continue
        k = int(np.bincount(w_).argmax())
        if k in done: continue
        done.add(k)
        y0, y1, x0, x1 = max(0, ly - STUB_EXT), min(H, ly + STUB_EXT + 1), max(0, lx - STUB_EXT), min(W, lx + STUB_EXT + 1)
        ys, xs = np.nonzero(sm[y0:y1, x0:x1] == k)
        if not len(xs) or len(xs) > STUB_AREA: continue
        ys = ys + y0; xs = xs + x0
        if ys.min() == y0 and y0 > 0 or ys.max() == y1 - 1 and y1 < H: continue      # longer: a line
        if xs.min() == x0 and x0 > 0 or xs.max() == x1 - 1 and x1 < W: continue
        sy0, sy1, sx0, sx1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
        cyy, cxx = (sy0 + sy1) // 2, (sx0 + sx1) // 2
        for vertical in (True, False):
            ends = []
            for step in (-1, 1):
                hit = None
                for off in (-1, 0, 1):
                    if vertical: x = cxx + off; y = sy0 if step < 0 else sy1
                    else: y = cyy + off; x = sx0 if step < 0 else sx1
                    for s_ in range(1, STUB_REACH + 1):
                        xx, yy = (x, y + step * s_) if vertical else (x + step * s_, y)
                        if not (0 <= xx < W and 0 <= yy < H): break
                        v = int(sm[yy, xx])
                        if v == k: continue
                        if v:
                            if hit is None or s_ < hit[1]: hit = (v, s_, xx, yy)
                            break
                ends.append(hit)
            if ends[0] is None or ends[1] is None or ends[0][0] == ends[1][0]: continue
            # each end must be a line going on away from the stub (not the next stub of the row)
            def _goes_on(v, xx, yy, step):
                n = 0
                while 0 <= xx < W and 0 <= yy < H and sm[yy, xx] == v and n < STUB_LINE:
                    n += 1
                    if vertical: yy += step
                    else: xx += step
                return n >= STUB_LINE
            if not all(_goes_on(v, xx, yy, st) for (v, s_, xx, yy), st in zip(ends, (-1, 1))): continue
            # widths: each end's run across the axis at its first row/column, and the stub's
            ws = []
            for v, s_, xx, yy in ends:
                r = _run_at(sm, v, yy if vertical else xx, xx if vertical else yy, vertical)
                ws.append(r)
            rs = _run_at(sm, k, cyy if vertical else cxx, cxx if vertical else cyy, vertical)
            if None in ws or rs is None: continue
            wa, wb = ws[0][1] - ws[0][0], ws[1][1] - ws[1][0]
            if not (3 <= wa <= 24 and 3 <= wb <= 24) or abs(wa - wb) > STUB_WTOL: continue
            ov = lambda r1, r2: min(r1[1], r2[1]) - max(r1[0], r2[0])
            if ov(ws[0], rs) < 2 or ov(ws[1], rs) < 2 or ov(ws[0], ws[1]) < 2: continue
            for v, s_, xx, yy in ends:
                mx, my = ((cxx, (yy + (sy0 if yy < sy0 else sy1)) / 2) if vertical else ((xx + (sx0 if xx < sx0 else sx1)) / 2, cyy))
                out.append((k, v, float(mx + t["ox"]), float(my + t["oy"])))
            break
    return out
