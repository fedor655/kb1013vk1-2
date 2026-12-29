"""netbbox.py <work> net... [box=x0,y0,x1,y1] : bounding box, pixel count and connected parts of each net in gnetD / gnetM."""
import sys, os
import numpy as np
from scipy import ndimage as ndi
work = sys.argv[1]
opt = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
nets = [int(a) for a in sys.argv[2:] if "=" not in a]
bx = [int(v) for v in opt.get("box", "0,0,99999,99999").split(",")]
for L in "DM":
    G = np.load(os.path.join(work, f"gnet{L}.npy"), mmap_mode="r")
    H, W = G.shape
    x0, y0, x1, y1 = max(0, bx[0]), max(0, bx[1]), min(W, bx[2]), min(H, bx[3])
    S = 1024
    for n in nets:
        tot = 0; xs0 = ys0 = 10 ** 9; xs1 = ys1 = -1; parts = []
        for yy in range(y0, y1, S):
            blk = np.asarray(G[yy:min(y1, yy + S), x0:x1]) == n
            if not blk.any(): continue
            ys, xs = np.nonzero(blk)
            tot += len(xs); xs0 = min(xs0, xs.min() + x0); xs1 = max(xs1, xs.max() + x0)
            ys0 = min(ys0, ys.min() + yy); ys1 = max(ys1, ys.max() + yy)
        if tot:
            sub = np.asarray(G[ys0:ys1 + 1, xs0:xs1 + 1]) == n
            lab, k = ndi.label(sub, np.ones((3, 3)))
            sl = ndi.find_objects(lab)
            parts = sorted(((int((lab[s] == i + 1).sum()), s[1].start + xs0, s[0].start + ys0, s[1].stop + xs0, s[0].stop + ys0)
                            for i, s in enumerate(sl)), reverse=True)
            print(f"{L} net {n}: {tot} px, box ({xs0},{ys0})-({xs1},{ys1}), {k} parts: {parts[:8]}")
        else:
            print(f"{L} net {n}: none")
