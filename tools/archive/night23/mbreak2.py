"""mbreak.py : broken metal lines.  Pairs of extracted metal pieces of different nets (or without a net) that come within 6 px of each other -> out/mbreak.json (gap, facing length, colour in the gap)"""
import numpy as np, cv2, json, collections
gp = np.load("gpieceM.npy", mmap_mode="r"); gM = np.load("gcompM.npy", mmap_mode="r"); R = np.load("met_llr.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); H, W = min(gp.shape[0], gM.shape[0], R.shape[0]), min(gp.shape[1], gM.shape[1], R.shape[1])
gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}; T = json.load(open("chip_netlist.json"))["transistors"]; cnt = collections.Counter(t[k] for t in T for k in "gsd")
P, M = np.asarray(gp[:H, :W]).astype(np.int64), np.asarray(gM[:H, :W]).astype(np.int64)
# identity: component number, orphans by connected area (negative)
n, lo, st, _ = cv2.connectedComponentsWithStats(((P > 0) & (M <= 0)).astype(np.uint8), connectivity=8, ltype=cv2.CV_32S); I = np.where(M > 0, M, 0); I[lo > 0] = -lo[lo > 0].astype(np.int64)
ok = np.ones(n, bool); ok[st[:, 4] < 25] = False; I[(lo > 0) & ~ok[lo]] = 0
prs = collections.defaultdict(list)
RM = 11
for dy in range(0, RM + 1):
    for dx in range(-RM, RM + 1):
        if (dy == 0 and dx <= 0) or dx * dx + dy * dy > RM * RM: continue
        a, b = I[:H - dy, max(0, -dx):W - max(0, dx)], I[dy:, max(0, dx):W - max(0, -dx)]; k = (a != b) & (a != 0) & (b != 0); ys, xs = np.nonzero(k)
        if len(xs) > 400000: ys, xs = ys[::8], xs[::8]
        for y, x in zip(ys.tolist(), xs.tolist()):
            u, v = int(a[y, x]), int(b[y, x]); x0 = x + max(0, -dx); prs[(min(u, v), max(u, v))].append((dx * dx + dy * dy, 2 * x0 + dx, 2 * y + dy))
print("pairs", len(prs)); out = []
name = lambda i: gid.get(i) if i > 0 else None
for (u, v), L in prs.items():
    a = np.array(L); d = a[:, 0].min(); s = a[a[:, 0] <= d + 9]
    # places: clusters of the nearest points
    pts = np.unique(s[:, 1:], axis=0) / 2.0; c = pts.mean(0); spread = pts.max(0) - pts.min(0); x, y = int(round(c[0])), int(round(c[1]))
    if spread.max() > 60:                       # touch at more than one place: take the nearest cluster
        q = pts[np.abs(pts - s[s[:, 0].argmin(), 1:] / 2.0).max(1) < 14]; c = q.mean(0); spread = q.max(0) - q.min(0); x, y = int(round(c[0])), int(round(c[1]))
    box = np.s_[max(0, y - 2):y + 3, max(0, x - 2):x + 3]; g = (I[box] == 0); r = np.asarray(R[box])[g]; q = cv2.cvtColor(np.ascontiguousarray(gm[box]), cv2.COLOR_BGR2LAB)[g]
    out.append(dict(x=x, y=y, gap=round(float(d) ** .5, 1), face=int(spread.max()) + 1, a=name(u), b=name(v), ca=u, cb=v, na=cnt.get(name(u), 0) if u > 0 else 0, nb=cnt.get(name(v), 0) if v > 0 else 0, oa=int(st[-u, 4]) if u < 0 else None, ob=int(st[-v, 4]) if v < 0 else None, llr=round(float(r.mean()), 1) if len(r) else None, lab=np.median(q, 0).round().tolist() if len(q) else None, n=len(L)))
out.sort(key=lambda o: (o["gap"], -o["face"])); json.dump(out, open("../out/mbreak2.json", "w")); ins = [o for o in out if 1170 < o["x"] < 9330 and 640 < o["y"] < 7160 and not (2440 < o["x"] < 7000 and 4700 < o["y"] < 6480) and not (2560 < o["x"] < 6560 and 1560 < o["y"] < 2520)]
print("outside ROM / RAM arrays:", len(ins), "gap", collections.Counter(int(o["gap"]) for o in ins))
for o in ins[:70]: print((o["x"], o["y"]), "gap", o["gap"], "face", o["face"], "nets", o["a"], f"({o['na']})", o["b"], f"({o['nb']})", "orph", o["oa"], o["ob"], "llr", o["llr"], o["lab"])
