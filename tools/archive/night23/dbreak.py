"""dbreak.py : broken diffusion strips.  Pairs of closed bright areas (no field, no window, no contact square) of different nets whose ends face each other across a dark line of <= 8 px -> out/dbreak.json"""
import sys, json, numpy as np, cv2, collections
sys.path.insert(0, "D:/kb1013vk1-2/tools"); import strips
lo, hi, ilo, ihi, flo, fhi = strips.load_maps("."); H, W = lo.shape; st = ilo["st"]; gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}; gD = np.load("gcompD.npy", mmap_mode="r"); T = json.load(open("chip_netlist.json"))["transistors"]; cnt = collections.Counter(t[k] for t in T for k in "gsd")
wins = []
for t in json.load(open("tiles/tiles.json"))["tiles"]:
    c = t["core"]
    for w in json.load(open(f"tiles/{t['id']}/netlist.json"))["windows"]:
        X, Y = w["cx"] + t["ox"], w["cy"] + t["oy"]
        if c[0] <= X < c[2] and c[1] <= Y < c[3]: wins.append((X, Y))
wins += [(t["x"], t["y"]) for t in T]; isw = np.zeros(len(st), bool)
for x, y in wins:
    v = int(lo[min(H - 1, int(round(y))), min(W - 1, int(round(x)))])
    if v > 0 and st[v, 4] < 4000: isw[v] = True
ok = ~flo & ~isw & (st[:, 4] >= 25) & (st[:, 4] < 200000) & (ilo["A"] <= 130); ok[0] = False
# net of every area
per = collections.defaultdict(collections.Counter); h, w_ = min(H, gD.shape[0]), min(W, gD.shape[1])
for y in range(0, h, 256):
    a = np.asarray(lo[y:min(h, y + 256), :w_]).astype(np.int64); b = np.asarray(gD[y:min(h, y + 256), :w_]).astype(np.int64); m = ok[a] & (b > 0); u, c = np.unique(a[m] * 40000000 + b[m], return_counts=True)
    for q, n in zip(u.tolist(), c.tolist()): per[q // 40000000][gid.get(q % 40000000)] += n
net = {k: max(((n, v) for n, v in c.items() if n is not None), key=lambda q: q[1], default=(None, 0))[0] for k, c in per.items()}
L = np.where(ok[np.asarray(lo)], np.asarray(lo), 0).astype(np.int32); RM = 9; prs = collections.defaultdict(list)
for dy in range(0, RM + 1):
    for dx in range(-RM, RM + 1):
        if (dy == 0 and dx <= 0) or dx * dx + dy * dy > RM * RM or (dx and dy and abs(abs(dx) - abs(dy)) > 9): continue
        if dx and dy: continue                        # straight across only
        a, b = L[:H - dy, max(0, -dx):W - max(0, dx)], L[dy:, max(0, dx):W - max(0, -dx)]; k = (a != b) & (a > 0) & (b > 0); ys, xs = np.nonzero(k); x0 = max(0, -dx)
        for y, x in zip(ys.tolist(), xs.tolist()):
            u, v = int(a[y, x]), int(b[y, x]); prs[(min(u, v), max(u, v), "v" if dy else "h")].append((dx + dy, 2 * (x + x0) + dx, 2 * y + dy))
out = []
for (u, v, ax), P in prs.items():
    a = np.array(P); d = a[:, 0].min(); s = a[a[:, 0] <= d + 2]; n = len(np.unique(s[:, 1] if ax == "v" else s[:, 2])); c = s[:, 1:].mean(0) / 2; na, nb = net.get(u), net.get(v)
    if na is not None and na == nb: continue
    wa = st[u][2] if ax == "v" else st[u][3]; wb = st[v][2] if ax == "v" else st[v][3]
    out.append(dict(x=round(float(c[0]), 1), y=round(float(c[1]), 1), gap=int(d), face=n, ax=ax, a=na, b=nb, na=cnt.get(na, 0), nb=cnt.get(nb, 0), sa=u, sb=v, ba=st[u].tolist(), bb=st[v].tolist(), Ba=round(float(ilo["B"][u])), Bb=round(float(ilo["B"][v]))))
arr = lambda q: (2440 < q["x"] < 7000 and 4700 < q["y"] < 6480) or (2560 < q["x"] < 6560 and 1560 < q["y"] < 2520)
ins = [q for q in out if 1170 < q["x"] < 9330 and 640 < q["y"] < 7160 and not arr(q)]; print(len(out), len(ins), collections.Counter(q["gap"] for q in ins)); json.dump(ins, open("../out/dbreak.json", "w"))
print("both with a net:", sum(q["a"] is not None and q["b"] is not None for q in ins)); 
for q in sorted(ins, key=lambda q: (q["gap"], -q["face"]))[:50]: print((q["x"], q["y"]), "gap", q["gap"], "face", q["face"], q["ax"], "nets", q["a"], f"({q['na']})", q["b"], f"({q['nb']})", "B", q["Ba"], q["Bb"], "sizes", q["ba"][2:], q["bb"][2:])
