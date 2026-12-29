import json, numpy as np, cv2, collections
nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; f = lambda n: nm.get(n, n)
lo, hi, gpD, gD, gpM, gM = (np.load(q, mmap_mode="r") for q in ("strips.npy", "strips_hi.npy", "gpieceD.npy", "gnetD.npy", "gpieceM.npy", "gnetM.npy")); ilo = np.load("strips_info.npz")["st"]; L88 = np.load("lev_88.npy", mmap_mode="r"); S88 = np.load("lev_88.npz")["st"]
def maj(z, x, y): q = np.asarray(z[y - 1:y + 2, x - 1:x + 2]).ravel(); q = q[q > 0]; return int(np.bincount(q).argmax()) if len(q) else 0
def show(L, x, y):
    if L == "M": return f"M net {f(int(gM[y, x]))} piece {maj(gpM, x, y)}"
    if L == "D": return f"D net {f(int(gD[y, x]))} piece {maj(gpD, x, y)}"
    z = maj(lo if L == "S" else hi, x, y); return f"{L} {z} area {int(ilo[z][4]) if L == 'S' else ''} net {f(int(gD[y, x]))}"
def inside(lab, x, y, r=60):
    """a point well inside the closed strip `lab` (T = 88), near (x, y)"""
    a, b = max(0, int(x) - r), max(0, int(y) - r); m = (np.asarray(lo[b:int(y) + r, a:int(x) + r]) == lab).astype(np.uint8)
    if not m.any(): return None
    d = cv2.distanceTransform(np.pad(m, 1), cv2.DIST_L2, 5)[1:-1, 1:-1]; yy, xx = np.nonzero(m); s = np.minimum(d[yy, xx], 4) * 3 - np.hypot(xx + a - x, yy + b - y) * .15; k = int(s.argmax()); return int(xx[k] + a), int(yy[k] + b)
A, J, bad = [], [], []; n = "23 Dec: long gate between two different strips (power key / output driver)"
LW = json.load(open("../out/longwin.json")); use = json.load(open("../out/use.json")); skip = {(6623.5, 782.0), (4549.5, 4663.5), (5107.0, 4665.5), (5038.5, 4665.5), (5960.0, 4670.0)}
for x, y in use:
    if (float(x), float(y)) in skip: continue
    o = min(LW, key=lambda o: abs(o["x"] - x) + abs(o["y"] - y)); v = o["w"] >= o["h"]; cx, cy = o["x"], o["y"]; P = []
    for i, s in enumerate((-1, 1)):
        q = (cx, cy + s * (o["h"] / 2 + 9)) if v else (cx + s * (o["w"] / 2 + 9), cy); lab = maj(lo, int(q[0]), int(q[1]))
        if lab != o["lab"][i]: lab = o["lab"][i]
        P.append(inside(lab, *q))
    if None in P: bad.append((x, y, P)); continue
    g = next(((int(cx) + dx, int(cy) + dy) for dx, dy in ((0, 0), (0, 3), (3, 0), (-3, 0), (0, -3), (8, 0), (0, 8)) if maj(gpM, int(cx) + dx, int(cy) + dy)), None); A.append(dict(x=cx, y=cy, type="p", orient="v" if v else "h", g=["M", *g], s=["S", *P[0]], d=["S", *P[1]], note=n)); print("key", (cx, cy), show("M", *g), "|", show("S", *P[0]), "|", show("S", *P[1]))
