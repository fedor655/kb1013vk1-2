"""g3.py : gate windows without a device, relaxed search: every small bright closed area with strips on two opposite sides that no device, capacitor or linked contact uses -> out/g3.json"""
import json, numpy as np, collections, sys, importlib.util, pickle, cv2
sys.argv = ["devchk.py"]; sp = importlib.util.spec_from_file_location("devchk", "../t/devchk.py"); d = importlib.util.module_from_spec(sp); sp.loader.exec_module(d)
from scipy.spatial import cKDTree
nl = json.load(open("chip_netlist.json")); known = cKDTree([(t["x"], t["y"]) for t in nl["transistors"]] + [(c["x"], c["y"]) for c in nl["caps"]]); A = json.load(open("../out/allct.json")); kc = cKDTree([(o["x"], o["y"]) for o in A if o["linked"]]); nm = np.load("full/nm.npy", mmap_mode="r"); out = []; seen = set(); gm = d.gM
for k in (88, 104, 120):
    p = d.P[k]; st = p["st"]; c = np.nonzero((st[:, 4] >= 14) & (st[:, 4] <= 330) & (st[:, 2] >= 3) & (st[:, 3] >= 3) & (np.minimum(st[:, 2], st[:, 3]) <= 11) & (np.maximum(st[:, 2], st[:, 3]) <= 60) & (p["L"] >= 125) & (p["A"] >= 111) & (p["A"] <= 129) & (p["B"] <= 127))[0]
    for s in c.tolist():
        a, b, w, h, n = (int(q) for q in st[s]); x, y = a + w / 2 - .5, b + h / 2 - .5
        if not (1165 < x < 9335 and 640 < y < 7170) or (2440 < x < 7000 and 4690 < y < 6480) or (2560 < x < 6560 and 1560 < y < 2520): continue
        if known.query((x, y))[0] < 5.5 or kc.query((x, y))[0] < 5: continue
        if n < .55 * w * h: continue
        q = (int(x) // 5, int(y) // 5)
        if any((q[0] + i, q[1] + j) in seen for i in (-1, 0, 1) for j in (-1, 0, 1)): continue
        m = np.asarray(d.M[k][b:b + h, a:a + w]) == s; L = cv2.cvtColor(np.ascontiguousarray(nm[b:b + h, a:a + w]), cv2.COLOR_BGR2LAB)[m]; Lm = float(np.percentile(L[:, 0], 75))
        if Lm < 150: continue
        wi = dict(x=x, y=y, x0=a, y0=b, x1=a + w, y1=b + h, type="g?", c={kk: (s if kk == k else -1) for kk in d.LV})
        for kk in d.LV:
            v = np.asarray(d.M[kk][int(y) - 1:int(y) + 2, int(x) - 1:int(x) + 2]).ravel(); v = v[v > 0]
            if len(v): z = int(np.bincount(v).argmax()); wi["c"][kk] = z if d.P[kk]["st"][z, 4] < 4000 else -1
        sd = {q_: d.side(wi, dx, dy) for q_, (dx, dy) in dict(u=(0, -1), d=(0, 1), l=(-1, 0), r=(1, 0)).items()}
        def good(z): return z is not None and (z["c"] == "S" and z["area"] >= 26 or z["c"] == "C")
        ax = [q_ for q_ in ("ud", "lr") if good(sd[q_[0]]) and good(sd[q_[1]]) and (sd[q_[0]]["c"], sd[q_[0]]["v"]) != (sd[q_[1]]["c"], sd[q_[1]]["v"])]
        if not ax: continue
        mm = np.asarray(gm[int(y) - 2:int(y) + 3, int(x) - 2:int(x) + 3]).ravel(); mm = mm[mm > 0]; g = d.gid.get(int(np.bincount(mm).argmax())) if len(mm) else None
        seen.add(q); out.append(dict(x=x, y=y, w=w, h=h, px=n, lev=k, L=Lm, A=float(np.median(L[:, 1])), B=float(np.median(L[:, 2])), ax=ax, g=g, metal=len(mm), sides={q_: (dict(c=v["c"], net=v["net"], k=v["k"], v=v["v"], area=v["area"]) if v else None) for q_, v in sd.items()}, o=ax[0]))
print("candidates", len(out), "with metal above", sum(o["metal"] >= 12 for o in out)); out.sort(key=lambda o: (o["y"] // 250, o["x"])); json.dump(out, open("../out/g3.json", "w"))
m = [o for o in out if o["metal"] >= 12]; json.dump(m, open("../out/g3m.json", "w"))
for o in m[:10]: print((o["x"], o["y"]), f"{o['w']}x{o['h']}", o["L"], o["A"], o["B"], o["ax"], "g", o["g"], {k: (v["c"], v["net"], v["area"]) for k, v in o["sides"].items() if v})
