"""touch.py M|D [maxgap=3] [minlen=4] : pairs of pieces of different nets that touch or face each other across <= maxgap px over >= minlen px -> out/touchM.json"""
import sys, json, numpy as np, collections
L = sys.argv[1]; G = int(sys.argv[2]) if len(sys.argv) > 2 else 3; ML = int(sys.argv[3]) if len(sys.argv) > 3 else 4
g = np.load(f"gcomp{L}.npy", mmap_mode="r"); p = np.load(f"gpiece{L}.npy", mmap_mode="r"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}; nl = json.load(open("chip_netlist.json")); nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; T = nl["transistors"]; cnt = collections.Counter(t[k] for t in T for k in "gsd")
H, W = min(g.shape[0], p.shape[0]), min(g.shape[1], p.shape[1]); acc = collections.defaultdict(lambda: [0, 0, 0, 99]); B = 1024
for y0 in range(0, H, B):
    y1 = min(H, y0 + B + G + 1); c = np.asarray(g[y0:y1, :W]).astype(np.int64); q = np.asarray(p[y0:y1, :W]).astype(np.int64); u = np.where(c > 0, c, np.where(q > 0, -q, 0))
    for ax in (0, 1):
        for d in range(1, G + 1):
            a, b = (u[:-d], u[d:]) if ax == 0 else (u[:, :-d], u[:, d:]); m = (a != 0) & (b != 0) & (a != b)
            if d > 1:                       # nothing but background between
                for k in range(1, d): z = u[k:k - d] if ax == 0 else u[:, k:k - d]; m &= z == 0
            if ax == 0: m[B:] = False
            ys, xs = np.nonzero(m)
            if not len(ys): continue
            v, w = a[ys, xs], b[ys, xs]; lo, hi = np.minimum(v, w), np.maximum(v, w); key = np.stack([lo, hi], 1); un, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); n = np.bincount(inv); sx, sy = np.bincount(inv, xs), np.bincount(inv, ys)
            for i, (e, f) in enumerate(un.tolist()):
                r = acc[(e, f, ax)]; r[0] += int(n[i]); r[1] += float(sx[i]); r[2] += float(sy[i]) + y0 * int(n[i]); r[3] = min(r[3], d)
out = []
for (e, f, ax), (n, sx, sy, d) in acc.items():
    na, nb = gid.get(e) if e > 0 else None, gid.get(f) if f > 0 else None
    if n < ML or (na is not None and na == nb) or (na is None and nb is None): continue
    ra, rb = nm.get(na), nm.get(nb)
    if ra in ("VDD", "VSS") and ra == rb: continue
    out.append(dict(x=int(sx / n), y=int(sy / n), n=n, d=d, ax=ax, ca=int(e), cb=int(f), a=na, b=nb, na=cnt.get(na, 0), nb=cnt.get(nb, 0), ra=ra, rb=rb, gap=d))
arr = lambda o: (2440 < o["x"] < 7000 and 4700 < o["y"] < 6480) or (2560 < o["x"] < 6560 and 1560 < o["y"] < 2520)
out = [o for o in out if not arr(o)]; out.sort(key=lambda o: (o["y"] // 300, o["x"])); json.dump(out, open(f"../out/touch{L}.json", "w")); print(L, "pairs", len(out), "both nets with devices", sum(o["na"] > 0 and o["nb"] > 0 for o in out)); [print(o["x"], o["y"], "len", o["n"], "gap", o["d"], o["a"], o["ra"] or "", f"({o['na']})", o["b"], o["rb"] or "", f"({o['nb']})") for o in out if o["na"] > 0 and o["nb"] > 0][:0]
