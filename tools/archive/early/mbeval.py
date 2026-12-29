"""mbeval.py work [out.json] : metal bridges with the old rule (envelope rows, FRAC only) vs the new one;
the new bridges with the nets they join (current build) and those nets' gate / S/D counts."""
import sys, os, json, pickle
from collections import Counter, defaultdict
import numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import mbridge as mb
work = sys.argv[1]; outp = sys.argv[2] if len(sys.argv) > 2 else os.path.join(work, "mbeval.json")
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
pm = {}
for i, k in enumerate(D["key"]):
    if isinstance(k, tuple) and len(k) == 3 and k[1] == "M" and isinstance(k[0], str):
        n = gid.get(int(comp[i]))
        if n is not None: pm[(k[0], int(k[2]))] = n
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
g, sd = Counter(), Counter()
for t in nl["transistors"]:
    if t["g"] is not None: g[t["g"]] += 1
    for k in ("s", "d"):
        if t[k] is not None: sd[t[k]] += 1
named = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
rows = []; n_old = n_new = 0
for t in tiles:
    mb.GAP_ROWS, mb.FRAC_LO, mb.OUTLINE_REACH = "envelope", 9.0, 0
    old = {(a, b) for a, b, *_ in mb.tile_bridges(work, t)}
    mb.GAP_ROWS, mb.FRAC_LO, mb.OUTLINE_REACH = "centre", 0.45, 5
    new = mb.tile_bridges(work, t)
    n_old += len(old); n_new += len(new)
    newk = {(a, b) for a, b, *_ in new}
    for a, b, x, y, gl, w, fr, st in new:
        if (a, b) in old: continue
        na, nb = pm.get((t["id"], a)), pm.get((t["id"], b))
        rows.append(dict(tile=t["id"], a=a, b=b, x=round(x), y=round(y), gap=gl, w=w, frac=fr, na=na, nb=nb,
                         same=na == nb, ga=g[na], sda=sd[na], gb=g[nb], sdb=sd[nb],
                         names=[named.get(na), named.get(nb)]))
    lost = old - newk
    for a, b in lost: rows.append(dict(tile=t["id"], a=a, b=b, lost=True))
print("bridges old", n_old, "new", n_new, " added", sum(1 for r in rows if not r.get("lost")),
      " lost", sum(1 for r in rows if r.get("lost")))
add = [r for r in rows if not r.get("lost")]
c = Counter()
for r in add:
    if r["same"]: c["same net"] += 1
    elif r["names"][0] or r["names"][1]: c["named"] += 1
    elif r["sda"] and r["sdb"]: c["both driven"] += 1
    elif r["sda"] or r["sdb"]: c["one driven"] += 1
    else: c["both undriven"] += 1
print(dict(c))
json.dump(rows, open(outp, "w"), indent=0)
for r in add[:60]:
    print(r["tile"], (r["x"], r["y"]), "gap", r["gap"], "w", r["w"], "frac", r["frac"], "nets", r["na"], r["nb"],
          f"g/sd {r['ga']}/{r['sda']} {r['gb']}/{r['sdb']}", r["names"] if any(r["names"]) else "")