A.append(dict(x=2723, y=700, type="p", orient="h", g=["M", 2723, 720], s=["S", 2707, 718], d=["S", 2738, 706], note=n))
A += [dict(x=3549, y=1298, type="p", orient="v", g=["M", 3549, 1298], s=["D", 3531, 1285], d=["S", 3560, 1316], note="23 Dec: key of the display cells, left part"), dict(x=3619, y=1298, type="p", orient="v", g=["M", 3600, 1298], s=["D", 3622, 1284], d=["S", 3612, 1316], note="23 Dec: key of the display cells, right part"),
      dict(x=1529.3, y=1414.8, type="n", orient="v", g=["M", 1530, 1414], s=["V", 1540, 1404], d=["D", 1535, 1423], note="23 Dec: real gate, was missing"), dict(x=1854.8, y=1491.7, type="n", orient="v", g=["M", 1857, 1491], s=["V", 1845, 1481], d=["H", 1855, 1504], note="23 Dec: real gate, was missing"),
      dict(x=3438.5, y=1266, type="n", orient="h", g=["M", 3440, 1266], s=["V", 3430, 1230], d=["V", 3448, 1258], note="23 Dec: n, between the strips x 3431 and x 3448"), dict(x=1865, y=3793.5, type="n", orient="v", g=["M", 1865, 3793], s=["V", 1860, 3802], d=["V", 1858, 3784], note="23 Dec: n, between the strips y 3803 and y 3784"),
      dict(x=2450.5, y=6460, type="n", orient="h", g=["M", 2450, 6448], s=["D", 2435, 6450], d=["V", 2463, 6460], note="23 Dec: discharge key of word line 63"), dict(x=2396, y=2493.5, type="n", orient="h", g=["M", 2396, 2503], s=["S", 2375, 2494], d=["S", 2418, 2494], note="23 Dec: series key, was missing")]
b = "23 Dec: contact and its own strip"; m = "23 Dec: one metal line (bare metal bend)"; s_ = "23 Dec: one strip (speck / shade across it)"
def join(l1, x1, y1, l2, x2, y2, t): J.append([l1, x1, y1, l2, x2, y2, t])
join("V", 1540, 1404, "M", 1577, 1405, b); join("V", 1845, 1481, "D", 1747, 1478, s_); join("H", 1855, 1504, "M", 1851, 1516, b)
join("V", 2463, 6460, "M", 2476, 6460, b)
for k in json.load(open("../out/dfx.json"))[15:38]:
    x0, y0, w, h = k["box"]; z = collections.Counter(int(v) for v in np.asarray(lo[y0:y0 + h, x0:x0 + w]).ravel() if v > 0).most_common(1)[0][0]; p = inside(z, x0 + w / 2, y0 + h / 2, 30); c = (int(round(k["c"][1])), int(round(k["c"][2]))); print("contact", (k["x"], k["y"]), show("S", *p), "->", show("M", *c)); join("S", *p, "M", *c, b)
for q in (("D", 3301, 1330, "M", 3303, 1365, b), ("S", 3825, 1100, "M", 3820, 1053, b), ("S", 3825, 1100, "M", 3820, 1198, b), ("D", 1690, 2236, "M", 1656, 2241, b), ("S", 7371, 940, "M", 7376, 916, b), ("M", 3496, 3293, "M", 3494, 3320, m), ("D", 3950, 3397, "M", 3935, 3410, b), ("D", 4070, 3397, "M", 4072, 3410, b), ("D", 4804, 3400, "M", 4804, 3413, b),
          ("D", 1851, 4092, "D", 1714, 4092, s_), ("D", 8569, 4327, "D", 8605, 4327, s_), ("D", 8371, 1868, "D", 8395, 1869, s_), ("D", 2995, 3859, "D", 2995, 3893, s_), ("D", 7774, 6550, "D", 7774, 6591, s_), ("D", 1625, 6727, "D", 1660, 6727, s_), ("D", 6545, 1139, "D", 6546, 1170, s_), ("D", 6528, 1133, "D", 6524, 1184, s_)): join(*q)
def mp(net, x, y, r=14):      # a metal point of that net near (x, y)
    g = np.asarray(gM[y - r:y + r + 1, x - r:x + r + 1]) == net
    d = cv2.distanceTransform(np.pad(g.astype(np.uint8), 1), cv2.DIST_L2, 3)[1:-1, 1:-1]; k = np.unravel_index(int(d.argmax()), d.shape); return (int(k[1]) + x - r, int(k[0]) + y - r) if d.max() > 0 else None
