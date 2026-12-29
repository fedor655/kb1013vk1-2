"""padscan.py <work> [out.json] : contact pads whose cut was not found. A compact non-dark area fully
enclosed by a dark ring (the diffusion edge + the cut step), squarish, >= 7 px across, covered by metal in
the metal photo, not overlapping a detected window. Prints counts per tile; writes the candidates."""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
work = sys.argv[1]; outp = sys.argv[2] if len(sys.argv) > 2 else os.path.join(work, "padscan.json")
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
res = []
for t in tiles:
    td = os.path.join(work, "tiles", t["id"]); nl = json.load(open(os.path.join(td, "netlist.json")))
    P = nl["params"]; ox, oy = t["ox"], t["oy"]; c = t["core"]
    nm = cv2.imread(os.path.join(td, "nm.png")); mt = cv2.imread(os.path.join(td, "m.png"))
    lab = cv2.cvtColor(cv2.GaussianBlur(nm, (3, 3), 0.8), cv2.COLOR_BGR2LAB).astype(np.float32)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    Lm = cv2.cvtColor(cv2.GaussianBlur(mt, (3, 3), 0.8), cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
    dark = L < P["dark_L"]
    win = np.zeros(L.shape, bool)
    for w in nl["windows"]:
        win[max(0, w["y0"] - 1):w["y1"] + 1, max(0, w["x0"] - 1):w["x1"] + 1] = True
    lb, n = ndi.label(~dark)
    objs = ndi.find_objects(lb)
    ar = ndi.sum(np.ones(L.shape), lb, np.arange(1, n + 1))
    k5 = np.ones((5, 5), np.uint8)
    cnt = 0
    for i, sl in enumerate(objs, start=1):
        a = ar[i - 1]
        if a < 30 or a > 200 or sl is None: continue
        h, w_ = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        th, ln = min(h, w_), max(h, w_)
        if th < 7 or ln > 1.6 * th or a < 0.55 * h * w_: continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        gx, gy = (x0 + x1 - 1) / 2 + ox, (y0 + y1 - 1) / 2 + oy
        if not (c[0] <= gx < c[2] and c[1] <= gy < c[3]): continue
        m = lb[sl] == i
        if win[sl][m].mean() > 0.2: continue
        Y0, Y1, X0, X1 = max(0, y0 - 3), min(L.shape[0], y1 + 3), max(0, x0 - 3), min(L.shape[1], x1 + 3)
        comp = (lb[Y0:Y1, X0:X1] == i).astype(np.uint8)
        ring = cv2.dilate(comp, k5).astype(bool) & ~comp.astype(bool)
        frac = float(dark[Y0:Y1, X0:X1][ring].mean())
        if frac < 0.95: continue
        lm = float(Lm[sl][m].mean())
        # ring thickness: dark pixels around within 6 px
        Y0, Y1, X0, X1 = max(0, y0 - 6), min(L.shape[0], y1 + 6), max(0, x0 - 6), min(L.shape[1], x1 + 6)
        comp = (lb[Y0:Y1, X0:X1] == i).astype(np.uint8)
        r6 = cv2.dilate(comp, np.ones((9, 9), np.uint8)).astype(bool) & ~comp.astype(bool)
        frac6 = float(dark[Y0:Y1, X0:X1][r6].mean())
        res.append(dict(tile=t["id"], x=round(gx, 1), y=round(gy, 1), w=w_, h=h, area=int(a), ring=round(frac, 2),
                        ring6=round(frac6, 2), Lm=round(lm, 1), L=round(float(L[sl][m].mean()), 1),
                        A=round(float(A[sl][m].mean()), 1), B=round(float(B[sl][m].mean()), 1)))
        cnt += 1
json.dump(res, open(outp, "w"), indent=0)
import collections
print("candidates", len(res))
print("by Lm:", collections.Counter(int(r["Lm"] // 20 * 20) for r in res))
print("by ring6:", collections.Counter(round(r["ring6"], 1) for r in res))
print("by tile (top):", collections.Counter(r["tile"] for r in res).most_common(15))
