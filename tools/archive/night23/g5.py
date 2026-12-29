"""g5.py : small bright closed areas of the no-metal photo (window size and colour) with an "ear" on a free side that no device, capacitor or live contact uses; no condition on strips -> out/g5.json (new ones only)"""
import json, sys, numpy as np, importlib.util, collections, pickle, cv2
from scipy.spatial import cKDTree
sys.argv = ["earchk.py"]; sp = importlib.util.spec_from_file_location("earchk", "../t/earchk.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; D = pickle.load(open("egraph.pkl", "rb")); E, rem, key = np.asarray(D["E"]), np.asarray(D["removed"]), D["key"]; isM = np.array([isinstance(k, tuple) and len(k) == 3 and k[1] == "M" for k in key]); e = E[~rem]; u, v = e[:, 0].astype(int), e[:, 1].astype(int); ku = cKDTree(e[isM[u] != isM[v]][:, 3:5]); kd = cKDTree([(t["x"], t["y"]) for t in T] + [(c["x"], c["y"]) for c in nl["caps"]])
gM = np.load("gnetM.npy", mmap_mode="r"); nm = np.load("full/nm.npy", mmap_mode="r"); names = {int(k): q["name"] for k, q in nl["nets"].items() if q.get("name")}
old = {(int(o["x"]) // 4, int(o["y"]) // 4) for f in ("g4.json", "g4_old.json") for o in json.load(open("../out/" + f))}; out = []; seen = set(); cnt = collections.Counter()
for lv in (88, 96, 104, 112, 120, 128, 136):
    M = np.load(f"lev_{lv}.npy", mmap_mode="r"); p = np.load(f"lev_{lv}.npz"); st = p["st"]; mn, mx = np.minimum(st[:, 2], st[:, 3]), np.maximum(st[:, 2], st[:, 3])
    c = np.nonzero((st[:, 4] >= 12) & (st[:, 4] <= 700) & (mn >= 3) & (mn <= 11) & (mx <= 100) & (st[:, 4] >= .55 * st[:, 2] * st[:, 3]) & (p["L"] >= 122) & (p["A"] >= 109) & (p["A"] <= 136) & (p["B"] <= 131))[0]
    for s in c.tolist():
        a, b, w, h, n = (int(q) for q in st[s]); x, y = a + w / 2 - .5, b + h / 2 - .5
        if not (1165 < x < 9335 and 640 < y < 7170) or (2440 < x < 7000 and 4690 < y < 6480) or (2560 < x < 6560 and 1560 < y < 2520): continue
        if kd.query((x, y))[0] < max(4.5, .3 * max(w, h)) or ku.query((x, y))[0] < 4.5: continue
        q = (int(x) // 4, int(y) // 4)
        if any((q[0] + i, q[1] + j) in seen for i in (-1, 0, 1) for j in (-1, 0, 1)): continue
        mk = np.asarray(M[b:b + h, a:a + w]) == s; L = cv2.cvtColor(np.ascontiguousarray(nm[b:b + h, a:a + w]), cv2.COLOR_BGR2LAB)[mk]; l75 = float(np.percentile(L[:, 0], 75))
        if l75 < 150: continue
        best = [0, None]
        for ax, fr in (("ud", (1, 0)), ("lr", (0, 1))):
            z = [0, 0]; cx, cy = int(round(x)), int(round(y))
            for k in m.LV:
                vv = np.asarray(m.M[k][cy - 1:cy + 2, cx - 1:cx + 2]).ravel(); vv = vv[vv > 0]; own = int(np.bincount(vv).argmax()) if len(vv) else -1
                for i, sg in enumerate((-1, 1)):
                    if not z[i]: z[i] = m.ear(k, cx, cy, fr[0] * sg, fr[1] * sg, own, 0)[0]
            if sum(t > 0 for t in z) > best[0]: best = [sum(t > 0 for t in z), ax]
        if best[0] == 0: continue
        seen.add(q); isold = any((q[0] + i, q[1] + j) in old for i in (-1, 0, 1) for j in (-1, 0, 1)); cnt[(best[0], isold)] += 1
        gn = np.asarray(gM[b:b + h, a:a + w])[mk]; gn = gn[gn >= 0]; g = int(np.bincount(gn).argmax()) if len(gn) else None
        # contrast: the frame around a real opening is much darker than its inside
        x0, y0 = max(0, a - 5), max(0, b - 5); R = cv2.cvtColor(np.ascontiguousarray(nm[y0:b + h + 5, x0:a + w + 5]), cv2.COLOR_BGR2LAB)[..., 0].astype(int); mm = np.ones(R.shape, bool); mm[b - y0 - 1:b - y0 + h + 1, a - x0 - 1:a - x0 + w + 1] = False; dk = float(np.percentile(R[mm], 30))
        out.append(dict(x=x, y=y, w=w, h=h, px=n, lev=lv, L=round(l75), A=round(float(np.median(L[:, 1]))), B=round(float(np.median(L[:, 2]))), ear=best[0], ax=best[1], g=g, gn=names.get(g, g), old=isold, dark=round(dk)))
print(len(out), cnt); new = [o for o in out if not o["old"]]; new.sort(key=lambda o: (-o["ear"], o["dark"] > 75, o["y"] // 250, o["x"]))
for i, o in enumerate(new): o["i"] = i
json.dump(new, open("../out/g5.json", "w")); print(len(new), "dark frame", sum(o["dark"] <= 75 for o in new), [(o["x"], o["y"], o["L"], o["dark"], o["ear"]) for o in new if abs(o["x"] - 1529.6) < 4 and abs(o["y"] - 1415) < 4])
