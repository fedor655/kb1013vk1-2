"""padeval.py <work> <old.json> <new.json> : pad contacts (windows with pad=True in the tile netlists)
vs. health changes. Lists transistors that became S==D or G in (S,D) in new (matched to old by
position+type) with the nearest pad contact, and counts pad contacts per tile."""
import sys, os, json
import numpy as np
from collections import Counter
work, fo, fn = sys.argv[1:4]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
pads = []
for t in tiles:
    nl = json.load(open(os.path.join(work, "tiles", t["id"], "netlist.json")))
    c = t["core"]
    for w in nl["windows"]:
        if w.get("pad"):
            x, y = w["cx"] + t["ox"], w["cy"] + t["oy"]
            if c[0] <= x < c[2] and c[1] <= y < c[3]: pads.append((x, y))
pads = np.array(pads)
print("pad contacts (in cores):", len(pads))
def bad(nl):
    out = {}
    for t in nl["transistors"]:
        k = (round(t["x"]), round(t["y"]), t["type"])
        f = []
        if t["s"] is not None and t["s"] == t["d"]: f.append("S==D")
        if t["g"] is not None and t["g"] in (t["s"], t["d"]): f.append("GinSD")
        out[k] = f
    return out
A, B = bad(json.load(open(fo))), bad(json.load(open(fn)))
new = [(k, f) for k, f in B.items() if f and not A.get(k)]
gone = [(k, f) for k, f in A.items() if f and k in B and not B[k]]
print("newly bad:", len(new), Counter(tuple(f) for k, f in new), " fixed:", len(gone))
for k, f in sorted(new)[:40]:
    d = np.hypot(pads[:, 0] - k[0], pads[:, 1] - k[1]); i = int(d.argmin())
    print(k, f, "nearest pad", tuple(np.round(pads[i]).astype(int)), round(float(d[i]), 1))
