"""bars.py : long contact openings (one side > 26 px) under metal: which strip lies beside them and whether an accepted link ties it to the metal above -> out/bars.json"""
import json, sys, numpy as np, cv2, collections, pickle
sys.path.insert(0, "D:/kb1013vk1-2/tools"); import strips
lo, hi, ilo, ihi, flo, fhi = strips.load_maps("."); st = ilo["st"]; gM, gD, gp = (np.load(f, mmap_mode="r") for f in ("gnetM.npy", "gnetD.npy", "gpieceM.npy")); nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; f = lambda n: nm.get(n, n)
from scipy.spatial import cKDTree
dev = cKDTree([(t["x"], t["y"]) for t in T] + [(c["x"], c["y"]) for c in nl["caps"]]); sil = np.load("full/nm.npy", mmap_mode="r"); H, W = min(gp.shape[0], lo.shape[0]), min(gp.shape[1], lo.shape[1]); out = []
mn, mx = np.minimum(st[:, 2], st[:, 3]), np.maximum(st[:, 2], st[:, 3])
for s in np.nonzero((mx > 26) & (mx < 420) & (mn >= 8) & (mn <= 24) & (st[:, 4] > .75 * mn * mx) & (ilo["L"] > 135) & (ilo["A"] < 127))[0].tolist():
    a, b, w, h, n = (int(q) for q in st[s])
    if a < 1165 or a + w >= min(W, 9335) or b < 640 or b + h >= min(H, 7170): continue
    m = np.asarray(lo[b:b + h, a:a + w]) == s; q = cv2.cvtColor(np.ascontiguousarray(sil[b:b + h, a:a + w]), cv2.COLOR_BGR2LAB)[m].astype(int); L, A, B = (float(np.median(q[:, i])) for i in range(3)); sd = float(q[:, 0].std())
    metal = np.asarray(gp[b:b + h, a:a + w])[m]
    if (metal > 0).mean() < .6 or L < 150 or B < 108: continue
    g = np.asarray(gM[b:b + h, a:a + w])[m]; g = g[g >= 0]
    if not len(g): continue
    net = int(np.bincount(g).argmax()); side = collections.Counter(); r = 11
    for x0, y0, x1, y1 in ((a, b - r, a + w, b - 2), (a, b + h + 2, a + w, b + h + r), (a - r, b, a - 2, b + h), (a + w + 2, b, a + w + r, b + h)):
        z = np.asarray(gD[max(0, y0):y1, max(0, x0):x1]).ravel(); z = z[z >= 0]
        for v, c in zip(*np.unique(z, return_counts=True)): side[int(v)] += int(c)
    side = {k: v for k, v in side.items() if v >= 25}
    d = dev.query((a + w / 2, b + h / 2))[0]
    if net in side: continue
    out.append(dict(x=a + w / 2, y=b + h / 2, w=w, h=h, L=L, A=A, B=B, sd=round(sd, 1), net=f(net), side={str(f(k)): v for k, v in side.items()}, dev=round(float(d), 1), gn=f"{f(net)}<>{','.join(str(f(k)) for k in side)}"[:30], ear=""))
out = [o for o in out if o["dev"] > 6]; print(len(out)); [print((o["x"], o["y"]), f"{o['w']}x{o['h']} L{o['L']:.0f} A{o['A']:.0f} B{o['B']:.0f} sd{o['sd']}", o["net"], o["side"], "device", o["dev"]) for o in out]; json.dump(out, open("../out/bars.json", "w"))
