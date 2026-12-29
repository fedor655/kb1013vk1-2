"""winprop.py : size and colour of the closed bright square under every device and every linked contact -> out/winprop.json"""
import json, numpy as np, cv2, pickle, collections
nl = json.load(open("chip_netlist.json")); T = [t for t in nl["transistors"] if t["tile"] not in ("ROM", "RAM", "IR", "CINV", "TREE") and not (2440 < t["x"] < 7000 and 4690 < t["y"] < 6480)]
LV = (88, 104, 120); M = {k: np.load(f"lev_{k}.npy", mmap_mode="r") for k in LV}; P = {k: dict(np.load(f"lev_{k}.npz")) for k in LV}; nm = np.load("full/nm.npy", mmap_mode="r")
def prop(x, y):
    xi, yi = int(round(x)), int(round(y)); r = {}
    for k in LV:
        q = np.asarray(M[k][yi - 1:yi + 2, xi - 1:xi + 2]).ravel(); c = np.bincount(q[q > 0]) if (q > 0).any() else None
        if c is None: r[k] = None; continue
        v = int(c.argmax()); a, b, w, h, ar = (int(z) for z in P[k]["st"][v]); r[k] = (w, h, ar, v)
    k = next((k for k in LV if r[k] and r[k][2] < 4000), None)
    if k is None: return dict(r={str(k): r[k] for k in LV}, L=0, A=0, B=0, w=0, h=0, ar=0)
    v = r[k][3]; a, b, w, h, ar = (int(z) for z in P[k]["st"][v]); m = np.asarray(M[k][b:b + h, a:a + w]) == v; q = cv2.cvtColor(np.ascontiguousarray(nm[b:b + h, a:a + w]), cv2.COLOR_BGR2LAB)[m].astype(int); s = q[q[:, 0] >= np.percentile(q[:, 0], 40)]
    return dict(w=w, h=h, ar=ar, L=int(np.median(s[:, 0])), A=int(np.median(s[:, 1])), B=int(np.median(s[:, 2])), lev=k, sd=round(float(q[:, 0].std()), 1), c=[a + w / 2 - .5, b + h / 2 - .5])
out = [dict(id=t["id"], x=t["x"], y=t["y"], type=t["type"], g=t["g"], s=t["s"], d=t["d"], o=t["orient"], tile=t["tile"], **prop(t["x"], t["y"])) for t in T]
json.dump(out, open("../out/winprop.json", "w"))
a = np.array([[o["w"], o["h"], o["ar"], o["L"], o["A"], o["B"]] for o in out]); mn, mx = np.minimum(a[:, 0], a[:, 1]), np.maximum(a[:, 0], a[:, 1])
print(len(out)); print("short side", np.bincount(np.minimum(mn, 30))); print("long side", np.histogram(mx, bins=[0, 4, 6, 7, 8, 9, 10, 11, 12, 14, 16, 20, 30, 50, 100, 1000])[0]); print("L", np.histogram(a[:, 3], bins=range(80, 230, 10))); print("A", np.percentile(a[:, 4], [1, 5, 25, 50, 75, 95, 99])); print("B", np.percentile(a[:, 5], [1, 5, 25, 50, 75, 95, 99]))
