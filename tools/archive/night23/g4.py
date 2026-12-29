"""g4.py : window-like closed areas (any of 7 brightness levels) with metal above that no device, capacitor or live contact link uses; strips are searched along the whole of the four edges -> out/g4.json"""
import json, numpy as np, collections, sys, pickle, cv2
sys.path.insert(0, "D:/kb1013vk1-2/tools"); import strips
from scipy.spatial import cKDTree
lo, hi, ilo, ihi, flo, fhi = strips.load_maps("."); nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; D = pickle.load(open("egraph.pkl", "rb")); E, rem, key = np.asarray(D["E"]), np.asarray(D["removed"]), D["key"]
isM = np.array([isinstance(k, tuple) and len(k) == 3 and k[1] == "M" for k in key]); e = E[~rem]; u, v = e[:, 0].astype(int), e[:, 1].astype(int); ku = cKDTree(e[isM[u] != isM[v]][:, 3:5]); kd = cKDTree([(t["x"], t["y"]) for t in T] + [(c["x"], c["y"]) for c in nl["caps"]])
gM, gD, gp = (np.load(f, mmap_mode="r") for f in ("gnetM.npy", "gnetD.npy", "gpieceM.npy")); nm = np.load("full/nm.npy", mmap_mode="r"); H, W = min(gp.shape[0], lo.shape[0]), min(gp.shape[1], lo.shape[1]); names = {int(k): q["name"] for k, q in nl["nets"].items() if q.get("name")}
def strip_near(xs, ys, dx, dy, me):              # the strip an edge faces: votes of the edge pixels
    vt = collections.Counter()
    for x, y in zip(xs, ys):
        for k in range(2, 11):
            a, b = x + dx * k, y + dy * k
            if not (0 <= a < W and 0 <= b < H): break
            z = int(lo[b, a])
            if z == 0 or z == me: continue
            if not flo[z]: vt[("L", z)] += 1; break
            z2 = int(hi[b, a])
            if z2 > 0 and not fhi[z2]: vt[("H", z2)] += 1; break
            if z2 > 0: break
    return vt.most_common(1)[0] if vt else None
MF = float(sys.argv[1]) if len(sys.argv) > 1 else .5
out = []; seen = set()
for lv in (88, 96, 104, 112, 120, 128):
    M = np.load(f"lev_{lv}.npy", mmap_mode="r"); p = np.load(f"lev_{lv}.npz"); st = p["st"]; mn, mx = np.minimum(st[:, 2], st[:, 3]), np.maximum(st[:, 2], st[:, 3])
    c = np.nonzero((st[:, 4] >= 12) & (st[:, 4] <= 900) & (mn >= 3) & (mn <= 13) & (mx <= 130) & (st[:, 4] >= .5 * st[:, 2] * st[:, 3]) & (p["L"] >= 122) & (p["A"] >= 109) & (p["A"] <= 135) & (p["B"] <= 130))[0]
    for s in c.tolist():
        a, b, w, h, n = (int(q) for q in st[s]); x, y = a + w / 2 - .5, b + h / 2 - .5
        if not (1165 < x < 9335 and 640 < y < 7170) or (2440 < x < 7000 and 4690 < y < 6480) or (2560 < x < 6560 and 1560 < y < 2520): continue
        if kd.query((x, y))[0] < max(4.5, .3 * max(w, h)) or a + w >= W - 12 or b + h >= H - 12: continue
        if ku.query((x, y))[0] < 4.5: continue
        q = (int(x) // 5, int(y) // 5)
        if any((q[0] + i, q[1] + j) in seen for i in (-1, 0, 1) for j in (-1, 0, 1)): continue
        m = np.asarray(M[b:b + h, a:a + w]) == s; g = np.asarray(gp[b:b + h, a:a + w])[m]
        mf = float((g > 0).mean())
        if mf < MF: continue
        L = cv2.cvtColor(np.ascontiguousarray(nm[b:b + h, a:a + w]), cv2.COLOR_BGR2LAB)[m]
        if float(np.percentile(L[:, 0], 75)) < 148: continue
        me = int(lo[int(y), int(x)]); me = me if me > 0 and int(ilo["st"][me][4]) < 1500 else -9
        sd = dict(u=strip_near(range(a, a + w), [b] * w, 0, -1, me), d=strip_near(range(a, a + w), [b + h - 1] * w, 0, 1, me), l=strip_near([a] * h, range(b, b + h), -1, 0, me), r=strip_near([a + w - 1] * h, range(b, b + h), 1, 0, me))
        ok = lambda z: z is not None and z[1] >= 2
        ax = [k for k in ("ud", "lr") if ok(sd[k[0]]) and ok(sd[k[1]]) and sd[k[0]][0] != sd[k[1]][0]]
        if not ax: continue
        gn = np.asarray(gM[b:b + h, a:a + w])[m]; gn = gn[gn >= 0]; g = int(np.bincount(gn).argmax()) if len(gn) else None; seen.add(q)
        out.append(dict(x=x, y=y, w=w, h=h, px=n, mf=round(mf, 2), lev=lv, L=round(float(np.percentile(L[:, 0], 75))), A=round(float(np.median(L[:, 1]))), B=round(float(np.median(L[:, 2]))), ax=ax, g=g, gn=names.get(g, g), sides={k: [z[0][0], z[0][1], z[1]] if z else None for k, z in sd.items()}))
out.sort(key=lambda o: (o["y"] // 250, o["x"])); json.dump(out, open("../out/g4.json", "w")); print("candidates", len(out)); print(collections.Counter(int(o["y"] // 500 * 500) for o in out))
