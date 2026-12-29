"""crumbgap.py <work> <netlist> [maxa=60] [reach=10]: dangling S/D terminals whose net is a lone small diffusion crumb
(1 S/D, no gate, no metal, <= maxa px): distance from the crumb's far edge (away from the gate centre, along the
S/D axis) to the first other diffusion net, and that net. Histogram + list."""
import sys, os, json, collections
import numpy as np
from scipy import ndimage as ndi
a = sys.argv[1:]; work = a[0]; nl = json.load(open(a[1])); opt = dict(v.split("=", 1) for v in a[2:] if "=" in v)
maxa = int(opt.get("maxa", 60)); reach = int(opt.get("reach", 10))
T = nl["transistors"]; D = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r"); M = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r")
sd = collections.Counter(); g = collections.Counter()
for t in T: sd[t["s"]] += 1; sd[t["d"]] += 1; g[t["g"]] += 1
hist = collections.Counter(); rows = []
for t in T:
    for k in ("s", "d"):
        n = t[k]
        if n is None or sd[n] != 1 or g[n]: continue
        x, y = int(t["x"]), int(t["y"])
        win = np.asarray(D[y - 30:y + 31, x - 30:x + 31]); m = win == n
        if not m.any() or m.sum() > maxa: continue
        if (np.asarray(M[y - 30:y + 31, x - 30:x + 31]) == n).any(): continue
        ys, xs = np.nonzero(m); cx, cy = xs.mean() - 30, ys.mean() - 30
        ux, uy = ((1 if cx > 0 else -1), 0) if abs(cx) >= abs(cy) else (0, (1 if cy > 0 else -1))
        hit = None
        for step in range(1, reach + 1):
            if ux:
                xe = (xs.max() if ux > 0 else xs.min()) + ux * step
                vals = [int(win[yy, xe]) for yy in range(ys.min(), ys.max() + 1) if 0 <= xe < win.shape[1]]
            else:
                ye = (ys.max() if uy > 0 else ys.min()) + uy * step
                vals = [int(win[ye, xx]) for xx in range(xs.min(), xs.max() + 1) if 0 <= ye < win.shape[0]]
            vals = [v for v in vals if v >= 0 and v != n]
            if vals: hit = (step, collections.Counter(vals).most_common(1)[0][0]); break
        hist[hit[0] if hit else None] += 1
        rows.append((t["type"], t["x"], t["y"], k, n, int(m.sum()), hit))
print("dangling crumb terminals:", len(rows))
print("distance histogram:", sorted(hist.items(), key=lambda kv: (kv[0] is None, kv[0] or 0)))
if opt.get("list"):
    for r in rows:
        if r[6] and r[6][0] >= int(opt.get("list")): print("  ", r)
