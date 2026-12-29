"""mlink.py [T=-1.5] : metal nets joined by pixels that the statistical map (met_llr.npy) takes for metal although the extraction has none there -> out/mlink.json"""
import numpy as np, cv2, json, collections, sys
TH = float(sys.argv[1]) if len(sys.argv) > 1 else -1.5
gM, gp, R = (np.load(f, mmap_mode="r") for f in ("gcompM.npy", "gpieceM.npy", "met_llr.npy")); H, W = min(gM.shape[0], R.shape[0], gp.shape[0]), min(gM.shape[1], R.shape[1], gp.shape[1]); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}; nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; cnt = collections.Counter(t[k] for t in T for k in "gsd"); sd = collections.Counter(t[k] for t in T for k in "sd")
M = np.asarray(gM[:H, :W]).astype(np.int64); P = np.asarray(gp[:H, :W]) > 0
S = cv2.blur(np.clip(np.asarray(R[:H, :W]).astype(np.float32), -12, 6), (3, 3)); n0, lo, st0, _ = cv2.connectedComponentsWithStats((P & (M <= 0)).astype(np.uint8), connectivity=8, ltype=cv2.CV_32S); I = np.where(M > 0, M, 0); big = st0[:, 4] >= 25; big[0] = False; I[big[lo]] = -lo[big[lo]].astype(np.int64)
e = ((S >= TH) & ~P).astype(np.uint8); e = cv2.morphologyEx(e, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); n, lb, st, _ = cv2.connectedComponentsWithStats(e, connectivity=4, ltype=cv2.CV_32S); print("extra metal areas", n)
touch = collections.defaultdict(lambda: collections.defaultdict(list))
for dy, dx in ((0, 1), (0, 2), (1, 0), (2, 0), (0, -1), (0, -2), (-1, 0), (-2, 0)):
    a = lb[max(0, -dy):H - max(0, dy), max(0, -dx):W - max(0, dx)]; b = I[max(0, dy):H - max(0, -dy), max(0, dx):W - max(0, -dx)]; k = (a > 0) & (b != 0); ys, xs = np.nonzero(k); v, w = a[k], b[k]; key = v.astype(np.int64) * 10 ** 7 + (w + 10 ** 6); u, inv, c = np.unique(key, return_inverse=True, return_counts=True); sx, sy = np.bincount(inv, xs), np.bincount(inv, ys)
    for q, m, x, y in zip(u.tolist(), c.tolist(), sx.tolist(), sy.tolist()): touch[q // 10 ** 7][q % 10 ** 7 - 10 ** 6].append((m, x / m + max(0, -dx), y / m + max(0, -dy)))
out = []; name = lambda i: gid.get(i) if i > 0 else None
for v, d in touch.items():
    if st[v, 4] > 4000: continue
    z = {}
    for c, L in d.items(): m = sum(q[0] for q in L); z[c] = (m, sum(q[0] * q[1] for q in L) / m, sum(q[0] * q[2] for q in L) / m)
    z = {c: q for c, q in z.items() if q[0] >= 6}
    if len(z) < 2: continue
    o = sorted(z.items(), key=lambda q: -q[1][0])
    for i in range(len(o)):
        for j in range(i + 1, len(o)):
            (ca, a), (cb, b) = o[i], o[j]; na, nb = name(ca), name(cb)
            if na is not None and na == nb: continue
            if na is None and nb is None: continue
            X, Y, w_, h_ = (int(q) for q in st[v][:4]); m = lb[Y:Y + h_, X:X + w_] == v; out.append(dict(x=int((a[1] + b[1]) / 2), y=int((a[2] + b[2]) / 2), gap=round(float(np.hypot(a[1] - b[1], a[2] - b[2])), 1), a=na, b=nb, ca=int(ca), cb=int(cb), na=cnt.get(na, 0), nb=cnt.get(nb, 0), da=sd.get(na, 0), db=sd.get(nb, 0), px=int(st[v][4]), box=[X, Y, w_, h_], s=round(float(S[Y:Y + h_, X:X + w_][m].mean()), 1), ta=a[0], tb=b[0], pa=[round(a[1]), round(a[2])], pb=[round(b[1]), round(b[2])], face=0))
arr = lambda q: (2440 < q["x"] < 7000 and 4700 < q["y"] < 6480) or (2560 < q["x"] < 6560 and 1560 < q["y"] < 2520)
out = [q for q in out if 1170 < q["x"] < 9335 and 640 < q["y"] < 7165 and not arr(q)]; r = lambda n: nm.get(n) if n is not None else None; k = [q for q in out if not (r(q["a"]) in ("VDD", "VSS") and r(q["b"]) == r(q["a"]))]; print("pairs", len(out), "without supply-supply", len(k)); k.sort(key=lambda q: (q["y"] // 300, q["x"])); json.dump(out, open("../out/mlink_all.json", "w")); json.dump(k, open("../out/mlink.json", "w")); print(collections.Counter(min(30, int(q["gap"] // 3 * 3)) for q in k))
