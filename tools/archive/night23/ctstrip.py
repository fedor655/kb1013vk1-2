"""ctstrip.py [gap=7.5] : every contact square under metal against every closed strip that touches its dark frame: different nets = a lost link (or a false one) -> out/ctstrip.json"""
import json, sys, numpy as np, collections, cv2
G = float(sys.argv[1]) if len(sys.argv) > 1 else 7.5
nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; f = lambda n: nm.get(n, n); cnt = collections.Counter(t[k] for t in T for k in "gsd")
A = json.load(open("../out/allct.json")); gD = np.load("gnetD.npy", mmap_mode="r"); H, W = gD.shape; LV = (88, 104, 120); M = {k: np.load(f"lev_{k}.npy", mmap_mode="r") for k in LV}; ST = {k: np.load(f"lev_{k}.npz")["st"] for k in LV}
from scipy.spatial import cKDTree
dev = cKDTree([(t["x"], t["y"]) for t in T]); rows = []; stripnet = {}
def net_of(k, z):
    if (k, z) not in stripnet:
        a, b, w, h, n = (int(q) for q in ST[k][z]); m = np.asarray(M[k][b:b + h, a:a + w]) == z; g = np.asarray(gD[b:b + h, a:a + w]); m = m[:g.shape[0], :g.shape[1]]; q = g[m]; q = q[q >= 0]; u, c = np.unique(q, return_counts=True); stripnet[(k, z)] = {int(i): int(j) for i, j in zip(u, c) if j >= max(6, .02 * n)}
    return stripnet[(k, z)]
for o in A:
    if o["metal"] is None: continue
    x, y, w, h = o["x"], o["y"], o["w"], o["h"]; R = int(max(w, h) / 2 + G + 2); x0, y0 = int(x) - R, int(y) - R
    if x0 < 0 or y0 < 0 or x0 + 2 * R >= W or y0 + 2 * R >= H: continue
    yy, xx = np.mgrid[y0:y0 + 2 * R + 1, x0:x0 + 2 * R + 1]; d = np.maximum(np.maximum(np.abs(xx - x) - w / 2, np.abs(yy - y) - h / 2), 0); found = {}
    for k in LV:
        q = np.asarray(M[k][y0:y0 + 2 * R + 1, x0:x0 + 2 * R + 1])
        for z in np.unique(q[(q > 0) & (d > 1) & (d <= G)]).tolist():
            n = int(ST[k][z][4]); dd = float(d[q == z].min())
            if n > 30000 or n < 26 or dd < 1: continue
            if k > 88:                      # only where the lower level leaks into a big area
                p = np.asarray(M[88][y0:y0 + 2 * R + 1, x0:x0 + 2 * R + 1])[(q == z)]; p = p[p > 0]
                if len(p) and int(ST[88][int(np.bincount(p).argmax())][4]) <= 30000: continue
            m = (q == z) & (d <= G); 
            if m.sum() < 8: continue
            found[(k, z)] = (dd, int(m.sum()), n)
    for (k, z), (dd, px, n) in found.items():
        nets = net_of(k, z)
        if o["metal"] in nets: continue
        a = [int(q) for q in ST[k][z]]; rows.append(dict(x=x, y=y, w=w, h=h, metal=str(f(o["metal"])), mcnt=cnt.get(o["metal"], 0), linked=o["linked"], lev=k, lab=z, gap=round(dd, 1), px=px, area=n, box=a[:4], nets={str(f(i)): [j, cnt.get(i, 0)] for i, j in nets.items()}, dev=round(float(dev.query((x, y))[0]), 1)))
rows.sort(key=lambda r: (r["gap"] > 5.6, r["y"] // 200, r["x"])); json.dump(rows, open("../out/ctstrip.json", "w")); print(len(rows), "gap<=5.6:", sum(r["gap"] <= 5.6 for r in rows))
for r in rows:
    if r["gap"] <= 5.6: print((r["x"], r["y"]), f"{r['w']}x{r['h']}", "metal", r["metal"], f"({r['mcnt']})", "linked", r["linked"], "| strip", r["box"], r["area"], "gap", r["gap"], "nets", r["nets"], "dev", r["dev"])
