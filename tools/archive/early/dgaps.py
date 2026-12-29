"""dgaps.py <work> <netlist> [maxgap=6] [minrun=12] [out=mgaps.json] : collinear breaks in straight diffusion lines (gnetD):
a run of net a along a column (row), a gap of 1..maxgap px, then a run of net b != a, both runs >= minrun px, with
the same line width (+-2 px) and centre (+-2 px) right before / after the gap.  Grouped per (a, b, gap position);
printed with each net's gate / source-drain counts and name."""
import sys, os, json, collections
import numpy as np
w, nlp = sys.argv[1], sys.argv[2]
opt = dict(a.split("=", 1) for a in sys.argv[3:] if "=" in a)
MG, MR = int(opt.get("maxgap", 6)), int(opt.get("minrun", 12))
gM = np.load(os.path.join(w, "gnetD.npy"), mmap_mode="r")
H, W = gM.shape
nl = json.load(open(nlp)); T = nl["transistors"]
names = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
ng = collections.Counter(t["g"] for t in T); nsd = collections.Counter([t["s"] for t in T] + [t["d"] for t in T])


def runs(v):
    """(label, start, end) runs of a 1-D label array"""
    ch = np.nonzero(np.diff(v))[0] + 1
    st = np.concatenate([[0], ch]); en = np.concatenate([ch, [len(v)]])
    return [(int(v[s]), int(s), int(e)) for s, e in zip(st, en)]


def width(A, axis, pos, line, c, lab):
    """extent of label lab across the line direction at (pos along, c across)"""
    v = A[pos, :] if axis == 0 else A[:, pos]
    lo = c
    while lo - 1 >= 0 and v[lo - 1] == lab and c - lo < 30: lo -= 1
    hi = c
    while hi + 1 < len(v) and v[hi + 1] == lab and hi - c < 30: hi += 1
    return lo, hi
found = collections.defaultdict(list)
BAND = 400
for axis in (0, 1):            # 0: vertical lines (walk along y in each column); 1: horizontal lines
    L = W if axis == 0 else H
    for b0 in range(0, (H if axis == 0 else W), BAND):
        b1 = min(b0 + BAND + 2 * MR + MG, H if axis == 0 else W)
        blk = np.asarray(gM[b0:b1, :]) if axis == 0 else np.asarray(gM[:, b0:b1]).T   # rows = along-line coordinate
        # blk[i, j]: i along the line, j across
        for j in range(blk.shape[1]):
            col = blk[:, j]
            if (col >= 0).sum() < 2 * MR: continue
            rr = runs(col)
            for k in range(1, len(rr) - 1):
                lab, s, e = rr[k]
                if lab != -1 or not (1 <= e - s <= MG): continue
                a, sa, ea = rr[k - 1]; b, sb, eb = rr[k + 1]
                if a < 0 or b < 0 or a == b or ea - sa < MR or eb - sb < MR: continue
                if b0 + s < b0 + (0 if b0 == 0 else MR): continue
                if s >= BAND + MR and b1 < (H if axis == 0 else W): continue   # the next band has it
                # widths across the line just before / after the gap
                pa, pb = s - 3, e + 2
                la, ha = width(blk, 0, pa, None, j, a); lb, hb = width(blk, 0, pb, None, j, b)
                wa, wb = ha - la + 1, hb - lb + 1
                if not (4 <= wa <= 16 and 4 <= wb <= 16 and abs(wa - wb) <= 2 and abs((la + ha) - (lb + hb)) <= 4): continue
                g0 = b0 + s
                if axis == 0: x, y = j, g0 + (e - s) / 2
                else: x, y = g0 + (e - s) / 2, j
                found[(min(a, b), max(a, b), axis, int(round(g0)) // 4)].append((x, y, e - s, wa))
res = []
for (a, b, axis, _), lst in found.items():
    xs = [p[0] for p in lst]; ys = [p[1] for p in lst]
    res.append(dict(a=a, b=b, axis="v" if axis == 0 else "h", x=round(float(np.mean(xs)), 1), y=round(float(np.mean(ys)), 1),
                    gap=max(p[2] for p in lst), width=max(p[3] for p in lst), cols=len(lst)))
# keep gaps seen on most of the line's width (a speck across the whole line)
res = [r for r in res if r["cols"] >= max(3, r["width"] // 2)]
txy = np.array([(t["x"], t["y"]) for t in T])
res = [r for r in res if not (np.hypot(txy[:, 0] - r["x"], txy[:, 1] - r["y"]) < r["gap"] / 2 + 7).any()]
res.sort(key=lambda r: (r["y"], r["x"]))


def info(n):
    return f"{n}{'(' + names[n] + ')' if n in names else ''} g{ng.get(n, 0)} sd{nsd.get(n, 0)}"
print(len(res), "collinear metal gaps")
for r in res:
    print(f"  {r['axis']} ({r['x']},{r['y']}) gap {r['gap']} w {r['width']} cols {r['cols']}: {info(r['a'])} | {info(r['b'])}")
json.dump(res, open(opt.get("out", "dgaps.json"), "w"))
