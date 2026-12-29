"""capcheck.py work netlist : is any of the capacitors really a transistor?  Looks at the silicon on all four sides of every capacitor window; two different wires on opposite sides mean a channel"""
import json, sys, collections, numpy as np
W, F = sys.argv[1:3]; d = json.load(open(F, encoding="utf8")); D = np.load(W + "/gnetD.npy", mmap_mode="r"); M = np.load(W + "/gnetM.npy", mmap_mode="r"); H, WW = D.shape
def side(x0, y0, x1, y1):
    a = np.asarray(D[max(0, int(y0)):int(y1) + 1, max(0, int(x0)):int(x1) + 1]); v, c = np.unique(a[a >= 0], return_counts=True); return {int(k): int(n) for k, n in zip(v, c) if n >= 3}
kinds = collections.Counter(); sus = []
for i, c in enumerate(d["caps"]):
    w, h, _ = c["win"]; x, y = c["x"], c["y"]; r = 9; b = 2
    s = dict(up=side(x - w / 2, y - h / 2 - r, x + w / 2, y - h / 2 - b), dn=side(x - w / 2, y + h / 2 + b, x + w / 2, y + h / 2 + r), lf=side(x - w / 2 - r, y - h / 2, x - w / 2 - b, y + h / 2), rt=side(x + w / 2 + b, y - h / 2, x + w / 2 + r, y + h / 2))
    nets = set().union(*[set(v) for v in s.values()]); kinds[(len(nets), max(w, h) > 30)] += 1
    if len(nets) != 1 or max(w, h) > 25: sus.append((i, c, s))
print("капов", len(d["caps"]), "по числу соседних проводов и длине:", dict(kinds)); print("под вопросом", len(sus))
for i, c, s in sus: print(i, c["type"], (c["x"], c["y"]), "окно", c["win"], "затвор", c["g"], "к", c["to"], {k: v for k, v in s.items() if v})
