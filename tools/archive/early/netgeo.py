"""netgeo.py <work> net [net ...]: connected pieces of each net on the gnetM / gnetD maps (bbox, area)."""
import sys, os, numpy as np
from scipy import ndimage as ndi
work = sys.argv[1]
for L in ("M", "D"):
    g = np.load(os.path.join(work, f"gnet{L}.npy"), mmap_mode="r")
    for n in map(int, sys.argv[2:]):
        ys, xs = np.nonzero(g == n) if g.size < 2e8 else (None, None)
        if ys is None or not len(ys): print(L, n, "none"); continue
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        sub = (np.asarray(g[y0:y1 + 1, x0:x1 + 1]) == n)
        lab, k = ndi.label(sub, structure=np.ones((3, 3)))
        objs = ndi.find_objects(lab)
        print(L, n, f"{k} pieces")
        for i, sl in enumerate(objs):
            a = int((lab[sl] == i + 1).sum())
            if a < 15: continue
            print(f"   x {x0 + sl[1].start}..{x0 + sl[1].stop - 1}  y {y0 + sl[0].start}..{y0 + sl[0].stop - 1}  area {a}")
