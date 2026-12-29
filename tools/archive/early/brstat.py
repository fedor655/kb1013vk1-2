"""brstat.py <tiledir> <tile_id> : statistics of the metal step-repair bridges of one tile (needs the
dbg_bridge.npz dump of extract.py, EXTRACT_DUMP=1). For every bridge component that joins two
separate metal parts (area >= 30) prints the global position, size, the darkest / median metal-photo L
under it and the longest run of very dark pixels (L < 80) along the bridging axis."""
import sys, os
import numpy as np
from scipy import ndimage as ndi
d, tid = sys.argv[1], sys.argv[2]
j, i = map(int, tid[1:].split("_")); ox, oy = 850 + 1024 * i, 400 + 1024 * j
z = np.load(os.path.join(d, "dbg_bridge.npz"))
old, aH, aV, pre, Lm = z["old"], z["addH"], z["addV"], z["pre"], z["Lm"]
br = (old | aH | aV) & ~pre
pl, pn = ndi.label(pre)
pa = ndi.sum(np.ones(pl.shape), pl, np.arange(1, pn + 1))
bl, bn = ndi.label(br)
rows = []
for k, sl in enumerate(ndi.find_objects(bl), 1):
    if sl is None: continue
    y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
    Y0, Y1, X0, X1 = max(0, y0 - 2), min(pl.shape[0], y1 + 2), max(0, x0 - 2), min(pl.shape[1], x1 + 2)
    m = bl[Y0:Y1, X0:X1] == k
    ring = ndi.binary_dilation(m, np.ones((3, 3), bool)) & ~m
    parts = [int(p) for p in np.unique(pl[Y0:Y1, X0:X1][ring]) if p > 0 and pa[p - 1] >= 30]
    if len(parts) < 2: continue
    v = Lm[Y0:Y1, X0:X1][m]
    # longest run of L < 80 along each column / row of the component
    dk = (Lm[Y0:Y1, X0:X1] < 80) & m
    run = 0
    for axis in (0, 1):
        a = dk if axis == 0 else dk.T
        for col in a.T:
            r = c = 0
            for b in col:
                c = c + 1 if b else 0; r = max(r, c)
            run = max(run, r)
    kind = "old" if old[y0:y1, x0:x1][bl[y0:y1, x0:x1] == k].any() else "add"
    rows.append((int(v.min()), int(np.median(v)), run, x0 + ox, y0 + oy, x1 - x0, y1 - y0, kind, len(parts)))
rows.sort()
print(tid, "joining bridges", len(rows))
h = np.histogram([r[0] for r in rows], bins=[0, 60, 80, 100, 120, 140, 170, 256])[0]
print("min L histogram [0,60,80,100,120,140,170,256):", h.tolist())
for r in rows:
    print(f"minL {r[0]:3d} medL {r[1]:3d} darkrun {r[2]:2d}  at ({r[3]},{r[4]}) {r[5]}x{r[6]} {r[7]} parts {r[8]}")
