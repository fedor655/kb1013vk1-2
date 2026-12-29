"""ecomp.py <work> drop=L,x,y;... L,x,y ...: union-find over the saved egraph (removed edges skipped), with the pieces
at the drop points cut off; prints which of the given points share a component."""
import sys, os, json
import numpy as np
P = r"D:/kb1013vk1-2"
sys.path.insert(0, os.path.join(P, "tools"))
import egraph
a = sys.argv[1:]; work = a[0]
opt = dict(v.split("=", 1) for v in a[1:] if "=" in v)
pts = [v for v in a[1:] if "=" not in v]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
r = egraph.load(work); key = r["key"]; E = r["E"]; rem = r["removed"]
idx = {k: i for i, k in enumerate(key)}
def node_at(L, x, y):
    for t in tiles:
        c = t["core"]
        if c[0] <= x < c[2] and c[1] <= y < c[3]:
            z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz"))
            arr = z["sreg"] if L == "D" else z["smreg"]
            ly, lx = int(round(y)) - t["oy"], int(round(x)) - t["ox"]
            v = arr[ly - 1:ly + 2, lx - 1:lx + 2].ravel(); v = v[v > 0]
            if not len(v): return None
            return idx.get((t["id"], L, int(np.bincount(v).argmax())))
drop = set()
for p in [q for q in opt.get("drop", "").split(";") if q]:
    L, x, y = p.split(","); drop.add(node_at(L, float(x), float(y)))
print("drop", [key[d] for d in drop if d is not None])
par = list(range(len(key)))
def f(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
for i, e in enumerate(E):
    if rem[i]: continue
    u, v = int(e[0]), int(e[1])
    if u in drop or v in drop: continue
    ru, rv = f(u), f(v)
    if ru != rv: par[ru] = rv
roots = {}
for p in pts:
    L, x, y = p.split(","); n = node_at(L, float(x), float(y))
    if n is None: print(p, "nothing"); continue
    rt = f(n); roots.setdefault(rt, []).append(p)
ov = json.load(open(os.path.join(P, "chip", "overrides_chip.json"), encoding="utf-8"))
nmr = {}
for nname, pl in ov.get("names", {}).items():
    for l, x, y in pl:
        n = node_at(l, x, y)
        if n is not None: nmr.setdefault(f(n), set()).add(nname)
size = {}
for i in range(len(key)): size[f(i)] = size.get(f(i), 0) + 1
for rt, ps in roots.items(): print("component:", "  ".join(ps), "| nodes", size[rt], "| names", sorted(nmr.get(rt, [])))
