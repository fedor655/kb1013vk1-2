"""lineends.py <work> <netlist> net... [minlen=15] [box=x0,y0,x1,y1]: dead ends of a net's metal.  Skeleton of the net's
metal pixels (gnetM); end points (one neighbour) are listed with the nearest transistor that uses the net (gate or S/D)
and its distance, and the nets of other metal / diffusion within 6 px of the end (what the line may have lost)."""
import sys, os, json, collections
import numpy as np
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
a = sys.argv[1:]; opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
work = a[0]; nl = json.load(open(a[1])); nets = [int(x) for x in a[2:] if "=" not in x]
M = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r"); D = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
T = nl["transistors"]
use = collections.defaultdict(list)
for t in T:
    use[t["g"]].append(("g", t)); use[t["s"]].append(("sd", t)); use[t["d"]].append(("sd", t))
bx = [int(v) for v in opt.get("box", "0,0,99999,99999").split(",")]
for n in nets:
    # bounding box of the net's metal from a coarse pass
    H, W = M.shape; pts = []
    for y0 in range(0, H, 512):
        blk = np.asarray(M[y0:y0 + 512]); ys, xs = np.nonzero(blk == n)
        if len(ys): pts.append((ys.min() + y0, ys.max() + y0, xs.min(), xs.max()))
    if not pts: print(n, "no metal"); continue
    Y0 = max(0, min(p[0] for p in pts) - 8, bx[1]); Y1 = min(H, max(p[1] for p in pts) + 9, bx[3])
    X0 = max(0, min(p[2] for p in pts) - 8, bx[0]); X1 = min(W, max(p[3] for p in pts) + 9, bx[2])
    sub = np.asarray(M[Y0:Y1, X0:X1]); m = sub == n
    sk = skeletonize(m)
    nb = ndi.convolve(sk.astype(np.uint8), np.ones((3, 3), np.uint8), mode="constant") - sk
    ends = np.argwhere(sk & (nb == 1))
    print(f"== net {n}: metal box ({X0},{Y0})-({X1},{Y1}), {int(m.sum())} px, {len(ends)} skeleton ends")
    for yy, xx in ends:
        X, Y = xx + X0, yy + Y0
        best = min(((abs(t["x"] - X) + abs(t["y"] - Y)), k, t) for k, t in use[n]) if use[n] else None
        win = np.asarray(M[max(0, Y - 6):Y + 7, max(0, X - 6):X + 7]); dw = np.asarray(D[max(0, Y - 6):Y + 7, max(0, X - 6):X + 7])
        oth = sorted({int(v) for v in np.unique(win) if v >= 0 and v != n}); od = sorted({int(v) for v in np.unique(dw) if v >= 0})
        d = f"{best[0]:.0f} px to {best[1]} of {best[2]['type']}({best[2]['x']},{best[2]['y']})" if best else "no device"
        print(f"   end ({X},{Y}): nearest use {d}; other metal {oth[:5]} diff {od[:5]}")
