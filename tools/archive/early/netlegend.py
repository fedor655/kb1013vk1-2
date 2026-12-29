"""netlegend.py <work> <netlist.json> x0 y0 x1 y1 [min_px] [L:x:y ...] : nets present in a window of the global maps
(gnetM / gnetD, memory-mapped) with pixel counts and bounding boxes inside the window, and their terminal counts in
the given netlist (which must be the one the maps were made from). Optional points: net under each L:x:y."""
import sys, os, json, collections
import numpy as np
work, nlp = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = map(int, sys.argv[3:7])
rest = sys.argv[7:]
mn = int(rest[0]) if rest and ":" not in rest[0] else 30
pts = [a for a in rest if ":" in a]
nl = json.load(open(nlp))
deg = collections.defaultdict(collections.Counter)
for t in nl["transistors"]:
    if t["g"] is not None: deg[t["g"]]["g" + t["type"]] += 1
    for k in ("s", "d"):
        if t[k] is not None: deg[t[k]]["sd" + t["type"]] += 1
def dstr(n):
    d = deg[n]; nm = nl["nets"].get(str(n), {}).get("name") or ""
    return f"{n}{nm}[g{d['gn']}+{d['gp']} n{d['sdn']} p{d['sdp']}]"
for L in ("M", "D"):
    g = np.load(os.path.join(work, f"gnet{L}.npy"), mmap_mode="r")
    a = np.asarray(g[y0:y1, x0:x1])
    ids, cnt = np.unique(a[a >= 0], return_counts=True)
    print(f"--- {L}")
    for n, c in sorted(zip(ids.tolist(), cnt.tolist()), key=lambda x: -x[1]):
        if c < mn: continue
        ys, xs = np.nonzero(a == n)
        print(f"  {dstr(n):34s} px {c:6d}  x {x0 + xs.min()}-{x0 + xs.max()} y {y0 + ys.min()}-{y0 + ys.max()}")
for p in pts:
    L, x, y = p.split(":"); x, y = int(x), int(y)
    g = np.load(os.path.join(work, f"gnet{L}.npy"), mmap_mode="r")
    v = int(g[y, x])
    print(f"point {L}({x},{y}) -> {dstr(v) if v >= 0 else 'none'}")