for a, pa, c, pc in ((2527, (1851, 4719), 2535, (1905, 4728)), (2547, (1851, 4790), 2543, (1905, 4770)), (2607, (1848, 5412), 2603, (1905, 5400)), (2790, (1848, 5985), 2798, (1903, 5990)), (2812, (1848, 6045), 2807, (1903, 6030)), (2849, (1841, 6605), 2854, (1899, 6618)), (3144, (1841, 6680), 3140, (1899, 6660))):
    u, v = mp(a, *pa), mp(c, *pc); print("bend", a, u, c, v); join("M", *u, "M", *v, m) if u and v else bad.append((a, c))
for u, v in (((2440, 690), (2700, 718)), ((2790, 718), (3043, 690)), ((3110, 690), (3373, 720)), ((3462, 720), (3712, 690)), ((3793, 690), (4044, 725)), ((4135, 725), (4384, 690)), ((4465, 690), (4717, 725)), ((4807, 725), (5056, 690)), ((5136, 690), (5389, 725)), ((5478, 725), (5729, 690)), ((5809, 690), (6061, 725)), ((6151, 725), (6400, 690))):
    P = []
    for x, y in (u, v):
        c = [(x + dx, y + dy) for dy in range(-12, 13, 4) for dx in range(-8, 9, 4) if maj(gpM, x + dx, y + dy) and int(gM[y + dy, x + dx]) not in (int(k) for k in nm)]; P.append(min(c, key=lambda q: abs(q[0] - x) + abs(q[1] - y)) if c else None)
    print("pad", u, v, [show("M", *p) if p else None for p in P]); join("M", *P[0], "M", *P[1], "23 Dec: both drivers of one output pad (the pad metal is bare)") if all(P) else bad.append((u, v))
for p in ((3430, 1230), (3448, 1258), (1860, 3802), (1858, 3784)): print("V near", p, show("D", *p), show("H", *p))
S = dict(add_transistors=A, joins=J, cut_edges=[["cap", 4058, 702, 4, "23 Dec: false link between the contact column and the gate bar"], ["cap", 4776, 658, 4, "23 Dec: false link between the gate bar and the contact column"]], sub_cuts=[["M", 6118, 690, 6118, 806, "23 Dec: false teeth between the gate bar and the contact column"], ["M", 6119, 690, 6119, 806, "23 Dec: the same"]],
         drop_transistors=[[2723, 654.5, 3, "23 Dec: point of the long gate, entered again as a whole"], [3438.5, 1266, 3, "23 Dec: n, entered again"], [1865, 3793.5, 3, "23 Dec: n, entered again"], [6760.5, 2700.5, 3, "23 Dec: grey square between two gates"], [6545.5, 1162.5, 3, "23 Dec: speck of dirt on a strip"]],
         side_ties=[[7071.5, 5159.5, "s", "S", 7050, 5159, b], [7071, 5341.5, "s", "S", 7050, 5341, b], [7072, 5296.5, "s", "S", 7050, 5296, b]], caps=[["pt", 2305.5, 3960.5, 3, "23 Dec: window over a strip without a way out = capacitor of the line"], ["pt", 1920, 1481, 3, "23 Dec: the same"], ["pt", 1974, 1481, 3, "23 Dec: the same"], ["pt", 2024, 2075, 3, "23 Dec: the same"], ["pt", 2008.5, 5689, 3, "23 Dec: the same"]])
for a in A[-8:]: print("extra", (a["x"], a["y"]), a["type"], [(k, a[k], show(*a[k]) if a[k][0] != "V" else "") for k in "gsd"])
json.dump(S, open("../out/spec113z.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0); print(len(A), "transistors", len(J), "joins; problems", bad)
