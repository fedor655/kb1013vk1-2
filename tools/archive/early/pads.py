# pads.py work -- bond pads = large squarish metal pieces near the die edge; prints pad list with global net
import sys, os, json, pickle, numpy as np
from scipy import ndimage as ndi
work = sys.argv[1]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb")); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
idx = {k: i for i, k in enumerate(D["key"])}
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
from collections import Counter
sd = Counter(); gg = Counter()
for t in nl["transistors"]:
    for k in ("s", "d"): sd[t[k]] += 1
    gg[t["g"]] += 1
pads = []
for t in tiles:
    z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz")); mreg = z["smreg"]
    objs = ndi.find_objects(mreg)
    c = t["core"]
    for k, s in enumerate(objs, 1):
        if s is None: continue
        h, w = s[0].stop - s[0].start, s[1].stop - s[1].start
        if not (70 <= h <= 200 and 70 <= w <= 200): continue
        a = (mreg[s] == k).sum()
        if a < 0.6 * h * w: continue
        gx, gy = t["ox"] + (s[1].start + s[1].stop) / 2, t["oy"] + (s[0].start + s[0].stop) / 2
        if not (c[0] <= gx < c[2] and c[1] <= gy < c[3]): continue
        node = idx.get((t["id"], "M", k)); net = gid.get(int(comp[node])) if node is not None else None
        pads.append(dict(x=round(gx), y=round(gy), w=w, h=h, net=net, sd=sd.get(net, 0), g=gg.get(net, 0)))
pads.sort(key=lambda p: (p["y"] > 1500 and p["y"] < 6500, p["x"] if p["y"] < 1500 or p["y"] > 6500 else p["y"]))
for p in pads: print(p)
json.dump(pads, open(os.path.join(work, "pads.json"), "w"))
print(len(pads))
