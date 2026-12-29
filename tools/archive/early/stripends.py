"""stripends.py <work> <netlist> net... : for each net, its diffusion pixels' extent (gnetD) and, at its top and bottom
ends, what lies just beyond (other diffusion nets within 30 px straight up/down, transistors within 12 px)."""
import sys, os, json, collections
import numpy as np
w, nlp = sys.argv[1], sys.argv[2]
gD = np.load(os.path.join(w, "gnetD.npy"), mmap_mode="r")
nl = json.load(open(nlp)); T = nl["transistors"]
for a in sys.argv[3:]:
    n = int(a)
    # search a window around the decoder for its pixels (strips are vertical; take the bounding box of all pixels)
    ys, xs = [], []
    for y0 in range(3000, 4800, 200):
        blk = np.asarray(gD[y0:y0 + 200, 2300:7400])
        yy, xx = np.nonzero(blk == n)
        ys.append(yy + y0); xs.append(xx + 2300)
    ys = np.concatenate(ys); xs = np.concatenate(xs)
    if not len(ys): print(n, "no pixels"); continue
    yt, yb = ys.min(), ys.max()
    xt = int(np.median(xs[ys <= yt + 2])); xb = int(np.median(xs[ys >= yb - 2]))
    res = []
    for lab, x, y, d in (("top", xt, yt, -1), ("bot", xb, yb, 1)):
        col = np.asarray(gD[min(y, y + 30 * d):max(y, y + 30 * d) + 1, x - 3:x + 4])
        other = collections.Counter(v for v in col.ravel().tolist() if v >= 0 and v != n)
        tr = [f"{t['type']}({t['x']:.0f},{t['y']:.0f}) g{t['g']} {t['s']}/{t['d']}" for t in T
              if abs(t["x"] - x) < 14 and abs(t["y"] - y) < 14]
        res.append(f"{lab} ({x},{y}) beyond {dict(other)} tr {tr}")
    print(f"{n}: x {xs.min()}..{xs.max()} y {yt}..{yb} | " + " | ".join(res))
