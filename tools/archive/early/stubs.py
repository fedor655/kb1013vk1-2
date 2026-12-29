"""stubs.py <work> [out.json] : small metal pieces that carry a gate and nothing else ("stubs": the
metal over a gate window cut off from its line). For each: the nearest other metal pieces straight
up/down/left/right (within 26 px) - a line broken on both sides of the gate row."""
import sys, os, json
from collections import defaultdict, Counter
import numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work = sys.argv[1]; outp = sys.argv[2] if len(sys.argv) > 2 else os.path.join(work, "stubs.json")
D = egraph.load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
gates, sds = Counter(), Counter()
for t in nl["transistors"]:
    if t["g"] is not None: gates[t["g"]] += 1
    for k in "sd":
        if t[k] is not None: sds[t[k]] += 1
named = {int(k) for k, v in nl["nets"].items() if v.get("name")}
rows = []
cache = {}
for t in D["TR"]:
    if t[4] < 0: continue
    net = gid.get(int(comp[t[4]]))
    if net is None or gates[net] != 1 or sds[net] or net in named: continue
    k = D["key"][t[4]]
    if not (isinstance(k, tuple) and len(k) == 3 and k[1] == "M" and k[0] in tiles): continue
    tt = tiles[k[0]]
    if k[0] not in cache:
        cache.clear(); cache[k[0]] = np.load(os.path.join(work, "tiles", k[0], "sub.npz"))["smreg"]
    sm = cache[k[0]]
    lx, ly = int(round(t[0] - tt["ox"])), int(round(t[1] - tt["oy"]))
    ys, xs = np.nonzero(sm[max(0, ly - 40):ly + 40, max(0, lx - 40):lx + 40] == k[2])
    if not len(xs): continue
    ys = ys + max(0, ly - 40); xs = xs + max(0, lx - 40)
    area = len(xs); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    cx, cy = int((x0 + x1) // 2), int((y0 + y1) // 2)
    nb = {}
    for dname, dx, dy in (("up", 0, -1), ("dn", 0, 1), ("lf", -1, 0), ("rt", 1, 0)):
        x, y = (cx, y0 if dy < 0 else y1) if dy else (x0 if dx < 0 else x1, cy)
        for s in range(1, 27):
            xx, yy = x + dx * s, y + dy * s
            if not (0 <= xx < sm.shape[1] and 0 <= yy < sm.shape[0]): break
            v = int(sm[yy, xx])
            if v and v != k[2]:
                nb[dname] = (s, v); break
    rows.append(dict(x=float(t[0]), y=float(t[1]), tile=k[0], lab=int(k[2]), area=int(area), w=int(x1 - x0 + 1), h=int(y1 - y0 + 1), nb=nb))
json.dump(rows, open(outp, "w"), indent=0)
print("single-gate nets with a metal stub:", len(rows))
both_v = [r for r in rows if "up" in r["nb"] and "dn" in r["nb"]]
both_h = [r for r in rows if "lf" in r["nb"] and "rt" in r["nb"]]
print("with metal straight above AND below:", len(both_v), " left AND right:", len(both_h))
print("area histogram:", Counter(min(r["area"] // 50 * 50, 500) for r in rows))
