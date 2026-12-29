"""longwin.py : long thin-oxide windows (>= 24 px) and every window entered as a capacitor: do the closed areas on its two long sides differ (transistor) or are they one area (capacitor)? -> out/longwin.json"""
import json, sys, numpy as np, cv2, collections
from scipy.spatial import cKDTree
nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; C = nl["caps"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; f = lambda n: nm.get(n, n)
LV = (88, 96, 104, 112, 120, 128); M = {k: np.load(f"lev_{k}.npy", mmap_mode="r") for k in LV}; P = {k: dict(np.load(f"lev_{k}.npz")) for k in LV}; gM = np.load("gnetM.npy", mmap_mode="r"); gp = np.load("gpieceM.npy", mmap_mode="r"); H, W = gM.shape
def sides(a, b, w, h, me):
    """labels met first beyond the long sides (T = 88), with the number of rays"""
    r = {}
    for s, pts, d in ((("u", [(x, b - 1) for x in range(a + 2, a + w - 2)], (0, -1)), ("d", [(x, b + h) for x in range(a + 2, a + w - 2)], (0, 1))) if w >= h else (("l", [(a - 1, y) for y in range(b + 2, b + h - 2)], (-1, 0)), ("r", [(a + w, y) for y in range(b + 2, b + h - 2)], (1, 0)))):
        v = collections.Counter()
        for x, y in pts[::2]:
            for k in range(1, 12):
                xx, yy = x + d[0] * k, y + d[1] * k
                if not (0 <= xx < W and 0 <= yy < H): break
                z = int(M[88][yy, xx])
                if z and z != me: v[z] += 1; break
        r[s] = v.most_common(2)
    return r
W_ = []; seen = set(); kd = cKDTree([(t["x"], t["y"]) for t in T])
for k in LV:
    st = P[k]["st"]; mn, mx = np.minimum(st[:, 2], st[:, 3]), np.maximum(st[:, 2], st[:, 3])
    for s in np.nonzero((mx >= 24) & (mx <= 420) & (mn >= 3) & (mn <= 11) & (st[:, 4] > .55 * mn * mx) & (P[k]["L"] > 150) & (P[k]["A"] < 128) & (P[k]["B"] < 128))[0].tolist():
        a, b, w, h, n = (int(q) for q in st[s]); x, y = a + w / 2 - .5, b + h / 2 - .5
        if not (1165 < x < 9335 and 640 < y < 7170) or (2440 < x < 7000 and 4690 < y < 6480) or (2560 < x < 6560 and 1560 < y < 2520): continue
        q = (int(x) // 8, int(y) // 8)
        if any((q[0] + i, q[1] + j) in seen for i in (-1, 0, 1) for j in (-1, 0, 1)): continue
        m = np.asarray(M[k][b:b + h, a:a + w]) == s; mt = np.asarray(gp[b:b + h, a:a + w])[m]
        if (mt > 0).mean() < .5: continue
        in_ = any(a - 3 <= t["x"] <= a + w + 3 and b - 3 <= t["y"] <= b + h + 3 for t in (T[i] for i in kd.query_ball_point((x, y), max(w, h) / 2 + 5)))
        if in_: continue
        seen.add(q); g = np.asarray(gM[b:b + h, a:a + w])[m]; g = g[g >= 0]; W_.append(dict(x=x, y=y, w=w, h=h, lev=k, g=int(np.bincount(g).argmax()) if len(g) else None, sd=sides(a, b, w, h, int(M[88][int(y), int(x)]))))
out = []
for o in W_:
    s = list(o["sd"].values()); A, B = (s[0][0] if s[0] else (0, 0)), (s[1][0] if s[1] else (0, 0)); o["areas"] = [int(P[88]["st"][A[0]][4]) if A[0] else 0, int(P[88]["st"][B[0]][4]) if B[0] else 0]; o["kind"] = "one side" if not A[0] or not B[0] else "SAME" if A[0] == B[0] else "SPLIT"; o["lab"] = [int(A[0]), int(B[0])]; o["gn"] = str(f(o["g"])); out.append(o)
print(len(out), collections.Counter(o["kind"] for o in out)); [print(o["kind"], (o["x"], o["y"]), f"{o['w']}x{o['h']}", "metal", o["gn"], "areas", o["areas"]) for o in sorted(out, key=lambda o: (o["kind"], o["y"]))]
print("capacitors:"); 
for c in C:
    x, y = int(round(c["x"])), int(round(c["y"])); v = None
    for k in LV:
        q = np.asarray(M[k][y - 1:y + 2, x - 1:x + 2]).ravel(); q = q[q > 0]
        if len(q):
            z = int(np.bincount(q).argmax()); a, b, w, h, n = (int(t) for t in P[k]["st"][z])
            if n < 6000 and min(w, h) < 14: v = (a, b, w, h); break
    if not v: print("  ?", (c["x"], c["y"])); continue
    a, b, w, h = v; r = {}; 
    big = w >= h; R = sides(a, b, w, h, int(M[88][y, x])) if max(w, h) >= 10 else None
    if R is None:            # tiny window: look along both axes
        def ray(dx, dy):
            for k in range(1, 16):
                z = int(M[88][y + dy * k, x + dx * k]); 
                if z and not (a <= x + dx * k < a + w and b <= y + dy * k < b + h): return z
            return 0
        lr, ud = (ray(-1, 0), ray(1, 0)), (ray(0, -1), ray(0, 1)); print("  tiny", (c["x"], c["y"]), f"{w}x{h}", "g", f(c["g"]), "to", f(c["to"]), "left/right", "same" if lr[0] == lr[1] else "differ", "up/down", "same" if ud[0] == ud[1] else "differ"); continue
    s = list(R.values()); A, B = (s[0][0][0] if s[0] else 0), (s[1][0][0] if s[1] else 0); print("  long", (c["x"], c["y"]), f"{w}x{h}", "g", f(c["g"]), "to", f(c["to"]), "SAME" if A == B else "SPLIT", [int(P[88]["st"][q][4]) if q else 0 for q in (A, B)])
json.dump(out, open("../out/longwin.json", "w"))
