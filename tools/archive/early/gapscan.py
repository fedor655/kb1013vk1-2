"""gapscan.py <work> [maxgap=6] [minrun=3] [maxdark=0.15] [out=gaps.json] [show=60]
Diffusion nets that face each other across a thin gap (1..maxgap px along a row or a column, every gap pixel in no
diffusion piece) whose pixels are mostly not dark on the no-metal photo (pixel class != 0): candidates for a stripe
cut by a pale metal trace ("ghost") rather than ended by an oxide step.  Per net pair: number of crossings (rows /
columns), dark share of the gap pixels, classes in the gap, the colour (n+ / p+ pixel share) on both sides, the
terminals of both nets and where.  Sorted: pairs with a supply rail first, then by crossings."""
import sys, os, json, collections
import numpy as np
work = sys.argv[1]
opt = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
maxgap = int(opt.get("maxgap", 6)); minrun = int(opt.get("minrun", 3)); maxdark = float(opt.get("maxdark", 0.15))
G = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
H, W = G.shape
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
names = {int(k): v.get("name") or "" for k, v in nl["nets"].items()}
term = collections.defaultdict(collections.Counter)
for t in nl["transistors"]:
    term[t["s"]][t["type"] + "sd"] += 1; term[t["d"]][t["type"] + "sd"] += 1; term[t["g"]]["g"] += 1
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
# candidate gap pixels: (pair) -> list of (x, y) of the gap's pixels, crossings count
cross = collections.Counter(); gpx = collections.defaultdict(list); side = collections.defaultdict(list)
def scan(lines, horizontal):
    for r, row in lines:
        v = row >= 0
        xs = np.nonzero(v)[0]
        if len(xs) < 2: continue
        gap = xs[1:] - xs[:-1] - 1
        a = row[xs[:-1]]; b = row[xs[1:]]
        sel = np.nonzero((gap >= 1) & (gap <= maxgap) & (a != b))[0]
        for i in sel:
            p = (int(min(a[i], b[i])), int(max(a[i], b[i])))
            cross[p] += 1
            for q in range(xs[i] + 1, xs[i + 1]):
                gpx[p].append((q, r) if horizontal else (r, q))
            # the two side pixels (for colour)
            side[p].append(((xs[i], r) if horizontal else (r, xs[i]), (xs[i + 1], r) if horizontal else (r, xs[i + 1])))
B = 256
for y0 in range(0, H, B):
    blk = np.asarray(G[y0:min(H, y0 + B)])
    scan(((y0 + i, blk[i]) for i in range(blk.shape[0])), True)
for x0 in range(0, W, B):
    blk = np.asarray(G[:, x0:min(W, x0 + B)]).T
    scan(((x0 + i, blk[i]) for i in range(blk.shape[0])), False)
pairs = [p for p, c in cross.items() if c >= minrun]
print(f"{len(cross)} facing net pairs, {len(pairs)} with >= {minrun} crossings")
# pixel classes from the tiles (core owner)
need = collections.defaultdict(list)
def owner(x, y):
    for t in tiles:
        c = t["core"]
        if c[0] <= x < c[2] and c[1] <= y < c[3]: return t
    return None
pts = {}
for p in pairs:
    for (x, y) in gpx[p]: pts[(x, y)] = None
    for (sa, sb) in side[p]: pts[sa] = None; pts[sb] = None
bytile = collections.defaultdict(list)
for (x, y) in pts:
    t = owner(x, y)
    if t is not None: bytile[t["id"]].append((x, y))
tmap = {t["id"]: t for t in tiles}
for tid, lst in bytile.items():
    t = tmap[tid]
    pc = np.load(os.path.join(work, "tiles", tid, "labels.npz"))["pc"]
    for (x, y) in lst:
        pts[(x, y)] = int(pc[y - t["oy"], x - t["ox"]])
    del pc
res = []
for p in pairs:
    cl = collections.Counter(pts.get(q) for q in gpx[p])
    n = sum(cl.values())
    dark = cl.get(0, 0) / max(1, n)
    if dark > maxdark: continue
    ca = collections.Counter(pts.get(sa) for sa, sb in side[p]); cb = collections.Counter(pts.get(sb) for sa, sb in side[p])
    xs = [x for x, y in gpx[p]]; ys = [y for x, y in gpx[p]]
    res.append(dict(a=p[0], b=p[1], an=names.get(p[0], ""), bn=names.get(p[1], ""), cross=cross[p], dark=round(dark, 2),
                    cls={str(k): v for k, v in cl.items()}, x=int(np.median(xs)), y=int(np.median(ys)),
                    bbox=[min(xs), min(ys), max(xs), max(ys)],
                    ta=dict(term[p[0]]), tb=dict(term[p[1]])))
def railkey(r): return 0 if (r["an"] in ("VDD", "VSS") or r["bn"] in ("VDD", "VSS")) else 1
res.sort(key=lambda r: (railkey(r), -r["cross"]))
show = int(opt.get("show", 60))
print(f"{len(res)} pairs with dark share <= {maxdark}")
for r in res[:show]:
    print(f"{r['a']}{'(' + r['an'] + ')' if r['an'] else ''} | {r['b']}{'(' + r['bn'] + ')' if r['bn'] else ''}  "
          f"x{r['cross']} dark {r['dark']} cls {r['cls']} at ({r['x']},{r['y']}) box {r['bbox']}  ta {r['ta']} tb {r['tb']}")
if "out" in opt: json.dump(res, open(opt["out"], "w"), default=int)
